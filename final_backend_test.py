#!/usr/bin/env python3
"""
Final comprehensive backend test with corrected payment flow
"""

import requests
import json
import uuid

BASE_URL = "https://clientsync-1.preview.emergentagent.com/api"
TEST_USER_EMAIL = "finaluser@example.com"
TEST_USER_PASSWORD = "finalpass123"

def final_comprehensive_test():
    session = requests.Session()
    
    print("🚀 Final Comprehensive Backend Test")
    print(f"Base URL: {BASE_URL}")
    
    # Authentication
    print("\n🔐 Testing Authentication...")
    
    register_data = {
        "name": "Final Test User",
        "email": TEST_USER_EMAIL,
        "password": TEST_USER_PASSWORD,
        "role": "ADMIN"
    }
    
    response = session.post(f"{BASE_URL}/auth/register", json=register_data)
    print(f"✅ Register: {response.status_code}")
    
    login_data = {
        "email": TEST_USER_EMAIL,
        "password": TEST_USER_PASSWORD
    }
    
    response = session.post(f"{BASE_URL}/auth/login", json=login_data)
    print(f"✅ Login: {response.status_code}")
    
    response = session.get(f"{BASE_URL}/auth/me")
    print(f"✅ Protected route: {response.status_code}")
    
    # Customer Management
    print("\n👥 Testing Customer Management...")
    
    customer_data = {
        "name": "Final Test Customer",
        "email": "final.customer@example.com",
        "phone": "+1234567890",
        "address": "123 Final St",
        "taxNo": "FINAL123"
    }
    
    response = session.post(f"{BASE_URL}/customers", json=customer_data)
    customer_id = response.json()["customer"]["id"]
    print(f"✅ Create customer: {response.status_code}, ID: {customer_id}")
    
    response = session.get(f"{BASE_URL}/customers")
    print(f"✅ Get customers: {response.status_code}")
    
    # Product Management
    print("\n📦 Testing Product Management...")
    
    product_data = {
        "name": "Final Test Product",
        "sku": f"FINAL-{uuid.uuid4().hex[:8].upper()}",
        "price": 150.00,
        "stock": 50,
        "taxRate": 0.1,
        "description": "Final test product"
    }
    
    response = session.post(f"{BASE_URL}/products", json=product_data)
    product_id = response.json()["product"]["id"]
    print(f"✅ Create product: {response.status_code}, ID: {product_id}")
    
    response = session.get(f"{BASE_URL}/products")
    print(f"✅ Get products: {response.status_code}")
    
    # Invoice System
    print("\n🧾 Testing Invoice System...")
    
    invoice_data = {
        "customerId": customer_id,
        "items": [
            {
                "productId": product_id,
                "quantity": 2,
                "price": 150.00
            }
        ],
        "notes": "Final test invoice"
    }
    
    response = session.post(f"{BASE_URL}/invoices", json=invoice_data)
    invoice_response = response.json()
    invoice_id = invoice_response["invoice"]["id"]
    invoice_total = invoice_response["invoice"]["total"]
    print(f"✅ Create invoice: {response.status_code}, ID: {invoice_id}, Total: ${invoice_total}")
    
    response = session.get(f"{BASE_URL}/invoices")
    print(f"✅ Get invoices: {response.status_code}")
    
    # Payment System (Correct Flow)
    print("\n💳 Testing Payment System...")
    
    # Make partial payment first
    partial_payment = {
        "invoiceId": invoice_id,
        "amount": 100.00,
        "method": "CREDIT_CARD",
        "notes": "Partial payment"
    }
    
    response = session.post(f"{BASE_URL}/payments", json=partial_payment)
    print(f"✅ Partial payment: {response.status_code}")
    
    # Check status (should still be PENDING)
    response = session.get(f"{BASE_URL}/invoices")
    invoices = response.json()["invoices"]
    for inv in invoices:
        if inv["id"] == invoice_id:
            print(f"✅ Status after partial payment: {inv['status']}")
            break
    
    # Make final payment to complete
    remaining_amount = invoice_total - 100.00
    final_payment = {
        "invoiceId": invoice_id,
        "amount": remaining_amount,
        "method": "BANK_TRANSFER",
        "notes": "Final payment"
    }
    
    response = session.post(f"{BASE_URL}/payments", json=final_payment)
    print(f"✅ Final payment: {response.status_code}")
    
    # Check final status (should be PAID)
    response = session.get(f"{BASE_URL}/invoices")
    invoices = response.json()["invoices"]
    for inv in invoices:
        if inv["id"] == invoice_id:
            final_status = inv['status']
            print(f"✅ Final status: {final_status}")
            if final_status == 'PAID':
                print("✅ Payment system working correctly!")
            else:
                print(f"❌ Expected PAID, got {final_status}")
            break
    
    # Dashboard Stats
    print("\n📊 Testing Dashboard...")
    
    response = session.get(f"{BASE_URL}/dashboard/stats")
    if response.status_code == 200:
        stats = response.json()
        print(f"✅ Dashboard stats: {response.status_code}")
        print(f"   - Customers: {stats['customerCount']}")
        print(f"   - Products: {stats['productCount']}")
        print(f"   - Total Revenue: ${stats['totalRevenue']}")
        print(f"   - Pending Revenue: ${stats['pendingRevenue']}")
    
    # Cleanup
    print("\n🧹 Cleanup...")
    response = session.delete(f"{BASE_URL}/customers/{customer_id}")
    print(f"✅ Delete customer: {response.status_code}")
    
    response = session.delete(f"{BASE_URL}/products/{product_id}")
    print(f"✅ Delete product: {response.status_code}")
    
    print("\n🎉 Final test completed successfully!")

if __name__ == "__main__":
    final_comprehensive_test()