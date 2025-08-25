print("Testing Python environment...")
try:
    import sys
    print(f"Python version: {sys.version}")
    
    print("\nTesting imports...")
    import os
    import hashlib
    import threading
    from typing import Dict, Optional, Any, Tuple
    from collections import OrderedDict
    from dotenv import load_dotenv
    from langchain.memory import ConversationBufferMemory
    from langchain_mistralai import ChatMistralAI
    from langchain.schema import HumanMessage, AIMessage
    import structlog
    
    print("✅ All imports successful!")
    
    # Test environment variables
    print("\nTesting environment variables...")
    load_dotenv()
    api_key = os.getenv("MISTRAL_API_KEY")
    print(f"MISTRAL_API_KEY: {'Set' if api_key else 'Not set'}")
    
    # Test basic functionality
    print("\nTesting basic functionality...")
    cache_key = hashlib.sha256("test".encode('utf-8')).hexdigest()
    print(f"SHA256 hash of 'test': {cache_key}")
    
    print("\n✅ Environment test completed successfully!")
    
except Exception as e:
    print(f"\n❌ Error: {str(e)}", file=sys.stderr)
