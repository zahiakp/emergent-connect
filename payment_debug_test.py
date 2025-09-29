#!/usr/bin/env python3
"""
Debug test for payment system issue
"""

import requests
import json
import uuid

BASE_URL = "https://clientsync-1.preview.emergentagent.com/api"
TEST_USER_EMAIL = "debuguser@example.com"
TEST_USER_PASSWORD = "debugpass123"

def debug_payment_system():
    session = requests.Session()
    
    # Register and login
    register_data = {
        "name": "Debug User",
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
        "name": "Debug Customer",
        "email": "debug.customer@example.com",
        "phone": "+1234567890"
    }
    
    response = session.post(f"{BASE_URL}/customers", json=customer_data)
    customer_id = response.json()["customer"]["id"]
    print(f"Created customer: {customer_id}")
    
    # Create product
    product_data = {
        "name": "Debug Product",
        "sku": f"DEBUG-{uuid.uuid4().hex[:8].upper()}",
        "price": 100.00,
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
                "price": 100.00
            }
        ],
        "notes": "Debug invoice"
    }
    
    response = session.post(f"{BASE_URL}/invoices", json=invoice_data)
    invoice_response = response.json()
    invoice_id = invoice_response["invoice"]["id"]
    invoice_total = invoice_response["invoice"]["total"]
    print(f"Created invoice: {invoice_id}, Total: ${invoice_total}")
    
    # Check initial invoice status
    response = session.get(f"{BASE_URL}/invoices")
    invoices = response.json()["invoices"]
    for inv in invoices:
        if inv["id"] == invoice_id:
            print(f"Initial invoice status: {inv['status']}")
            break
    
    # Make payment equal to total
    payment_data = {
        "invoiceId": invoice_id,
        "amount": invoice_total,
        "method": "CREDIT_CARD",
        "notes": "Full payment"
    }
    
    response = session.post(f"{BASE_URL}/payments", json=payment_data)
    print(f"Payment response: {response.status_code}")
    if response.status_code == 200:
        print(f"Payment recorded: {response.json()}")
    
    # Check invoice status after payment
    response = session.get(f"{BASE_URL}/invoices")
    invoices = response.json()["invoices"]
    for inv in invoices:
        if inv["id"] == invoice_id:
            print(f"Invoice status after payment: {inv['status']}")
            break
    
    # Cleanup
    session.delete(f"{BASE_URL}/customers/{customer_id}")
    session.delete(f"{BASE_URL}/products/{product_id}")

if __name__ == "__main__":
    debug_payment_system()