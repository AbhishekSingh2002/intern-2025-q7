import os
import time
from dotenv import load_dotenv
from src.main import CachedChatbot

def test_chatbot_cache():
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
        cache_size=2,
        cache_ttl=300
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
    
    print("=== Testing Chatbot Cache ===")
    
    # First query - should miss
    print("\n1. First query (should miss)")
    r1 = ask("What is Python?")
    
    # Same query - should hit
    print("\n2. Same query (should hit)")
    r2 = ask("What is Python?")
    
    # Different query - should miss
    print("\n3. Different query (should miss)")
    r3 = ask("What is JavaScript?")
    
    # First query again - should hit
    print("\n4. First query again (should hit)")
    r4 = ask("What is Python?")
    
    # Verify responses
    print("\n=== Verifying Responses ===")
    print(f"First and second responses match: {r1 == r2}")
    print(f"First and fourth responses match: {r1 == r4}")
    
    # Print final stats
    stats = chatbot.get_cache_stats()
    print("\n=== Final Cache Stats ===")
    print(f"Hits: {stats['hits']}")
    print(f"Misses: {stats['misses']}")
    print(f"Hit Rate: {stats['hit_rate_percent']}%")
    print(f"Evictions: {stats['evictions']}")
    print(f"Cache Size: {stats['size']}")

if __name__ == "__main__":
    test_chatbot_cache()
