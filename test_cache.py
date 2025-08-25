import os
from dotenv import load_dotenv
from src.main import CachedChatbot

def test_cache():
    load_dotenv()
    
    api_key = os.getenv("MISTRAL_API_KEY")
    if not api_key:
        print("Please set MISTRAL_API_KEY in your .env file")
        return
    
    # Create chatbot with very small cache for testing
    chatbot = CachedChatbot(
        api_key=api_key,
        memory_k=2,      # Remember last 2 exchanges
        rate_limit=100,  # High rate limit for testing
        cache_size=2,    # Very small cache
        cache_ttl=300    # 5 minutes
    )
    
    # Test 1: First query (should miss cache)
    print("\n=== Test 1: First query (should miss cache) ===")
    response1 = chatbot.chat("What is Python?")
    print(f"Response 1: {response1[:100]}...")
    print(f"Cache stats: {chatbot.get_cache_stats()}")
    
    # Test 2: Same query (should hit cache)
    print("\n=== Test 2: Same query (should hit cache) ===")
    response2 = chatbot.chat("What is Python?")
    print(f"Response 2: {response2[:100]}...")
    print(f"Cache stats: {chatbot.get_cache_stats()}")
    
    # Test 3: Different query (should miss and potentially evict)
    print("\n=== Test 3: Different query (should miss) ===")
    response3 = chatbot.chat("What is JavaScript?")
    print(f"Response 3: {response3[:100]}...")
    print(f"Cache stats: {chatbot.get_cache_stats()}")
    
    # Test 4: First query again (should be in cache if not evicted)
    print("\n=== Test 4: First query again (should be in cache if not evicted) ===")
    response4 = chatbot.chat("What is Python?")
    print(f"Response 4: {response4[:100]}...")
    print(f"Cache stats: {chatbot.get_cache_stats()}")
    
    # Print final cache contents
    print("\n=== Final Cache Contents ===")
    print(f"Cache size: {chatbot.get_cache_stats()['size']}")
    print(f"Cache hits: {chatbot.get_cache_stats()['hits']}")
    print(f"Cache misses: {chatbot.get_cache_stats()['misses']}")
    print(f"Cache evictions: {chatbot.get_cache_stats()['evictions']}")

if __name__ == "__main__":
    test_cache()
