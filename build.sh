#!/usr/bin/env bash
# Exit on error
set -o errexit  

# Install dependencies
pip install -r requirements.txt

# Run database migrations
python manage.py migrate

# Create superuser automatically
python create_superuser.py

# Collect static files (important for Django)
python manage.py collectstatic --noinput
