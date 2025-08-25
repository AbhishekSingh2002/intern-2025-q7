import os
import sys
import logging
from dotenv import load_dotenv

# Add src directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('debug_cache.log')
    ]
)

logger = logging.getLogger(__name__)

def test_cache():
    load_dotenv()
    
    from src.main import CachedChatbot, TTLCache
    
    # Test TTLCache directly first
    print("\n=== Testing TTLCache Directly ===")
    cache = TTLCache(max_size=2, ttl_seconds=5)
    
    print("Adding key1=value1")
    cache.put("key1", "value1")
    print(f"Get key1: {cache.get('key1')}")
    print(f"Cache stats: {cache.get_stats()}")
    
    print("\nAdding key2=value2")
    cache.put("key2", "value2")
    print(f"Get key1: {cache.get('key1')}")
    print(f"Get key2: {cache.get('key2')}")
    print(f"Cache stats: {cache.get_stats()}")
    
    print("\nAdding key3=value3 (should evict key1)")
    cache.put("key3", "value3")
    print(f"Get key1: {cache.get('key1')}")
    print(f"Get key2: {cache.get('key2')}")
    print(f"Get key3: {cache.get('key3')}")
    print(f"Cache stats: {cache.get_stats()}")
    
    # Now test CachedChatbot
    print("\n=== Testing CachedChatbot ===")
    
    api_key = os.getenv("MISTRAL_API_KEY")
    if not api_key:
        print("Error: MISTRAL_API_KEY not found in .env file")
        return
    
    chatbot = CachedChatbot(
        api_key=api_key,
        memory_k=2,
        rate_limit=100,
        cache_size=2,
        cache_ttl=300
    )
    
    # Test 1: First query
    print("\nTest 1: First query")
    response1 = chatbot.chat("What is Python?")
    print(f"Response: {response1[:100]}...")
    print(f"Cache stats: {chatbot.get_cache_stats()}")
    
    # Test 2: Same query (should hit cache)
    print("\nTest 2: Same query (should hit cache)")
    response2 = chatbot.chat("What is Python?")
    print(f"Response: {response2[:100]}...")
    print(f"Cache stats: {chatbot.get_cache_stats()}")
    
    # Test 3: Different query
    print("\nTest 3: Different query")
    response3 = chatbot.chat("What is JavaScript?")
    print(f"Response: {response3[:100]}...")
    print(f"Cache stats: {chatbot.get_cache_stats()}")
    
    # Test 4: First query again (should still be in cache)
    print("\nTest 4: First query again (should be in cache)")
    response4 = chatbot.chat("What is Python?")
    print(f"Response: {response4[:100]}...")
    print(f"Cache stats: {chatbot.get_cache_stats()}")

if __name__ == "__main__":
    test_cache()
