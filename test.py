import re
import requests

# Gọi API tempmail
url = "https://tempmail.id.vn/api/email"
headers = {
    "Accept": "application/json",
    "Authorization": "Bearer 7438|ynMxhNL0xdZFwPjNE3e6wQBh7mr9McQCW0Wht7aL236b4c3a"
}

response = requests.get(url, headers=headers)

print("Status Code:", response.status_code)
print("Response:", response.json())
with open("tempmail.json", "w") as f:
    f.write(response.text)