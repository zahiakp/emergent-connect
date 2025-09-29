#!/usr/bin/env python3
"""
Test payment system with OVERDUE invoice
"""

import requests
import json
import uuid

BASE_URL = "https://clientsync-1.preview.emergentagent.com/api"
TEST_USER_EMAIL = "overdueuser@example.com"
TEST_USER_PASSWORD = "overduepass123"

def test_overdue_payment():
    session = requests.Session()
    
    # Register and login
    register_data = {
        "name": "Overdue User",
        "email": TEST_USER_EMAIL,
        "password": TEST_USER_PASSWORD,
        "role": "ADMIN"
    }
    
    response = session.post(f"{BASE_URL}/auth/register", json=register_data)
    print(f"Register: {response.status_code}")
    
    login_data = {
        "email": TEST_USER_EMAIL,
        "password": TEST_USER_PASSWORD
    }
    
    response = session.post(f"{BASE_URL}/auth/login", json=login_data)
    print(f"Login: {response.status_code}")
    
    # Create customer
    customer_data = {
        "name": "Overdue Customer",
        "email": "overdue.customer@example.com",
        "phone": "+1234567890"
    }
    
    response = session.post(f"{BASE_URL}/customers", json=customer_data)
    customer_id = response.json()["customer"]["id"]
    print(f"Created customer: {customer_id}")
    
    # Create product
    product_data = {
        "name": "Overdue Product",
        "sku": f"OVERDUE-{uuid.uuid4().hex[:8].upper()}",
        "price": 200.00,
        "stock": 10
    }
    
    response = session.post(f"{BASE_URL}/products", json=product_data)
    product_id = response.json()["product"]["id"]
    print(f"Created product: {product_id}")
    
    # Create invoice
    invoice_data = {
        "customerId": customer_id,
        "items": [
            {
                "productId": product_id,
                "quantity": 1,
                "price": 200.00
            }
        ],
        "notes": "Overdue test invoice"
    }
    
    response = session.post(f"{BASE_URL}/invoices", json=invoice_data)
    invoice_response = response.json()
    invoice_id = invoice_response["invoice"]["id"]
    invoice_total = invoice_response["invoice"]["total"]
    print(f"Created invoice: {invoice_id}, Total: ${invoice_total}")
    
    # Manually set invoice to OVERDUE
    status_data = {"status": "OVERDUE"}
    response = session.put(f"{BASE_URL}/invoices/{invoice_id}/status", json=status_data)
    print(f"Set status to OVERDUE: {response.status_code}")
    
    # Verify status is OVERDUE
    response = session.get(f"{BASE_URL}/invoices")
    invoices = response.json()["invoices"]
    for inv in invoices:
        if inv["id"] == invoice_id:
            print(f"Status after manual update: {inv['status']}")
            break
    
    # Make full payment
    payment_data = {
        "invoiceId": invoice_id,
        "amount": invoice_total,
        "method": "BANK_TRANSFER",
        "notes": "Full payment for overdue invoice"
    }
    
    response = session.post(f"{BASE_URL}/payments", json=payment_data)
    print(f"Payment response: {response.status_code}")
    if response.status_code == 200:
        print(f"Payment recorded successfully")
    
    # Check final status
    response = session.get(f"{BASE_URL}/invoices")
    invoices = response.json()["invoices"]
    for inv in invoices:
        if inv["id"] == invoice_id:
            print(f"Final status after payment: {inv['status']}")
            if inv['status'] == 'PAID':
                print("✅ OVERDUE invoice correctly updated to PAID after full payment")
            else:
                print("❌ OVERDUE invoice NOT updated to PAID after full payment")
            break
    
    # Cleanup
    session.delete(f"{BASE_URL}/customers/{customer_id}")
    session.delete(f"{BASE_URL}/products/{product_id}")

if __name__ == "__main__":
    test_overdue_payment()