#!/usr/bin/env python
import os
import sys
import django

# Setup Django
sys.path.append(r'c:\Users\hp\Desktop\sharp_student_documents\sharp_student_documents')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sharp_student_documents.settings')
django.setup()

# Test if the seller_documents view can be imported
try:
    from documents.views import seller_documents
    print('SUCCESS: seller_documents view imported successfully')
    print(f'View function: {seller_documents}')
    print('The view should now be accessible at: /documents/seller-documents/')
except ImportError as e:
    print(f'IMPORT ERROR: {e}')
except Exception as e:
    print(f'ERROR: {e}')

# Test URL resolution
try:
    from django.urls import reverse
    url = reverse('documents:seller_documents')
    print(f'SUCCESS: URL resolved: {url}')
except Exception as e:
    print(f'URL resolution error: {e}')
