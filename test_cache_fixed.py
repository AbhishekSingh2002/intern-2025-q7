import os
import logging
import time
from typing import Dict, Any
from dotenv import load_dotenv

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('cache_test.log')
    ]
)

logger = logging.getLogger(__name__)

class CacheTestRunner:
    def __init__(self):
        load_dotenv()
        self.api_key = os.getenv("MISTRAL_API_KEY")
        if not self.api_key:
            raise ValueError("MISTRAL_API_KEY not found in .env file")
        
        # Initialize chatbot with small cache for testing
        self.chatbot = self._init_chatbot()
    
    def _init_chatbot(self):
        return CachedChatbot(
            api_key=self.api_key,
            memory_k=2,      # Remember last 2 exchanges
            rate_limit=100,  # High rate limit for testing
            cache_size=3,    # Small cache for testing eviction
            cache_ttl=300    # 5 minutes
        )
    
    def ask(self, question: str, expected_cache: str = "miss") -> str:
        """Ask a question and verify cache behavior."""
        print(f"\n{'='*80}\nQ: {question}")
        print(f"Expected cache: {expected_cache.upper()}")
        
        # Get initial cache stats
        stats_before = self.chatbot.get_cache_stats()
        
        # Time the response
        start_time = time.time()
        response = self.chatbot.chat(question)
        response_time = (time.time() - start_time) * 1000  # in ms
        
        # Get updated stats
        stats_after = self.chatbot.get_cache_stats()
        
        # Determine cache hit/miss
        was_cached = stats_after['hits'] > stats_before['hits']
        cache_status = "HIT" if was_cached else "MISS"
        
        # Print results
        print(f"A: {response[:150]}...")
        print(f"\n[Cache {cache_status}] Response time: {response_time:.2f}ms")
        print("\nCache stats:")
        self._print_stats(stats_after)
        
        # Verify expected behavior
        if expected_cache.lower() == "hit" and not was_cached:
            print("\n⚠️  WARNING: Expected cache hit but got a miss!")
        elif expected_cache.lower() == "miss" and was_cached:
            print("\n⚠️  WARNING: Expected cache miss but got a hit!")
            
        return response
    
    def _print_stats(self, stats: Dict[str, Any]) -> None:
        """Print formatted cache statistics."""
        print(f"  Size: {stats['size']}/{stats['max_size']}")
        print(f"  Hits: {stats['hits']}")
        print(f"  Misses: {stats['misses']}")
        print(f"  Hit Rate: {stats['hit_rate_percent']}%")
        print(f"  Evictions: {stats['evictions']}")
    
    def run_tests(self):
        """Run a series of tests to verify cache behavior."""
        try:
            # Test 1: Initial query (should miss)
            print("\n" + "="*50 + "\nTEST 1: Initial Query (should miss)\n" + "="*50)
            response1 = self.ask("What is Python?", expected_cache="miss")
            
            # Test 2: Same query (should hit)
            print("\n" + "="*50 + "\nTEST 2: Same Query (should hit)\n" + "="*50)
            response2 = self.ask("What is Python?", expected_cache="hit")
            
            # Verify responses are identical
            if response1 != response2:
                print("\n⚠️  WARNING: Cached response does not match original response!")
            
            # Test 3: Different query (should miss)
            print("\n" + "="*50 + "\nTEST 3: Different Query (should miss)\n" + "="*50)
            self.ask("What is JavaScript?", expected_cache="miss")
            
            # Test 4: First query again (should still hit)
            print("\n" + "="*50 + "\nTEST 4: First Query Again (should hit)\n" + "="*50)
            self.ask("What is Python?", expected_cache="hit")
            
            # Test 5: Clear cache and verify
            print("\n" + "="*50 + "\nTEST 5: Clear Cache\n" + "="*50)
            print("Clearing cache...")
            self.chatbot.clear_cache()
            self.ask("What is Python?", expected_cache="miss")
            
            # Print final stats
            print("\n" + "="*50 + "\nFINAL CACHE STATISTICS\n" + "="*50)
            self._print_stats(self.chatbot.get_cache_stats())
            
        except Exception as e:
            logger.error(f"Test failed: {str(e)}", exc_info=True)
            raise

def main():
    try:
        print("Starting cache test...")
        tester = CacheTestRunner()
        tester.run_tests()
        print("\n✅ All tests completed successfully!")
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        return 1
    return 0

if __name__ == "__main__":
    # Import here to avoid circular imports
    from src.main import CachedChatbot
    exit(main())
