import requests
import time

URL = "http://localhost:8000/query"

def test_backend():
    print("Testing backend API...")
    
    # Test 1: Health check
    try:
        r = requests.get("http://localhost:8000/health")
        print(f"Health check: {r.status_code} - {r.json()}")
    except Exception as e:
        print(f"Health check failed: {e}")
        return

    # Test 2: Valid query
    query = {"question": "How to create a Khalti account?"}
    print(f"Sending query: {query}")
    try:
        r = requests.post(URL, json=query)
        if r.status_code == 200:
            print(f"Response: {r.json()}")
        else:
            print(f"Error: {r.status_code} - {r.text}")
    except Exception as e:
        print(f"Query failed: {e}")

    # Test 3: Irrelevant query
    query = {"question": "What is the capital of Mars?"}
    print(f"Sending irrelevant query: {query}")
    try:
        r = requests.post(URL, json=query)
        print(f"Response: {r.json()}")
    except Exception as e:
        print(f"Query failed: {e}")

if __name__ == "__main__":
    # Wait for server to start if running in automation
    # time.sleep(5) 
    test_backend()
