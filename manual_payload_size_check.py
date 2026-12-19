import json
import urllib.request
import urllib.error
import getpass

api_key = getpass.getpass("Enter your API key: ")

payload = {
    "event_type": "order.created",
    "payload": {
        "data": "A" * (1024 * 1024)
    }
}

data = json.dumps(payload).encode("utf-8")

request = urllib.request.Request(
    "http://127.0.0.1:8000/v1/events/",
    data=data,
    headers={
        "Authorization": f"Bearer {api_key}",
        "Idempotency-Key": "oversized-test-001",
        "Content-Type": "application/json"
    },
    method="POST"
)

try:
    response = urllib.request.urlopen(request)
    print("Status:", response.status)
    print("Response:", response.read().decode())

except urllib.error.HTTPError as error:
    print("Status:", error.code)
    print("Response:", error.read().decode())