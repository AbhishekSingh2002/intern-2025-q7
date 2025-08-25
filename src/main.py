import os
import time
import hashlib
import threading
from typing import Dict, Optional, Any, Tuple
from collections import OrderedDict
from dotenv import load_dotenv
from langchain.memory import ConversationBufferMemory
from langchain_mistralai import ChatMistralAI
from langchain.schema import HumanMessage, AIMessage
import structlog

# Configure basic logging first
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('chatbot.log')
    ]
)

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.dev.ConsoleRenderer()  # More readable console output
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

class TTLCache:
    """
    Thread-safe LRU cache with TTL (Time To Live) support.
    """
    
    def __init__(self, max_size: int = 50, ttl_seconds: float = 300):
        """
        Initialize TTL cache.
        
        Args:
            max_size: Maximum number of entries in cache
            ttl_seconds: Time to live for cache entries in seconds
        """
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self.cache = OrderedDict()  # For LRU ordering
        self.timestamps = {}  # Track insertion/access times
        self.lock = threading.Lock()
        
        # Cache statistics
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        
        logger.info(
            "TTL Cache initialized",
            max_size=max_size,
            ttl_seconds=ttl_seconds
        )
    
    def _is_expired(self, key: str) -> bool:
        """Check if cache entry has expired."""
        if key not in self.timestamps:
            return True
        
        age = time.time() - self.timestamps[key]
        return age > self.ttl_seconds
    
    def _evict_expired(self):
        """Remove expired entries from cache."""
        expired_keys = []
        current_time = time.time()
        
        for key, timestamp in self.timestamps.items():
            if current_time - timestamp > self.ttl_seconds:
                expired_keys.append(key)
        
        for key in expired_keys:
            if key in self.cache:
                del self.cache[key]
                del self.timestamps[key]
                self.evictions += 1
                
                logger.debug(
                    "Cache entry expired and evicted",
                    key=key,
                    age_seconds=current_time - self.timestamps.get(key, current_time)
                )
    
    def _evict_lru(self):
        """Remove least recently used entry to make space."""
        if self.cache:
            lru_key = next(iter(self.cache))  # First item is LRU
            del self.cache[lru_key]
            del self.timestamps[lru_key]
            self.evictions += 1
            
            logger.debug("LRU cache entry evicted", key=lru_key)
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        with self.lock:
            self._evict_expired()
            
            if key in self.cache and not self._is_expired(key):
                # Move to end (most recently used)
                value = self.cache[key]
                del self.cache[key]
                self.cache[key] = value
                self.timestamps[key] = time.time()
                self.hits += 1
                
                logger.debug("Cache hit", key=key)
                return value
            else:
                self.misses += 1
                logger.debug("Cache miss", key=key)
                return None
    
    def put(self, key: str, value: Any):
        """
        Put value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
        """
        with self.lock:
            current_time = time.time()
            
            # Remove expired entries first
            self._evict_expired()
            
            # If key already exists, update it
            if key in self.cache:
                del self.cache[key]
            
            # If at capacity, remove LRU entry
            elif len(self.cache) >= self.max_size:
                self._evict_lru()
            
            # Add new entry
            self.cache[key] = value
            self.timestamps[key] = current_time
            
            logger.debug(
                "Cache entry added",
                key=key,
                cache_size=len(self.cache)
            )
    
    def clear(self):
        """Clear all cache entries."""
        with self.lock:
            self.cache.clear()
            self.timestamps.clear()
            logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self.lock:
            total_requests = self.hits + self.misses
            hit_rate = (self.hits / total_requests * 100) if total_requests > 0 else 0
            
            return {
                "size": len(self.cache),
                "max_size": self.max_size,
                "hits": self.hits,
                "misses": self.misses,
                "evictions": self.evictions,
                "hit_rate_percent": round(hit_rate, 2),
                "ttl_seconds": self.ttl_seconds
            }

class TokenBucket:
    """Token bucket for rate limiting."""
    
    def __init__(self, capacity: int, refill_rate: float, refill_period: float = 60.0):
        self.capacity = capacity
        self.tokens = capacity
        self.refill_rate = refill_rate
        self.refill_period = refill_period
        self.last_refill = time.time()
        self.lock = threading.Lock()
    
    def consume(self, tokens: int = 1) -> bool:
        with self.lock:
            self._refill()
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False
    
    def _refill(self):
        now = time.time()
        elapsed = now - self.last_refill
        if elapsed >= self.refill_period:
            periods_elapsed = elapsed / self.refill_period
            tokens_to_add = int(periods_elapsed * self.refill_rate)
            if tokens_to_add > 0:
                self.tokens = min(self.capacity, self.tokens + tokens_to_add)
                self.last_refill = now
    
    def get_status(self) -> Dict[str, Any]:
        with self.lock:
            self._refill()
            return {
                "current_tokens": self.tokens,
                "capacity": self.capacity
            }

class RateLimitedException(Exception):
    def __init__(self, retry_after: Optional[float] = None):
        self.retry_after = retry_after
        super().__init__("Rate limit exceeded")

class CachedChatbot:
    """
    Chatbot with LRU cache, TTL, rate limiting, and conversation memory.
    """
    
    def __init__(self, api_key: str, memory_k: int = 4, rate_limit: int = 10, 
                 cache_size: int = 50, cache_ttl: float = 300):
        """
        Initialize cached chatbot.
        
        Args:
            api_key: Mistral API key
            memory_k: Number of conversation exchanges to remember
            rate_limit: Maximum requests per minute
            cache_size: Maximum cache entries
            cache_ttl: Cache TTL in seconds (default: 5 minutes)
        """
        self.chat_model = ChatMistralAI(
            mistral_api_key=api_key,
            model="mistral-tiny",
            max_tokens=500
        )
        
        self.memory = ConversationBufferMemory(
            k=memory_k,
            return_messages=True,
            memory_key="chat_history"
        )
        
        self.rate_limiter = TokenBucket(
            capacity=rate_limit,
            refill_rate=rate_limit,
            refill_period=60.0
        )
        
        self.cache = TTLCache(max_size=cache_size, ttl_seconds=cache_ttl)
        self.conversation_count = 0
        
        logger.info(
            "Cached chatbot initialized",
            memory_k=memory_k,
            rate_limit=rate_limit,
            cache_size=cache_size,
            cache_ttl=cache_ttl
        )
    
    def _create_cache_key(self, user_input: str, history: list) -> str:
        """
        Create a cache key based only on the user input.
        
        Args:
            user_input: Current user message
            history: Conversation history messages (not used for cache key to ensure hits)
            
        Returns:
            SHA256 hash as cache key
        """
        # For now, just use the user input as the cache key
        # This ensures we get cache hits for the same question regardless of context
        cache_input = f"USER:{user_input.strip().lower()}"
        
        # Log the cache key generation for debugging
        logger.debug(
            "Creating cache key",
            user_input=user_input[:50] + ("..." if len(user_input) > 50 else ""),
            cache_key=cache_input,
            history_length=len(history)
        )
        
        return hashlib.sha256(cache_input.encode('utf-8')).hexdigest()
        
    def clear_cache(self) -> None:
        """Clear the entire cache."""
        self.cache.clear()
        logger.info("Cache cleared")
        
    def invalidate_cache_entry(self, user_input: str, history: Optional[list] = None) -> bool:
        """
        Invalidate a specific cache entry.
        
        Args:
            user_input: The user input to invalidate
            history: Optional conversation history for context-aware invalidation
            
        Returns:
            bool: True if entry was found and removed, False otherwise
        """
        if history is None:
            history = self.memory.chat_memory.messages
            
        cache_key = self._create_cache_key(user_input, history)
        was_removed = self.cache.remove(cache_key)
        
        if was_removed:
            logger.info("Cache entry invalidated", cache_key=cache_key[:16] + "...")
        else:
            logger.debug("Cache entry not found for invalidation", cache_key=cache_key[:16] + "...")
            
        return was_removed
        
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get detailed cache statistics.
        
        Returns:
            Dictionary containing cache statistics
        """
        stats = self.cache.get_stats()
        stats['hit_rate_percent'] = round(
            (stats['hits'] / (stats['hits'] + stats['misses'])) * 100, 2
        ) if (stats['hits'] + stats['misses']) > 0 else 0.0
        
        return stats
    
    def chat(self, user_input: str) -> str:
        """
        Process user input with caching, rate limiting, and memory.
        
        Args:
            user_input: User's message
            
        Returns:
            AI response string
            
        Raises:
            RateLimitedException: If rate limit is exceeded
        """
        try:
            # Get conversation history for cache key
            history = self.memory.chat_memory.messages
            cache_key = self._create_cache_key(user_input, history)
            
            # Log cache key generation with more details
            history_preview = []
            for msg in history[-4:]:  # Show last 4 messages for context
                if isinstance(msg, HumanMessage):
                    history_preview.append(f"User: {msg.content[:30]}...")
                elif isinstance(msg, AIMessage):
                    history_preview.append(f"AI: {msg.content[:30]}...")
                else:
                    history_preview.append(str(msg)[:30] + "...")
            
            logger.debug(
                "Processing chat message",
                user_input=user_input[:50] + ("..." if len(user_input) > 50 else ""),
                cache_key=cache_key[:16] + "...",
                history_length=len(history),
                history_preview=history_preview
            )
            
            # Check cache first
            cached_response = self.cache.get(cache_key)
            if cached_response is not None:
                logger.info(
                    "CACHE HIT - Returning cached response",
                    cache_key=cache_key[:16] + "...",
                    user_input=user_input[:50] + ("..." if len(user_input) > 50 else ""),
                    response_preview=cached_response[:100] + ("..." if len(cached_response) > 100 else "")
                )
                
                # Still need to save to memory even for cached responses
                self.memory.save_context(
                    {"input": user_input},
                    {"output": cached_response}
                )
                
                return cached_response
            
            # Check rate limit for new requests
            if not self.rate_limiter.consume(1):
                raise RateLimitedException(retry_after=60)
            
            self.conversation_count += 1
            
            logger.info(
                "CACHE MISS - Generating new response",
                conversation_count=self.conversation_count,
                cache_key=cache_key[:16] + "...",
                user_input=user_input[:50] + ("..." if len(user_input) > 50 else "")
            )
            
            # Create messages for the chat model
            messages = []
            for msg in history:
                messages.append(msg)
            
            # Add current user message
            current_message = HumanMessage(content=user_input)
            messages.append(current_message)
            
            logger.debug(
                "Sending request to LLM",
                conversation_count=self.conversation_count,
                total_messages=len(messages),
                messages_preview=[str(m)[:50] + '...' for m in messages[-3:]]  # Show last 3 messages
            )
            
            # Get response from chat model
            start_time = time.time()
            response = self.chat_model.invoke(messages)
            response_time = time.time() - start_time
            
            # Handle response
            response_text = response.content if hasattr(response, 'content') else str(response)
            
            # Cache the response
            self.cache.put(cache_key, response_text)
            
            # Save to memory
            self.memory.save_context(
                {"input": user_input},
                {"output": response_text}
            )
            
            logger.info(
                "Response generated and cached",
                conversation_count=self.conversation_count,
                response_length=len(response_text),
                response_time_ms=round(response_time * 1000, 2),
                cache_key=cache_key[:16] + "..."
            )
            
            return response_text
            
        except RateLimitedException as e:
            logger.warning("RATE LIMIT EXCEEDED - Please wait before sending more requests")
            raise
            
        except Exception as e:
            logger.error(
                "ERROR processing chat",
                conversation_count=self.conversation_count,
                error=str(e),
                exc_info=True
            )
            return f"Sorry, I encountered an error: {str(e)}"
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        return self.cache.get_stats()
    
    def get_rate_limit_status(self) -> Dict[str, Any]:
        """Get rate limit status."""
        return self.rate_limiter.get_status()
    
    def clear_cache(self):
        """Clear cache."""
        self.cache.clear()
        logger.info("Cache manually cleared")
    
    def get_conversation_history(self) -> str:
        """Get formatted conversation history."""
        messages = self.memory.chat_memory.messages
        if not messages:
            return "No conversation history."
        
        history = []
        for message in messages:
            if isinstance(message, HumanMessage):
                history.append(f"User: {message.content}")
            elif isinstance(message, AIMessage):
                history.append(f"Assistant: {message.content}")
        
        return "\n".join(history)
    
    def clear_memory(self):
        """Clear conversation memory."""
        self.memory.clear()
        self.conversation_count = 0
        logger.info("Conversation memory cleared")

def main():
    load_dotenv()
    
    api_key = os.getenv("MISTRAL_API_KEY")
    if not api_key:
        raise ValueError("MISTRAL_API_KEY not found in environment variables")
    
    # Initialize chatbot with caching (50 entries, 5-minute TTL)
    chatbot = CachedChatbot(
        api_key=api_key, 
        memory_k=4, 
        rate_limit=10, 
        cache_size=50, 
        cache_ttl=300  # 5 minutes
    )
    
    print("=== Cached Memory Chatbot ===")
    print("Features: LRU Cache (50 entries, 5min TTL) + Rate Limiting (10/min) + Memory (4 exchanges)")
    print("Commands: 'quit', 'clear', 'history', 'cache-stats', 'clear-cache', 'status', 'test-cache'")
    print("-" * 80)
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            elif user_input.lower() == 'clear':
                chatbot.clear_memory()
                print("✓ Memory cleared!")
                continue
            elif user_input.lower() == 'history':
                history = chatbot.get_conversation_history()
                print("\n--- Conversation History ---")
                print(history)
                print("--- End History ---")
                continue
            elif user_input.lower() == 'cache-stats':
                stats = chatbot.get_cache_stats()
                print(f"\n--- Cache Statistics ---")
                print(f"Size: {stats['size']}/{stats['max_size']} entries")
                print(f"Hit rate: {stats['hit_rate_percent']}%")
                print(f"Hits: {stats['hits']}, Misses: {stats['misses']}")
                print(f"Evictions: {stats['evictions']}")
                print(f"TTL: {stats['ttl_seconds']} seconds")
                print("--- End Stats ---")
                continue
            elif user_input.lower() == 'clear-cache':
                chatbot.clear_cache()
                print("✓ Cache cleared!")
                continue
            elif user_input.lower() == 'status':
                cache_stats = chatbot.get_cache_stats()
                rate_status = chatbot.get_rate_limit_status()
                print(f"\n--- System Status ---")
                print(f"Cache: {cache_stats['size']}/{cache_stats['max_size']} entries, {cache_stats['hit_rate_percent']}% hit rate")
                print(f"Rate limit: {rate_status['current_tokens']}/{rate_status['capacity']} tokens")
                print("--- End Status ---")
                continue
            elif user_input.lower() == 'test-cache':
                print("\n--- Testing Cache ---")
                print("Sending the same message twice to test caching...")
                
                test_msg = "What is artificial intelligence?"
                
                # First request (cache miss)
                print(f"First request: {test_msg}")
                try:
                    start_time = time.time()
                    response1 = chatbot.chat(test_msg)
                    time1 = time.time() - start_time
                    print(f"✓ Response 1 (time: {time1:.3f}s): {response1[:100]}...")
                except Exception as e:
                    print(f"✗ Error: {e}")
                    continue
                
                # Second request (should be cache hit)
                print(f"Second request: {test_msg}")
                try:
                    start_time = time.time()
                    response2 = chatbot.chat(test_msg)
                    time2 = time.time() - start_time
                    print(f"✓ Response 2 (time: {time2:.3f}s): {response2[:100]}...")
                    
                    if time2 < time1:
                        print(f"🚀 Cache hit! Response was {time1/time2:.1f}x faster")
                    else:
                        print("🤔 No significant speedup detected")
                        
                except Exception as e:
                    print(f"✗ Error: {e}")
                
                # Show cache stats
                stats = chatbot.get_cache_stats()
                print(f"Cache hits: {stats['hits']}, misses: {stats['misses']}")
                print("--- End Test ---")
                continue
            elif not user_input:
                print("Please enter a message.")
                continue
            
            # Regular chat
            try:
                response = chatbot.chat(user_input)
                print(f"\nAssistant: {response}")
            except RateLimitedException as e:
                print(f"\n🚫 Rate limit exceeded! Please wait {e.retry_after:.1f} seconds.")
            except Exception as e:
                print(f"\n❌ Error: {e}")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            logger.error("Unexpected error in main loop", error=str(e))
            print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    main()
