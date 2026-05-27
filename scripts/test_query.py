import requests
import json

def test_query():
    url = "http://127.0.0.1:8001/api/chat"
    payload = {
        "query": "What is error 17 on the U82?",
        "region": "Global"
    }
    headers = {
        "Content-Type": "application/json"
    }
    
    print("📡 Sending test query to Orchestrator...")
    try:
        response = requests.post(url, json=payload, headers=headers)
        if response.status_code == 200:
            result = response.json()
            print("\n--- AGENT RESPONSE ---")
            print(f"Intent: {result.get('intent')}")
            print(f"Answer:\n{result.get('answer')}")
            print("\n--- METADATA ---")
            print(f"Sources: {result.get('sources')}")
        else:
            print(f"❌ Request failed with status: {response.status_code}")
            print(response.text)
    except Exception as e:
        print(f"❌ Error occurred: {e}")

if __name__ == "__main__":
    test_query()
