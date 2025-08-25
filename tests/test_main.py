import pytest
import time
import threading
from unittest.mock import patch, Mock
import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from main import TTLCache, CachedChatbot, RateLimitedException
from langchain.schema import HumanMessage, AIMessage

class TestTTLCache:
    
    def test_initialization(self):
        """Test cache initialization."""
        cache = TTLCache(max_size=10, ttl_seconds=300)
        assert cache.max_size == 10
        assert cache.ttl_seconds == 300
        assert len(cache.cache) == 0
        assert cache.hits == 0
        assert cache.misses == 0
    
    def test_basic_operations(self):
        """Test basic put/get operations."""
        cache = TTLCache(max_size=5, ttl_seconds=300)
        
        # Put and get
        cache.put("key1", "value1")
        assert cache.get("key1") == "value1"
        
        # Non-existent key
        assert cache.get("nonexistent") is None
    
    def test_lru_eviction(self):
        """Test LRU eviction when capacity exceeded."""
        cache = TTLCache(max_size=3, ttl_seconds=300)
        
        # Fill cache to capacity
        cache.put("key1", "value1")
        cache.put("key2", "value2")
        cache.put("key3", "value3")
        
        # Add one more - should evict key1 (LRU)
        cache.put("key4", "value4")
        
        assert cache.get("key1") is None  # Evicted
        assert cache.get("key2") == "value2"
        assert cache.get("key3") == "value3"
        assert cache.get("key4") == "value4"
        assert cache.evictions == 1
    
    def test_lru_ordering(self):
        """Test that accessing items updates LRU order."""
        cache = TTLCache(max_size=3, ttl_seconds=300)
        
        cache.put("key1", "value1")
        cache.put("key2", "value2")
        cache.put("key3", "value3")
        
        # Access key1 to make it most recent
        cache.get("key1")
        
        # Add key4 - should evict key2 (now LRU)
        cache.put("key4", "value4")
        
        assert cache.get("key1") == "value1"  # Still there
        assert cache.get("key2") is None      # Evicted
        assert cache.get("key3") == "value3"
        assert cache.get("key4") == "value4"
    
    def test_ttl_expiration(self):
        """Test TTL expiration."""
        cache = TTLCache(max_size=5, ttl_seconds=0.1)  # Very short TTL for testing
        
        cache.put("key1", "value1")
        assert cache.get("key1") == "value1"
        
        # Wait for expiration
        time.sleep(0.15)
        
        # Should be expired
        assert cache.get("key1") is None
    
    def test_cache_stats(self):
        """Test cache statistics."""
        cache = TTLCache(max_size=5, ttl_seconds=300)
        
        # Initial stats
        stats = cache.get_stats()
        assert stats["hits"] == 0
        assert stats["misses"] == 0
        assert stats["size"] == 0
        
        # Add some data and access
        cache.put("key1", "value1")
        cache.get("key1")  # Hit
        cache.get("key2")  # Miss
        
        stats = cache.get_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["size"] == 1
        assert stats["hit_rate_percent"] == 50.0
    
    def test_thread_safety(self):
        """Test thread safety of cache operations."""
        cache = TTLCache(max_size=100, ttl_seconds=300)
        results = {"hits": 0, "misses": 0}
        
        def worker():
            for i in range(10):
                cache.put(f"key{i}", f"value{i}")
                value = cache.get(f"key{i}")
                if value:
                    results["hits"] += 1
                else:
                    results["misses"] += 1
        
        threads = [threading.Thread(target=worker) for _ in range(5)]
        
        for thread in threads:
            thread.start()
        
        for thread in threads:
            thread.join()
        
        # All operations should succeed
        assert results["hits"] > 0
        assert len(cache.cache) <= cache.max_size

class TestCachedChatbot:
    
    @pytest.fixture
    def chatbot(self):
        return CachedChatbot(
            "test_api_key", 
            memory_k=2, 
            rate_limit=5, 
            cache_size=10, 
            cache_ttl=300
        )
    
    def test_initialization(self, chatbot):
        """Test chatbot initialization."""
        assert chatbot.conversation_count == 0
        
        cache_stats = chatbot.get_cache_stats()
        assert cache_stats["size"] == 0
        assert cache_stats["max_size"] == 10
        
        rate_status = chatbot.get_rate_limit_status()
        assert rate_status["capacity"] == 5
    
    def test_create_cache_key(self, chatbot):
        """Test cache key generation."""
        history = [
            HumanMessage(content="Hello"),
            AIMessage(content="Hi there!")
        ]
        
        key1 = chatbot._create_cache_key("What is AI?", history)
        key2 = chatbot._create_cache_key("What is AI?", history)
        key3 = chatbot._create_cache_key("What is ML?", history)
        
        # Same input should produce same key
        assert key1 == key2
        
        # Different input should produce different key
        assert key1 != key3
        
        # Keys should be hex strings (SHA256)
        assert len(key1) == 64
        assert all(c in '0123456789abcdef' for c in key1)
    
    @patch('main.ChatAnthropic')
    def test_cache_hit_flow(self, mock_chat_anthropic, chatbot):
        """Test caching functionality."""
        # Mock the chat model
        mock_response = Mock()
        mock_response.content = "AI is artificial intelligence."
        mock_chat_anthropic.return_value.return_value = mock_response
        chatbot.chat_model = mock_chat_anthropic.return_value
        
        # First request - cache miss
        response1 = chatbot.chat("What is AI?")
        assert response1 == "AI is artificial intelligence."
        
        # Second identical request - should be cache hit
        response2 = chatbot.chat("What is AI?")
        assert response2 == "AI is artificial intelligence."
        
        # LLM should only be called once
        assert mock_chat_anthropic.return_value.call_count == 1
        
        # Check cache stats
        stats = chatbot.get_cache_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["hit_rate_percent"] == 50.0
    
    @patch('main.ChatAnthropic')
    def test_context_aware_caching(self, mock_chat_anthropic, chatbot):
        """Test that cache keys include conversation context."""
        # Mock the chat model
        mock_response = Mock()
        mock_response.content = "Response"
        mock_chat_anthropic.return_value.return_value = mock_response
        chatbot.chat_model = mock_chat_anthropic.return_value
        
        # Same question in different contexts should have different cache keys
        response1 = chatbot.chat("What do you think?")
        response2 = chatbot.chat("I like pizza")
        response3 = chatbot.chat("What do you think?")  # Same question, different context
        
        # All should be cache misses due to different contexts
        stats = chatbot.get_cache_stats()
        assert stats["misses"] == 3
        assert stats["hits"] == 0
    
    def test_clear_cache(self, chatbot):
        """Test cache clearing."""
        # Add something to cache
        chatbot.cache.put("test_key", "test_value")
        assert chatbot.cache.get("test_key") == "test_value"
        
        # Clear cache
        chatbot.clear_cache()
        
        # Should be empty
        assert chatbot.cache.get("test_key") is None
        stats = chatbot.get_cache_stats()
        assert stats["size"] == 0
    
    @patch('main.ChatAnthropic')
    def test_rate_limiting(self, mock_chat_anthropic, chatbot):
        """Test rate limiting functionality."""
        # Mock the chat model
        mock_response = Mock()
        mock_response.content = "Response"
        mock_chat_anthropic.return_value.return_value = mock_response
        chatbot.chat_model = mock_chat_anthropic.return_value
        
        # Exhaust the rate limit (5 requests)
        for i in range(5):
            chatbot.chat(f"Test message {i}")
        
        # Next request should be rate limited
        with pytest.raises(RateLimitedException):
            chatbot.chat("This should be rate limited")
