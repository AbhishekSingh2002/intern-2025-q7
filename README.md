# Mistral API Chatbot with LRU Cache

A high-performance chatbot implementation using Mistral AI's API, featuring an efficient in-memory LRU cache with TTL for optimal response times and reduced API costs.

## ✨ Features

- **🚀 High Performance**: Cached responses served in milliseconds
- **💾 Efficient Caching**: LRU (Least Recently Used) eviction policy
- **⏱️ TTL Support**: Automatic cache expiration (default: 5 minutes)
- **🔒 Thread-Safe**: Safe for concurrent access with proper locking
- **📊 Detailed Metrics**: Track hits, misses, and hit rate
- **⚡ Rate Limiting**: Configurable request throttling
- **🧠 Conversation Memory**: Maintains context for natural interactions

## 🗃️ Cache Strategy

- **Algorithm**: LRU with TTL expiration
- **Default Size**: 50 entries (configurable)
- **Default TTL**: 300 seconds (5 minutes)
- **Key Generation**: SHA256 hash of user input (case-insensitive)
- **Thread Safety**: Thread-safe implementation with locks
- **Automatic Cleanup**: Expired entries removed on access

## 🛠️ Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Create a `.env` file with your Mistral API key:
   ```
   MISTRAL_API_KEY=your_api_key_here
   ```

3. Run the chatbot:
   ```bash
   python src/main.py
   ```

## 🚀 Quick Start

```python
from src.main import CachedChatbot

# Initialize with custom settings
chatbot = CachedChatbot(
    api_key="your_mistral_api_key",
    memory_k=2,         # Keep last 2 exchanges in memory
    rate_limit=100,     # Max 100 requests per minute
    cache_size=50,      # Max cache entries
    cache_ttl=300       # 5-minute TTL
)

# First query - will call the API and cache the result
response1 = chatbot.chat("What is machine learning?")

# Same query - served from cache (instant response)
response2 = chatbot.chat("What is machine learning?")

# Different query - will call the API
response3 = chatbot.chat("What is deep learning?")

# Get cache statistics
stats = chatbot.get_cache_stats()
print(f"Cache hit rate: {stats['hit_rate_percent']}%")
```

## 📊 Cache Performance

- **Cache Hits**: Near-instant responses (sub-millisecond)
- **Cache Misses**: Full API call to Mistral AI
- **Hit Rate**: Tracks percentage of requests served from cache
- **Eviction**: LRU entries removed when capacity is reached
- **TTL**: Entries automatically expire after configured TTL

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run all tests
python comprehensive_cache_test.py

# Run specific test file
python test_ttl_cache.py
python direct_cache_test.py
```

### Test Coverage

1. **Basic Cache Operations**
   - Add/retrieve items
   - Update existing keys
   - Cache statistics

2. **Cache Eviction**
   - LRU eviction policy
   - Size limits enforcement

3. **TTL Expiration**
   - Time-based expiration
   - Automatic cleanup

4. **Concurrent Access**
   - Thread safety
   - Race condition prevention

5. **Edge Cases**
   - Empty keys
   - Large values
   - None values
   - Non-string keys

6. **Chatbot Integration**
   - End-to-end testing
   - Real API interactions
   - Performance metrics

## 📝 Commands (Interactive Mode)

- `quit`/`exit`/`q`: Exit the chatbot
- `clear`: Clear conversation memory
- `history`: Show conversation history
- `cache-stats`: Display cache statistics
- `clear-cache`: Clear the cache
- `status`: Show system status
- `test-cache`: Run cache demonstration

## 📈 Performance Tips

1. **Optimal Cache Size**: Balance between memory usage and hit rate
2. **TTL Tuning**: Adjust based on how frequently responses should be refreshed
3. **Batch Requests**: Group related queries when possible
4. **Monitor Hit Rate**: Aim for >60% for optimal performance
5. **Use Clear Cache**: Periodically clear cache for fresh responses

## Implementation Details

- **TTLCache**: Core caching implementation with LRU and TTL
- **TokenBucket**: Rate limiting implementation
- **CachedChatbot**: Main chatbot class with caching and conversation memory
- **Structured Logging**: JSON-formatted logs for observability

## License

MIT
