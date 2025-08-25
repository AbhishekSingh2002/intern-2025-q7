import os
import sys
import logging
from dotenv import load_dotenv

# Add src directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up basic logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('test_cache_direct.log')
    ]
)

logger = logging.getLogger(__name__)

def test_cache_direct():
    from src.main import TTLCache
    
    print("=== Testing TTLCache Directly ===\n")
    
    # Create a small cache for testing
    cache = TTLCache(max_size=2, ttl_seconds=5)
    
    # Test 1: Add and retrieve item
    print("Test 1: Add and retrieve item")
    cache.put("key1", "value1")
    value = cache.get("key1")
    print(f"Retrieved value: {value}")
    print(f"Cache stats: {cache.get_stats()}")
    
    # Test 2: Add second item
    print("\nTest 2: Add second item")
    cache.put("key2", "value2")
    print(f"Cache stats: {cache.get_stats()}")
    
    # Test 3: Get first item (should still be there)
    print("\nTest 3: Get first item")
    value = cache.get("key1")
    print(f"Retrieved key1: {value}")
    
    # Test 4: Add third item (should evict key2)
    print("\nTest 4: Add third item (should evict key2)")
    cache.put("key3", "value3")
    print(f"Cache stats: {cache.get_stats()}")
    
    # Test 5: Check all keys
    print("\nTest 5: Check all keys")
    for key in ["key1", "key2", "key3"]:
        value = cache.get(key)
        print(f"{key}: {'Found' if value is not None else 'Not found'}")
    
    # Test 6: Wait for TTL to expire
    print("\nTest 6: Waiting for TTL to expire (6 seconds)...")
    import time
    time.sleep(6)
    
    # Test 7: Check keys after TTL
    print("\nTest 7: Check keys after TTL")
    for key in ["key1", "key2", "key3"]:
        value = cache.get(key)
        print(f"{key}: {'Found' if value is not None else 'Not found'}")
    
    print("\n=== Test Complete ===")
    print(f"Final cache stats: {cache.get_stats()}")

if __name__ == "__main__":
    test_cache_direct()
