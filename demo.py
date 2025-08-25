"""
Demo script showing caching functionality and performance.
"""
import os
import time
from dotenv import load_dotenv
from src.main import CachedChatbot

def demo():
    load_dotenv()
    
    api_key = os.getenv("MISTRAL_API_KEY")
    if not api_key:
        print("Please set MISTRAL_API_KEY in your .env file")
        return
    
    # Create chatbot with small cache for demo
    chatbot = CachedChatbot(
        api_key=api_key,
        memory_k=4,
        rate_limit=10,
        cache_size=5,   # Small cache for demo
        cache_ttl=300   # 5 minutes
    )
    
    print("=== LRU Cache + TTL Demo ===")
    print("Cache: 5 entries max, 5-minute TTL")
    print("This demo shows caching performance and LRU eviction.\n")
    
    # Demo messages to test caching
    messages = [
        "What is artificial intelligence?",
        "Explain machine learning briefly",
        "What is artificial intelligence?",  # Repeat - should be cache hit
        "Tell me about neural networks",
        "What is deep learning?",
        "Explain machine learning briefly",  # Repeat - should be cache hit
        "What are transformers in AI?",      # This should evict oldest entry
        "What is artificial intelligence?",  # This might be evicted by now
    ]
    
    print("Sending messages and measuring response times...\n")
    
    for i, message in enumerate(messages, 1):
        print(f"Message {i}: {message}")
        
        try:
            start_time = time.time()
            response = chatbot.chat(message)
            response_time = time.time() - start_time
            
            print(f"Response ({response_time:.3f}s): {response[:80]}...")
            
            # Show cache stats after each request
            stats = chatbot.get_cache_stats()
            print(f"Cache: {stats['size']}/5 entries, {stats['hit_rate_percent']}% hit rate, "
                  f"H:{stats['hits']}/M:{stats['misses']}/E:{stats['evictions']}")
            
        except Exception as e:
            print(f"Error: {e}")
        
        print("-" * 70)
        time.sleep(0.5)  # Small delay for demo clarity
    
    # Final cache analysis
    print("\n=== Final Cache Analysis ===")
    final_stats = chatbot.get_cache_stats()
    print(f"Total requests: {final_stats['hits'] + final_stats['misses']}")
    print(f"Cache hits: {final_stats['hits']} ({final_stats['hit_rate_percent']}%)")
    print(f"Cache misses: {final_stats['misses']}")
    print(f"Evictions: {final_stats['evictions']}")
    print(f"Final cache size: {final_stats['size']}/{final_stats['max_size']}")
    
    if final_stats['hit_rate_percent'] > 0:
        print(f"\n🎉 Caching provided {final_stats['hit_rate_percent']}% speedup!")
    else:
        print(f"\n📝 No cache hits in this demo - try repeating some questions!")

if __name__ == "__main__":
    demo()
