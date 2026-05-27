import requests

def test_standup():
    print("Testing Daily Standup API...")
    url = "http://localhost:8000/api/standup"
    data = {
        "user_name": "Test User",
        "yesterday_activity": "Reviewed code",
        "today_activity": "Testing standup feature",
        "blockers": "None"
    }
    
    # Create
    print("Creating standup...")
    r_post = requests.post(url, json=data)
    print("POST Response:", r_post.status_code)
    if r_post.status_code == 200:
        print("Success:", r_post.json())
    else:
        print("Failed:", r_post.text)
        
    # Read
    print("Reading standups...")
    r_get = requests.get(url)
    print("GET Response:", r_get.status_code)
    if r_get.status_code == 200:
        print("Success:", len(r_get.json()), "records found")
    else:
        print("Failed:", r_get.text)

if __name__ == "__main__":
    test_standup()
