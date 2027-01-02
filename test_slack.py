import os
import json
import urllib.request

webhook_url = os.environ["SLACK_WEBHOOK_URL"]

message = {
    "text": "AIニュース自動配信システムのテストです！"
}

data = json.dumps(message).encode("utf-8")

request = urllib.request.Request(
    webhook_url,
    data=data,
    headers={"Content-Type": "application/json"},
    method="POST"
)

with urllib.request.urlopen(request, timeout=10) as response:
    print("HTTP status:", response.status)
    print(response.read().decode("utf-8"))
    