import urllib.request
import json

def test_api():
    url = "http://127.0.0.1:8000/api/chat"
    data = {"message": "What is error 17 on the U82?"}
    
    req = urllib.request.Request(url, method="POST")
    req.add_header('Content-Type', 'application/json')
    data_bytes = json.dumps(data).encode('utf-8')
    
    try:
        with urllib.request.urlopen(req, data=data_bytes) as response:
            result = json.loads(response.read().decode('utf-8'))
            print("=== LLM RESPONSE ===")
            print(result.get("response", "No 'response' key in output"))
            print("====================")
    except Exception as e:
        print(f"Failed to reach API: {e}")

if __name__ == "__main__":
    test_api()
