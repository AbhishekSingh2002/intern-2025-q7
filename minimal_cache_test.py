import os
import time
from dotenv import load_dotenv
from src.main import TTLCache

def test_cache():
    print("=== Testing TTLCache ===")
    
    # Create a cache with 2 entries and 5-second TTL
    cache = TTLCache(max_size=2, ttl_seconds=5)
    
    print("\n1. Adding key1=value1")
    cache.put("key1", "value1")
    print(f"   Cache size: {len(cache.cache)}")
    
    print("\n2. Getting key1:")
    print(f"   key1: {cache.get('key1')} (should be 'value1')")
    
    print("\n3. Adding key2=value2")
    cache.put("key2", "value2")
    print(f"   Cache size: {len(cache.cache)}")
    
    print("\n4. Getting key1 and key2:")
    print(f"   key1: {cache.get('key1')} (should be 'value1')")
    print(f"   key2: {cache.get('key2')} (should be 'value2')")
    
    print("\n5. Adding key3=value3 (should evict key1)")
    cache.put("key3", "value3")
    print(f"   Cache size: {len(cache.cache)}")
    
    print("\n6. Checking all keys:")
    print(f"   key1: {cache.get('key1')} (should be None - evicted)")
    print(f"   key2: {cache.get('key2')} (should be 'value2')")
    print(f"   key3: {cache.get('key3')} (should be 'value3')")
    
    print("\n7. Waiting 6 seconds for TTL expiration...")
    time.sleep(6)
    
    print("\n8. Checking keys after TTL:")
    print(f"   key2: {cache.get('key2')} (should be None - expired)")
    print(f"   key3: {cache.get('key3')} (should be None - expired)")
    
    print("\n=== Test Complete ===")
    
    # Print final stats
    stats = cache.get_stats()
    print("\nFinal cache stats:")
    print(f"  Hits: {stats['hits']}")
    print(f"  Misses: {stats['misses']}")
    print(f"  Evictions: {stats['evictions']}")

if __name__ == "__main__":
    test_cache()
