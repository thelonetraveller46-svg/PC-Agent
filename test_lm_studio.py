import asyncio
import sys
sys.path.insert(0, '.')
from backend.utils.ollama_service import ollama_service

async def main():
    print("Checking LM Studio connection...")
    is_up = await ollama_service.check_connection()
    print("Is LM Studio up?", is_up)
    
    if is_up:
        print("\nTesting generation...")
        res = await ollama_service.generate_response("Say hello world in one word!")
        print("Response:", res)

if __name__ == '__main__':
    asyncio.run(main())
