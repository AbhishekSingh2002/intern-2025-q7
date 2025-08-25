import os
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import after setting up environment
from src.main import TTLCache, TokenBucket

def test_ttl_cache():
    print("=== Testing TTLCache ===")
    
    # Create a small cache with 2 entries and 5-second TTL
    cache = TTLCache(max_size=2, ttl_seconds=5)
    
    # Test 1: Add items to cache
    print("\nAdding items to cache...")
    cache.put("key1", "value1")
    cache.put("key2", "value2")
    
    # Should be in cache
    print(f"'key1' in cache: {'key1' in cache.cache}")
    print(f"'key2' in cache: {'key2' in cache.cache}")
    
    # Test 2: Get items from cache
    print("\nGetting items from cache...")
    print(f"key1: {cache.get('key1')}")  # Should return 'value1'
    print(f"key2: {cache.get('key2')}")  # Should return 'value2'
    
    # Test 3: Add a third item (should evict key1)
    print("\nAdding third item (should evict key1)...")
    cache.put("key3", "value3")
    
    print(f"'key1' in cache: {'key1' in cache.cache}")
    print(f"'key2' in cache: {'key2' in cache.cache}")
    print(f"'key3' in cache: {'key3' in cache.cache}")
    
    # Test 4: Test TTL expiration
    print("\nTesting TTL expiration (waiting 6 seconds)...")
    time.sleep(6)
    
    print(f"key2 after TTL: {cache.get('key2')}")  # Should be None (expired)
    print(f"key3 after TTL: {cache.get('key3')}")  # Should be None (expired)
    
    # Print cache stats
    stats = {
        'hits': cache.hits,
        'misses': cache.misses,
        'evictions': cache.evictions,
        'size': len(cache.cache)
    }
    print("\nFinal cache stats:", stats)

def test_token_bucket():
    print("\n=== Testing TokenBucket ===")
    
    # Create a token bucket with 2 tokens, refilling 1 token every 2 seconds
    bucket = TokenBucket(capacity=2, refill_rate=1, refill_period=2.0)
    
    print("Initial tokens:", bucket.tokens)
    
    # Consume 1 token
    print("\nConsuming 1 token...")
    result = bucket.consume(1)
    print(f"Consume successful: {result}")
    print("Remaining tokens:", bucket.tokens)
    
    # Consume another token
    print("\nConsuming 1 more token...")
    result = bucket.consume(1)
    print(f"Consume successful: {result}")
    print("Remaining tokens:", bucket.tokens)
    
    # Try to consume another token (should fail)
    print("\nTrying to consume another token (should fail)...")
    result = bucket.consume(1)
    print(f"Consume successful: {result}")
    
    # Wait for token to refill
    print("\nWaiting 3 seconds for token to refill...")
    time.sleep(3)
    print("Tokens after wait:", bucket.tokens)
    
    # Try consuming again (should work now)
    print("\nTrying to consume token after refill...")
    result = bucket.consume(1)
    print(f"Consume successful: {result}")
    print("Remaining tokens:", bucket.tokens)

if __name__ == "__main__":
    test_ttl_cache()
    test_token_bucket()
