import os
from dotenv import load_dotenv
load_dotenv()
import django
django.setup()
from django.conf import settings
import requests

client_id = getattr(settings, 'PAYPAL_CLIENT_ID', None)
client_secret = getattr(settings, 'PAYPAL_CLIENT_SECRET', None)

print(f'Client ID: {client_id[:20] if client_id else None}...')
print(f'Client Secret: {"SET" if client_secret else None}')

if client_id and client_secret:
    try:
        resp = requests.post('https://api-m.sandbox.paypal.com/v1/oauth2/token', 
                           auth=(client_id, client_secret), 
                           data={'grant_type': 'client_credentials'})
        print(f'Status: {resp.status_code}')
        if resp.status_code == 200:
            print('SUCCESS: PayPal API working!')
        else:
            print(f'ERROR: {resp.text}')
    except Exception as e:
        print(f'EXCEPTION: {e}')
else:
    print('ERROR: Missing credentials')
