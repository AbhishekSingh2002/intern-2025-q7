import os
import sys
from dotenv import load_dotenv

def check_environment():
    # Load environment variables
    load_dotenv()
    
    print("=== Environment Check ===")
    
    # Check Python version
    print(f"Python Version: {sys.version}")
    
    # Check environment variables
    print("\n=== Environment Variables ===")
    print(f"MISTRAL_API_KEY: {'Set' if os.getenv('MISTRAL_API_KEY') else 'Not Set'}")
    
    # Try to import required packages
    print("\n=== Package Imports ===")
    try:
        from langchain_core.messages import HumanMessage, AIMessage
        from langchain_mistralai import ChatMistralAI
        from langchain.memory import ConversationBufferMemory
        print("✅ All required packages are installed")
    except ImportError as e:
        print(f"❌ Missing package: {e}")
    
    # Check file structure
    print("\n=== File Structure Check ===")
    required_files = [
        "src/main.py",
        "requirements.txt",
        ".env"
    ]
    
    for file in required_files:
        exists = os.path.exists(file)
        print(f"{'✅' if exists else '❌'} {file} {'exists' if exists else 'missing'}")

if __name__ == "__main__":
    check_environment()
