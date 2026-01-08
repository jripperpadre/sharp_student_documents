import os
import sys
import requests

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sharp_student_documents'))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sharp_student_documents.settings')

# Load .env from root directory
from dotenv import load_dotenv
load_dotenv()  # This should load from the current directory (root)

import django
django.setup()

from django.conf import settings

print("=== Django PayPal Credentials Test ===")
client_id = getattr(settings, 'PAYPAL_CLIENT_ID', None)
client_secret = getattr(settings, 'PAYPAL_CLIENT_SECRET', None)

print(f"PAYPAL_CLIENT_ID from Django: {client_id[:20] if client_id else 'NOT_FOUND'}...")
print(f"PAYPAL_CLIENT_SECRET from Django: {'SET' if client_secret else 'NOT_FOUND'}")
print(f"PAYPAL_MODE from Django: {getattr(settings, 'PAYPAL_MODE', 'NOT_FOUND')}")

# Test with both Django settings and direct env
print("\n=== Direct Environment Test ===")
print(f"Direct PAYPAL_CLIENT_ID: {os.getenv('PAYPAL_CLIENT_ID', 'NOT_FOUND')[:20] if os.getenv('PAYPAL_CLIENT_ID') else 'NOT_FOUND'}...")
print(f"Direct PAYPAL_CLIENT_SECRET: {'SET' if os.getenv('PAYPAL_CLIENT_SECRET') else 'NOT_FOUND'}")

# Test API call with Django settings
if client_id and client_secret:
    try:
        print("\n=== API Test with Django Settings ===")
        resp = requests.post('https://api-m.sandbox.paypal.com/v1/oauth2/token', 
                           auth=(client_id, client_secret), 
                           data={'grant_type': 'client_credentials'})
        print(f"Status Code: {resp.status_code}")
        if resp.status_code == 200:
            print("✅ SUCCESS with Django settings!")
        else:
            print(f"❌ ERROR: {resp.text[:200]}")
    except Exception as e:
        print(f"❌ EXCEPTION: {e}")
else:
    print("❌ Missing credentials in Django settings")
