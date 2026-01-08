#!/usr/bin/env python
"""
SAFE DATABASE RESET - Only clears financial data, preserves user accounts
Use this ONLY for testing purposes
"""
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sharp_student_documents.settings')
django.setup()

from django.db import transaction
from django.core.management import call_command
from documents.models import Order, Document
from payments.models import Payment
from sales.models import Sale, Wallet, Transaction
from withdrawals.models import WithdrawalRequest, WithdrawalMethod, WithdrawalTransaction

def safe_database_reset():
    """
    Reset only financial data while preserving user accounts and documents
    """
    print("⚠️  SAFE DATABASE RESET - FINANCIAL DATA ONLY")
    print("=" * 60)
    print("🔒 WARNING: This will delete ALL financial data!")
    print("   - All orders and payments")
    print("   - All sales and wallet records") 
    print("   - All withdrawal requests")
    print("   - All transactions")
    print("✅ PRESERVED:")
    print("   - User accounts")
    print("   - Documents")
    print("   - Categories")
    print("   - Reviews")
    print("")
    
    confirm = input("Type 'DELETE' to confirm: ")
    if confirm != 'DELETE':
        print("❌ Cancelled - No changes made")
        return False
    
    try:
        with transaction.atomic():
            print("🗑️  Deleting financial data...")
            
            # Delete in correct order to avoid foreign key constraints
            counts = {}
            
            # Withdrawal data
            counts['withdrawal_transactions'] = WithdrawalTransaction.objects.count()
            WithdrawalTransaction.objects.all().delete()
            
            counts['withdrawal_requests'] = WithdrawalRequest.objects.count()
            WithdrawalRequest.objects.all().delete()
            
            counts['withdrawal_methods'] = WithdrawalMethod.objects.count()
            WithdrawalMethod.objects.all().delete()
            
            # Sales data
            counts['transactions'] = Transaction.objects.count()
            Transaction.objects.all().delete()
            
            counts['wallets'] = Wallet.objects.count()
            Wallet.objects.all().delete()
            
            counts['sales'] = Sale.objects.count()
            Sale.objects.all().delete()
            
            # Payment and order data
            counts['payments'] = Payment.objects.count()
            Payment.objects.all().delete()
            
            counts['orders'] = Order.objects.count()
            Order.objects.all().delete()
            
            print("\n📊 DELETED RECORDS:")
            for table, count in counts.items():
                print(f"   {table}: {count:,}")
            
            # Reset auto-increment sequences
            print("\n🔄 Resetting auto-increment sequences...")
            call_command('sqlsequencereset', '--app=documents')
            call_command('sqlsequencereset', '--app=payments') 
            call_command('sqlsequencereset', '--app=sales')
            call_command('sqlsequencereset', '--app=withdrawals')
            
            print("\n✅ SAFE RESET COMPLETED")
            print("   User accounts and documents preserved")
            print("   Financial data cleared - fresh start")
            print("   Ready for testing with clean data")
            
            return True
            
    except Exception as e:
        print(f"\n❌ ERROR during reset: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_test_data():
    """
    Create minimal test data after reset
    """
    print("\n🧪 Creating minimal test data...")
    
    from django.contrib.auth import get_user_model
    from documents.models import Category, Document
    from decimal import Decimal
    
    User = get_user_model()
    
    try:
        # Create test users if they don't exist
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@test.com',
                'is_superuser': True,
                'is_staff': True,
                'is_seller': True
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            print("   ✅ Created admin user")
        
        seller_user, created = User.objects.get_or_create(
            username='testseller',
            defaults={
                'email': 'seller@test.com',
                'is_seller': True
            }
        )
        if created:
            seller_user.set_password('seller123')
            seller_user.save()
            print("   ✅ Created test seller")
        
        buyer_user, created = User.objects.get_or_create(
            username='testbuyer',
            defaults={
                'email': 'buyer@test.com',
                'is_seller': False
            }
        )
        if created:
            buyer_user.set_password('buyer123')
            buyer_user.save()
            print("   ✅ Created test buyer")
        
        # Create test category
        category, created = Category.objects.get_or_create(
            name='Test Documents',
            defaults={
                'slug': 'test-documents',
                'category_type': 'other'
            }
        )
        if created:
            print("   ✅ Created test category")
        
        print("\n🎉 Test data created successfully!")
        print("   Login credentials:")
        print("   Admin: admin / admin123")
        print("   Seller: testseller / seller123") 
        print("   Buyer: testbuyer / buyer123")
        
    except Exception as e:
        print(f"❌ Error creating test data: {e}")

if __name__ == '__main__':
    result = safe_database_reset()
    if result:
        create_test_data()
        print("\n🚀 Your system is now ready for fresh testing!")
    else:
        print("\n💥 Reset cancelled or failed")
