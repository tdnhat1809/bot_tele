import re
import requests

# Gọi API tempmail
mail_id = 446027
url = f"https://tempmail.id.vn/api/email/{mail_id}"
headers = {
    "Accept": "application/json",
    "Authorization": "Bearer 7406|SjGRFWaci4lSYd6cTwe6udlS2ScTt9E3zb35Soox7b77b6bb"
}

response = requests.get(url, headers=headers)

print("Status Code:", response.status_code)
print("Response:", response.json())
