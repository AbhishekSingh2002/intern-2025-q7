import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.main import TTLCache

def test_ttl_cache():
    print("=== Testing TTLCache ===\n")
    
    # Create a cache with size 2 and 5-second TTL
    cache = TTLCache(max_size=2, ttl_seconds=5)
    
    # Test 1: Add and get an item
    print("1. Adding key1=value1")
    cache.put("key1", "value1")
    print(f"   Get key1: {cache.get('key1')} (should be 'value1')")
    
    # Test 2: Add another item
    print("\n2. Adding key2=value2")
    cache.put("key2", "value2")
    print(f"   Get key1: {cache.get('key1')} (should be 'value1')")
    print(f"   Get key2: {cache.get('key2')} (should be 'value2')")
    
    # Test 3: Add third item (should evict key1)
    print("\n3. Adding key3=value3 (should evict key1)")
    cache.put("key3", "value3")
    print(f"   Get key1: {cache.get('key1')} (should be None - evicted)")
    print(f"   Get key2: {cache.get('key2')} (should be 'value2')")
    print(f"   Get key3: {cache.get('key3')} (should be 'value3')")
    
    # Print final stats
    stats = cache.get_stats()
    print("\n=== Final Cache Stats ===")
    print(f"Hits: {stats['hits']}")
    print(f"Misses: {stats['misses']}")
    print(f"Evictions: {stats['evictions']}")
    print(f"Size: {stats['size']}")

if __name__ == "__main__":
    test_ttl_cache()
