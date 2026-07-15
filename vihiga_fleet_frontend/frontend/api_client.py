import requests

BASE_URL = "http://127.0.0.1:8000/api/v1/telematics"


def get_vehicles():
    try:
        response = requests.get(f"{BASE_URL}/vehicles", timeout=8)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"Error fetching vehicles: {e}")
    return []
