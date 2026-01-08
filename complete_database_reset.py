#!/usr/bin/env python
"""
COMPLETE DATABASE RESET - DESTRUCTIVE
Use ONLY if you want to lose ALL data and start completely fresh
"""
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sharp_student_documents.sharp_student_documents.settings')
django.setup()

from django.core.management import call_command
from django.db import connection

def complete_database_reset():
    """
    Complete database reset - DESTRUCTIVE
    """
    print("🚨 COMPLETE DATABASE RESET - DESTRUCTIVE")
    print("=" * 60)
    print("⚠️  WARNING: This will delete ALL data!")
    print("   - All user accounts")
    print("   - All documents and files") 
    print("   - All financial data")
    print("   - Everything will be GONE")
    print("")
    
    confirm = input("Type 'DELETE_ALL_DATA' to confirm: ")
    if confirm != 'DELETE_ALL_DATA':
        print("❌ Cancelled - No changes made")
        return False
    
    try:
        print("🗑️  Deleting all data...")
        
        # Get all table names
        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]
        
        # Disable foreign key checks
        with connection.cursor() as cursor:
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            
            # Truncate each table
            for table in tables:
                if table != 'django_migrations':  # Preserve migration history
                    cursor.execute(f"TRUNCATE TABLE {table}")
                    print(f"   ✅ Cleared {table}")
            
            # Re-enable foreign key checks
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
        
        # Run migrations to recreate structure
        print("\n🔄 Running migrations...")
        call_command('migrate', '--fake')
        call_command('migrate')
        
        print("\n✅ COMPLETE RESET FINISHED")
        print("   All data has been deleted")
        print("   Database is completely fresh")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR during reset: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_fresh_test_data():
    """
    Create fresh test data after complete reset
    """
    print("\n🧪 Creating fresh test data...")
    
    from django.contrib.auth import get_user_model
    from documents.models import Category, Document
    from decimal import Decimal
    
    User = get_user_model()
    
    try:
        # Create admin user
        admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@test.com',
            password='admin123',
            is_seller=True
        )
        print("   ✅ Created admin user")
        
        # Create test category
        category = Category.objects.create(
            name='Test Documents',
            slug='test-documents',
            category_type='other'
        )
        print("   ✅ Created test category")
        
        print("\n🎉 Fresh system ready!")
        print("   Admin login: admin / admin123")
        
    except Exception as e:
        print(f"❌ Error creating test data: {e}")

if __name__ == '__main__':
    result = complete_database_reset()
    if result:
        create_fresh_test_data()
        print("\n🚀 Your system is completely fresh and ready!")
