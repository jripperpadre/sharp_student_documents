import os
from dotenv import load_dotenv

# Load .env variables
load_dotenv()

print("=== PayPal Environment Variables ===")
print(f"PAYPAL_CLIENT_ID: {os.getenv('PAYPAL_CLIENT_ID')}")
print(f"PAYPAL_CLIENT_SECRET: {os.getenv('PAYPAL_CLIENT_SECRET')}")
print(f"PAYPAL_MODE: {os.getenv('PAYPAL_MODE')}")

# Test PayPal API
import requests

client_id = os.getenv('PAYPAL_CLIENT_ID')
client_secret = os.getenv('PAYPAL_CLIENT_SECRET')

if client_id and client_secret:
    try:
        resp = requests.post(
            "https://api-m.sandbox.paypal.com/v1/oauth2/token",
            auth=(client_id, client_secret),
            data={"grant_type": "client_credentials"},
        )
        print(f"\n=== PayPal API Test ===")
        print(f"Status Code: {resp.status_code}")
        if resp.status_code == 200:
            print("✅ PayPal API connection successful!")
        else:
            print(f"❌ Error: {resp.text}")
    except Exception as e:
        print(f"❌ Exception: {e}")
else:
    print("❌ Missing PayPal credentials in environment")
