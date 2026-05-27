import requests
import json
import sys

def verify():
    url = "http://127.0.0.1:8001/api/chat"
    payload = {"query": "What is error 17 on the U82?", "region": "Global"}
    
    print("📡 Querying Orchestrator (Port 8001)...")
    try:
        r = requests.post(url, json=payload)
        if r.status_code == 200:
            ans = r.json().get('answer', 'No answer')
            # Replace non-ascii for clean terminal output
            clean_ans = ans.encode('ascii', 'ignore').decode('ascii')
            print("\n" + "="*50)
            print("🚀 AI RESPONSE FOR ERROR 17 (U82):")
            print("="*50)
            print(clean_ans)
            print("="*50)
        else:
            print(f"Error: {r.status_code}")
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == "__main__":
    verify()
