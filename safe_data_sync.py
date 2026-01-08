#!/usr/bin/env python
"""
Safe data synchronization script to fix financial inconsistencies
WITHOUT clearing the entire database
"""
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sharp_student_documents.sharp_student_documents.settings')
django.setup()

from django.db import transaction
from decimal import Decimal
from documents.models import Order
from payments.models import Payment
from sales.models import Sale, Wallet
from withdrawals.models import WithdrawalRequest

def safe_data_synchronization():
    """
    Safely synchronize financial data without data loss
    """
    print("🔒 SAFE DATA SYNCHRONIZATION")
    print("=" * 50)
    
    try:
        with transaction.atomic():
            print("📊 Analyzing current data...")
            
            # Get current data counts
            total_orders = Order.objects.count()
            paid_orders = Order.objects.filter(status='paid').count()
            total_payments = Payment.objects.count()
            successful_payments = Payment.objects.filter(status='success').count()
            total_sales = Sale.objects.count()
            
            print(f"   Orders: {total_orders} total, {paid_orders} paid")
            print(f"   Payments: {total_payments} total, {successful_payments} successful")
            print(f"   Sales: {total_sales} total")
            
            # Step 1: Fix missing Sale records for successful payments
            print("\n🔧 Step 1: Creating missing Sale records...")
            fixed_sales = 0
            successful_payments_without_sales = Payment.objects.filter(
                status='success'
            ).select_related('order').prefetch_related('order__sale')
            
            for payment in successful_payments_without_sales:
                if not hasattr(payment.order, 'sale'):
                    Sale.objects.create(
                        order=payment.order,
                        seller=payment.order.document.seller,
                        buyer=payment.order.buyer,
                        document=payment.order.document,
                        gross_amount=payment.amount,
                        commission_rate=Decimal('0.0700'),
                    )
                    fixed_sales += 1
                    print(f"   ✅ Created Sale for Order {payment.order.id}")
            
            print(f"   Created {fixed_sales} missing Sale records")
            
            # Step 2: Fix inconsistent Sale amounts
            print("\n🔧 Step 2: Fixing inconsistent Sale amounts...")
            fixed_amounts = 0
            sales_to_fix = Sale.objects.select_related('order').all()
            
            for sale in sales_to_fix:
                if sale.order.status == 'paid':
                    expected_gross = sale.order.amount_paid
                    expected_commission = expected_gross * Decimal('0.07')
                    expected_net = expected_gross - expected_commission
                    
                    # Check if amounts are significantly different
                    if (abs(sale.gross_amount - expected_gross) > Decimal('0.01') or
                        abs(sale.commission_amount - expected_commission) > Decimal('0.01') or
                        abs(sale.net_amount - expected_net) > Decimal('0.01')):
                        
                        sale.gross_amount = expected_gross
                        sale.commission_amount = expected_commission
                        sale.net_amount = expected_net
                        sale.save()
                        fixed_amounts += 1
                        print(f"   ✅ Fixed Sale {sale.id} amounts: ${expected_gross} gross, ${expected_commission} commission, ${expected_net} net")
            
            print(f"   Fixed {fixed_amounts} inconsistent Sale records")
            
            # Step 3: Update wallet balances to match actual sales
            print("\n🔧 Step 3: Synchronizing wallet balances...")
            fixed_wallets = 0
            wallets = Wallet.objects.all()
            
            for wallet in wallets:
                # Calculate actual earnings from sales
                actual_earnings = Sale.objects.filter(
                    seller=wallet.user
                ).aggregate(
                    total=Sale.objects.filter(
                        seller=wallet.user
                    ).aggregate(total=Sum('net_amount'))['total'] or Decimal('0.00')
                )
                
                if isinstance(actual_earnings, dict):
                    actual_earnings = actual_earnings.get('total', Decimal('0.00'))
                else:
                    actual_earnings = actual_earnings or Decimal('0.00')
                
                # Calculate actual commission
                actual_commission = Sale.objects.filter(
                    seller=wallet.user
                ).aggregate(
                    total=Sale.objects.filter(
                        seller=wallet.user
                    ).aggregate(total=Sum('commission_amount'))['total'] or Decimal('0.00')
                )
                
                if isinstance(actual_commission, dict):
                    actual_commission = actual_commission.get('total', Decimal('0.00'))
                else:
                    actual_commission = actual_commission or Decimal('0.00')
                
                # Update wallet if significantly different
                if (abs(wallet.total_earned - actual_earnings) > Decimal('1.00') or
                    abs(wallet.total_commission_paid - actual_commission) > Decimal('1.00')):
                    
                    wallet.total_earned = actual_earnings
                    wallet.total_commission_paid = actual_commission
                    # Recalculate balance
                    wallet.balance = actual_earnings - wallet.total_withdrawn
                    wallet.save()
                    fixed_wallets += 1
                    print(f"   ✅ Updated wallet for {wallet.user.username}: earned=${actual_earnings}, commission=${actual_commission}")
            
            print(f"   Fixed {fixed_wallets} wallet balances")
            
            # Step 4: Summary
            print("\n📈 SYNCHRONIZATION SUMMARY")
            print("=" * 30)
            print(f"   Missing Sales created: {fixed_sales}")
            print(f"   Sale amounts fixed: {fixed_amounts}")
            print(f"   Wallet balances updated: {fixed_wallets}")
            
            # Verify results
            print("\n🔍 VERIFICATION")
            updated_paid_orders = Order.objects.filter(status='paid').count()
            updated_sales = Sale.objects.count()
            total_revenue = Order.objects.filter(status='paid').aggregate(
                total=Sum('amount_paid')
            )['total'] or 0
            total_commission = Sale.objects.aggregate(
                total=Sum('commission_amount')
            )['total'] or 0
            
            print(f"   Orders (paid): {updated_paid_orders}")
            print(f"   Sales records: {updated_sales}")
            print(f"   Total Revenue: ${total_revenue:,.2f}")
            print(f"   Total Commission: ${total_commission:,.2f}")
            
            if total_commission <= total_revenue:
                print("   ✅ Commission is now consistent with revenue!")
            else:
                print("   ⚠️  Commission still exceeds revenue - manual review needed")
            
            print("\n✅ SAFE SYNCHRONIZATION COMPLETED")
            print("   No data was lost - only inconsistencies were fixed")
            
            return True
            
    except Exception as e:
        print(f"\n❌ ERROR during synchronization: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    result = safe_data_synchronization()
    if result:
        print("\n🎉 Success! Your financial data is now consistent.")
    else:
        print("\n💥 Failed! Please check the error messages above.")
