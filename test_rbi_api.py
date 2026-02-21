import requests
import json

# Test the RBI API
url = "http://localhost:5000/api/process-trade"

payload = {
    "bank_a_lei": "549300RXQPK7W7ODW244",
    "bank_b_lei": "529900VJF1UT24P4TX07",
    "asset_class": "Interest Rate",
    "is_cleared": False,
    "platform": "OTC",
    "is_cross_border": False,
    "role": "creator",
    "initiated_by": "bank_a"
}

try:
    resp = requests.post(url, json=payload)
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")
