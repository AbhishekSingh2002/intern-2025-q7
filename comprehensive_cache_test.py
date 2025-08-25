import os
import time
import threading
import random
from datetime import datetime
from dotenv import load_dotenv
from src.main import CachedChatbot, TTLCache

def print_test_header(title):
    print("\n" + "="*80)
    print(f"TEST: {title}".center(80))
    print("="*80)

def test_basic_cache_operations():
    print_test_header("1. Basic Cache Operations")
    
    cache = TTLCache(max_size=3, ttl_seconds=10)
    
    # Test 1.1: Add and get items
    print("\n1.1 Adding items to cache...")
    cache.put("key1", "value1")
    cache.put("key2", "value2")
    
    print(f"   key1: {cache.get('key1')} (expected: value1)")
    print(f"   key2: {cache.get('key2')} (expected: value2)")
    
    # Test 1.2: Update existing key
    print("\n1.2 Updating key1...")
    cache.put("key1", "updated_value1")
    print(f"   key1: {cache.get('key1')} (expected: updated_value1)")
    
    # Test 1.3: Check cache stats
    stats = cache.get_stats()
    print("\n1.3 Cache stats:")
    print(f"   Hits: {stats['hits']} (expected: >=3)")
    print(f"   Misses: {stats['misses']} (expected: 0)")
    print(f"   Size: {stats['size']} (expected: 2)")

def test_cache_eviction():
    print_test_header("2. Cache Eviction")
    
    cache = TTLCache(max_size=2, ttl_seconds=10)
    
    # Add items to fill cache
    print("\n2.1 Filling cache...")
    cache.put("key1", "value1")
    cache.put("key2", "value2")
    
    # Add third item to trigger eviction
    print("\n2.2 Adding third item (should evict key1)...")
    cache.put("key3", "value3")
    
    # Check which keys are still in cache
    print(f"   key1: {cache.get('key1')} (expected: None - evicted)")
    print(f"   key2: {cache.get('key2')} (expected: value2)")
    print(f"   key3: {cache.get('key3')} (expected: value3)")
    
    # Check eviction count
    stats = cache.get_stats()
    print(f"\n2.3 Evictions: {stats['evictions']} (expected: 1)")

def test_ttl_expiration():
    print_test_header("3. TTL Expiration")
    
    cache = TTLCache(max_size=3, ttl_seconds=2)  # 2 second TTL
    
    # Add an item
    print("\n3.1 Adding key with 2s TTL...")
    cache.put("key1", "value1")
    print(f"   key1: {cache.get('key1')} (expected: value1)")
    
    # Wait for TTL to expire
    print("\n3.2 Waiting for TTL to expire (3 seconds)...")
    time.sleep(3)
    
    # Check if item expired
    print(f"   key1 after TTL: {cache.get('key1')} (expected: None - expired)")
    
    # Check cache stats
    stats = cache.get_stats()
    print(f"\n3.3 Cache stats:")
    print(f"   Misses: {stats['misses']} (expected: 1 - from expired item)")

def test_concurrent_access():
    print_test_header("4. Concurrent Access")
    
    cache = TTLCache(max_size=10, ttl_seconds=10)
    
    def worker(worker_id):
        for i in range(5):
            key = f"worker{worker_id}_{i}"
            value = f"value_{worker_id}_{i}"
            cache.put(key, value)
            time.sleep(0.1)  # Simulate work
            result = cache.get(key)
            print(f"   Worker {worker_id}: {key} = {result}")
    
    # Start multiple worker threads
    print("\n4.1 Starting worker threads...")
    threads = []
    for i in range(3):
        t = threading.Thread(target=worker, args=(i,))
        threads.append(t)
        t.start()
    
    # Wait for all threads to complete
    for t in threads:
        t.join()
    
    # Check cache stats
    stats = cache.get_stats()
    print("\n4.2 Cache stats after concurrent access:")
    print(f"   Size: {stats['size']}")
    print(f"   Hits: {stats['hits']}")
    print(f"   Misses: {stats['misses']}")

def test_edge_cases():
    print_test_header("5. Edge Cases")
    
    cache = TTLCache(max_size=2, ttl_seconds=1)
    
    # Test 5.1: Empty key
    print("\n5.1 Testing empty key...")
    cache.put("", "empty_value")
    print(f"   Empty key: {cache.get('')} (expected: empty_value)")
    
    # Test 5.2: Large value
    print("\n5.2 Testing large value...")
    large_value = "x" * 10000
    cache.put("large", large_value)
    print(f"   Large value retrieved: {len(cache.get('large'))} chars (expected: 10000)")
    
    # Test 5.3: None values
    print("\n5.3 Testing None values...")
    cache.put("none_key", None)
    print(f"   None value: {cache.get('none_key')} (expected: None)")
    
    # Test 5.4: Non-string keys
    print("\n5.4 Testing non-string keys...")
    cache.put(123, "number_key")
    print(f"   Number key: {cache.get(123)} (expected: number_key)")

def test_chatbot_integration():
    print_test_header("6. Chatbot Integration Test")
    
    load_dotenv()
    api_key = os.getenv("MISTRAL_API_KEY")
    if not api_key:
        print("Error: MISTRAL_API_KEY not found in .env file")
        return
    
    # Create chatbot with small cache
    chatbot = CachedChatbot(
        api_key=api_key,
        memory_k=2,
        rate_limit=100,
        cache_size=3,
        cache_ttl=10
    )
    
    def ask(question):
        print(f"\nQ: {question}")
        start = time.time()
        response = chatbot.chat(question)
        end = time.time()
        stats = chatbot.get_cache_stats()
        print(f"A: {response[:100]}...")
        print(f"Time: {(end-start)*1000:.2f}ms")
        print(f"Cache stats - Hits: {stats['hits']}, Misses: {stats['misses']}, Size: {stats['size']}")
        return response
    
    # Test 6.1: Initial query
    print("\n6.1 Initial query (should miss)")
    r1 = ask("What is artificial intelligence?")
    
    # Test 6.2: Same query (should hit)
    print("\n6.2 Same query (should hit)")
    r2 = ask("What is artificial intelligence?")
    
    # Test 6.3: Different query (should miss)
    print("\n6.3 Different query (should miss)")
    r3 = ask("What is machine learning?")
    
    # Test 6.4: Third query to fill cache
    print("\n6.4 Third query (should miss, cache now full)")
    r4 = ask("What is deep learning?")
    
    # Test 6.5: Fourth query (should cause eviction)
    print("\n6.5 Fourth query (should cause eviction)")
    r5 = ask("What is neural network?")
    
    # Test 6.6: Wait for TTL to expire
    print("\n6.6 Waiting for TTL to expire...")
    time.sleep(11)
    
    # Test 6.7: Query after TTL (should miss)
    print("\n6.7 Query after TTL (should miss)")
    r6 = ask("What is artificial intelligence?")
    
    # Print final stats
    stats = chatbot.get_cache_stats()
    print("\n=== Final Chatbot Cache Stats ===")
    print(f"Hits: {stats['hits']}")
    print(f"Misses: {stats['misses']}")
    print(f"Hit Rate: {stats['hit_rate_percent']}%")
    print(f"Evictions: {stats['evictions']}")
    print(f"Cache Size: {stats['size']}")

def run_all_tests():
    print("="*80)
    print("STARTING COMPREHENSIVE CACHE TEST SUITE".center(80))
    print("="*80)
    
    start_time = time.time()
    
    try:
        test_basic_cache_operations()
        test_cache_eviction()
        test_ttl_expiration()
        test_concurrent_access()
        test_edge_cases()
        test_chatbot_integration()
    except Exception as e:
        print(f"\n❌ TEST FAILED: {str(e)}")
        raise
    finally:
        duration = time.time() - start_time
        print("\n" + "="*80)
        print(f"TEST SUITE COMPLETED IN {duration:.2f} SECONDS".center(80))
        print("="*80)

if __name__ == "__main__":
    run_all_tests()
