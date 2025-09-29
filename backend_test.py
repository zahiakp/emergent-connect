#!/usr/bin/env python3
"""
Comprehensive Backend API Test Suite for CRM System
Tests all authentication, CRUD operations, and business logic
"""

import requests
import json
import uuid
import time
from datetime import datetime

# Configuration
BASE_URL = "https://clientsync-1.preview.emergentagent.com/api"
TEST_USER_EMAIL = "testuser@example.com"
TEST_USER_PASSWORD = "testpassword123"
TEST_USER_NAME = "Test User"

class CRMBackendTester:
    def __init__(self):
        self.session = requests.Session()
        self.auth_token = None
        self.test_customer_id = None
        self.test_product_id = None
        self.test_invoice_id = None
        self.test_results = {
            "auth": {"passed": 0, "failed": 0, "errors": []},
            "customers": {"passed": 0, "failed": 0, "errors": []},
            "products": {"passed": 0, "failed": 0, "errors": []},
            "invoices": {"passed": 0, "failed": 0, "errors": []},
            "payments": {"passed": 0, "failed": 0, "errors": []},
            "dashboard": {"passed": 0, "failed": 0, "errors": []}
        }
    
    def log_result(self, category, test_name, success, error_msg=None):
        """Log test result"""
        if success:
            self.test_results[category]["passed"] += 1
            print(f"✅ {test_name}")
        else:
            self.test_results[category]["failed"] += 1
            self.test_results[category]["errors"].append(f"{test_name}: {error_msg}")
            print(f"❌ {test_name}: {error_msg}")
    
    def make_request(self, method, endpoint, data=None, expect_status=200):
        """Make HTTP request with error handling"""
        try:
            url = f"{BASE_URL}/{endpoint}"
            headers = {"Content-Type": "application/json"}
            
            if method.upper() == "GET":
                response = self.session.get(url, headers=headers)
            elif method.upper() == "POST":
                response = self.session.post(url, json=data, headers=headers)
            elif method.upper() == "PUT":
                response = self.session.put(url, json=data, headers=headers)
            elif method.upper() == "DELETE":
                response = self.session.delete(url, headers=headers)
            
            if response.status_code != expect_status:
                return False, f"Expected status {expect_status}, got {response.status_code}. Response: {response.text}"
            
            return True, response.json() if response.content else {}
            
        except Exception as e:
            return False, f"Request failed: {str(e)}"
    
    def test_authentication(self):
        """Test authentication system"""
        print("\n🔐 Testing Authentication System...")
        
        # Test user registration
        register_data = {
            "name": TEST_USER_NAME,
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD,
            "role": "ADMIN"
        }
        
        success, response = self.make_request("POST", "auth/register", register_data, 200)
        self.log_result("auth", "User Registration", success, response if not success else None)
        
        # Test user login
        login_data = {
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        }
        
        success, response = self.make_request("POST", "auth/login", login_data, 200)
        self.log_result("auth", "User Login", success, response if not success else None)
        
        if success:
            # Extract auth token from cookies (session should handle this automatically)
            print("✅ Login successful, session authenticated")
        
        # Test protected route access
        success, response = self.make_request("GET", "auth/me", None, 200)
        self.log_result("auth", "Protected Route Access", success, response if not success else None)
        
        # Test invalid login
        invalid_login = {
            "email": TEST_USER_EMAIL,
            "password": "wrongpassword"
        }
        success, response = self.make_request("POST", "auth/login", invalid_login, 401)
        self.log_result("auth", "Invalid Login Rejection", success, response if not success else None)
    
    def test_customer_management(self):
        """Test customer CRUD operations"""
        print("\n👥 Testing Customer Management...")
        
        # Test create customer
        customer_data = {
            "name": "John Doe",
            "email": "john.doe@example.com",
            "phone": "+1234567890",
            "address": "123 Main St, City, State",
            "taxNo": "TAX123456"
        }
        
        success, response = self.make_request("POST", "customers", customer_data, 200)
        self.log_result("customers", "Create Customer", success, response if not success else None)
        
        if success and "customer" in response:
            self.test_customer_id = response["customer"]["id"]
            print(f"✅ Created customer with ID: {self.test_customer_id}")
        
        # Test get customers list
        success, response = self.make_request("GET", "customers", None, 200)
        self.log_result("customers", "Get Customers List", success, response if not success else None)
        
        if success:
            customers_found = len(response.get("customers", []))
            print(f"✅ Found {customers_found} customers")
        
        # Test customer search
        success, response = self.make_request("GET", "customers?search=John", None, 200)
        self.log_result("customers", "Customer Search", success, response if not success else None)
        
        # Test update customer
        if self.test_customer_id:
            update_data = {
                "name": "John Doe Updated",
                "email": "john.doe.updated@example.com",
                "phone": "+1234567891",
                "address": "456 Updated St, City, State",
                "taxNo": "TAX123457"
            }
            
            success, response = self.make_request("PUT", f"customers/{self.test_customer_id}", update_data, 200)
            self.log_result("customers", "Update Customer", success, response if not success else None)
        
        # Test create customer with missing data
        invalid_customer = {"name": "Test"}  # Missing email
        success, response = self.make_request("POST", "customers", invalid_customer, 400)
        self.log_result("customers", "Invalid Customer Rejection", success, response if not success else None)
    
    def test_product_management(self):
        """Test product CRUD operations"""
        print("\n📦 Testing Product Management...")
        
        # Test create product
        product_data = {
            "name": "Test Product",
            "sku": f"SKU-{uuid.uuid4().hex[:8].upper()}",
            "price": 99.99,
            "stock": 100,
            "taxRate": 0.1,
            "description": "A test product for API testing"
        }
        
        success, response = self.make_request("POST", "products", product_data, 200)
        self.log_result("products", "Create Product", success, response if not success else None)
        
        if success and "product" in response:
            self.test_product_id = response["product"]["id"]
            print(f"✅ Created product with ID: {self.test_product_id}")
        
        # Test get products list
        success, response = self.make_request("GET", "products", None, 200)
        self.log_result("products", "Get Products List", success, response if not success else None)
        
        if success:
            products_found = len(response.get("products", []))
            print(f"✅ Found {products_found} products")
        
        # Test product search
        success, response = self.make_request("GET", "products?search=Test", None, 200)
        self.log_result("products", "Product Search", success, response if not success else None)
        
        # Test update product
        if self.test_product_id:
            update_data = {
                "name": "Updated Test Product",
                "sku": product_data["sku"],  # Keep same SKU
                "price": 149.99,
                "stock": 150,
                "taxRate": 0.15,
                "description": "Updated test product description"
            }
            
            success, response = self.make_request("PUT", f"products/{self.test_product_id}", update_data, 200)
            self.log_result("products", "Update Product", success, response if not success else None)
        
        # Test SKU uniqueness
        duplicate_sku_product = {
            "name": "Duplicate SKU Product",
            "sku": product_data["sku"],  # Same SKU
            "price": 50.00
        }
        success, response = self.make_request("POST", "products", duplicate_sku_product, 400)
        self.log_result("products", "SKU Uniqueness Validation", success, response if not success else None)
        
        # Test create product with missing data
        invalid_product = {"name": "Test"}  # Missing SKU and price
        success, response = self.make_request("POST", "products", invalid_product, 400)
        self.log_result("products", "Invalid Product Rejection", success, response if not success else None)
    
    def test_invoice_system(self):
        """Test invoice creation and management"""
        print("\n🧾 Testing Invoice System...")
        
        if not self.test_customer_id or not self.test_product_id:
            print("❌ Cannot test invoices without customer and product")
            return
        
        # Test create invoice
        invoice_data = {
            "customerId": self.test_customer_id,
            "items": [
                {
                    "productId": self.test_product_id,
                    "quantity": 2,
                    "price": 149.99
                }
            ],
            "notes": "Test invoice for API testing"
        }
        
        success, response = self.make_request("POST", "invoices", invoice_data, 200)
        self.log_result("invoices", "Create Invoice", success, response if not success else None)
        
        if success and "invoice" in response:
            self.test_invoice_id = response["invoice"]["id"]
            invoice_number = response["invoice"]["invoiceNumber"]
            total = response["invoice"]["total"]
            print(f"✅ Created invoice #{invoice_number} with ID: {self.test_invoice_id}, Total: ${total}")
        
        # Test get invoices list
        success, response = self.make_request("GET", "invoices", None, 200)
        self.log_result("invoices", "Get Invoices List", success, response if not success else None)
        
        if success:
            invoices_found = len(response.get("invoices", []))
            print(f"✅ Found {invoices_found} invoices")
        
        # Test invoice status filter
        success, response = self.make_request("GET", "invoices?status=PENDING", None, 200)
        self.log_result("invoices", "Invoice Status Filter", success, response if not success else None)
        
        # Test update invoice status
        if self.test_invoice_id:
            status_data = {"status": "OVERDUE"}
            success, response = self.make_request("PUT", f"invoices/{self.test_invoice_id}/status", status_data, 200)
            self.log_result("invoices", "Update Invoice Status", success, response if not success else None)
        
        # Test invoice PDF endpoint
        if self.test_invoice_id:
            success, response = self.make_request("GET", f"invoices/{self.test_invoice_id}/pdf", None, 200)
            self.log_result("invoices", "Invoice PDF Generation", success, response if not success else None)
        
        # Test create invoice with invalid data
        invalid_invoice = {"customerId": self.test_customer_id}  # Missing items
        success, response = self.make_request("POST", "invoices", invalid_invoice, 400)
        self.log_result("invoices", "Invalid Invoice Rejection", success, response if not success else None)
    
    def test_payment_system(self):
        """Test payment recording system"""
        print("\n💳 Testing Payment System...")
        
        if not self.test_invoice_id:
            print("❌ Cannot test payments without invoice")
            return
        
        # Test record payment
        payment_data = {
            "invoiceId": self.test_invoice_id,
            "amount": 150.00,
            "method": "CREDIT_CARD",
            "notes": "Test payment via API"
        }
        
        success, response = self.make_request("POST", "payments", payment_data, 200)
        self.log_result("payments", "Record Payment", success, response if not success else None)
        
        if success and "payment" in response:
            payment_id = response["payment"]["id"]
            print(f"✅ Recorded payment with ID: {payment_id}")
        
        # Test partial payment
        partial_payment = {
            "invoiceId": self.test_invoice_id,
            "amount": 149.98,  # Remaining amount to fully pay
            "method": "BANK_TRANSFER",
            "notes": "Final payment to complete invoice"
        }
        
        success, response = self.make_request("POST", "payments", partial_payment, 200)
        self.log_result("payments", "Partial Payment", success, response if not success else None)
        
        # Verify invoice status updated to PAID
        success, response = self.make_request("GET", "invoices", None, 200)
        if success:
            for invoice in response.get("invoices", []):
                if invoice["id"] == self.test_invoice_id:
                    if invoice["status"] == "PAID":
                        self.log_result("payments", "Invoice Status Auto-Update", True)
                        print("✅ Invoice status automatically updated to PAID")
                    else:
                        self.log_result("payments", "Invoice Status Auto-Update", False, f"Expected PAID, got {invoice['status']}")
                    break
        
        # Test payment with invalid data
        invalid_payment = {"invoiceId": self.test_invoice_id}  # Missing amount and method
        success, response = self.make_request("POST", "payments", invalid_payment, 400)
        self.log_result("payments", "Invalid Payment Rejection", success, response if not success else None)
    
    def test_dashboard_stats(self):
        """Test dashboard statistics API"""
        print("\n📊 Testing Dashboard Statistics...")
        
        # Test dashboard stats
        success, response = self.make_request("GET", "dashboard/stats", None, 200)
        self.log_result("dashboard", "Dashboard Stats API", success, response if not success else None)
        
        if success:
            required_fields = ["customerCount", "productCount", "totalInvoices", "totalRevenue", "pendingRevenue", "recentInvoices"]
            missing_fields = []
            
            for field in required_fields:
                if field not in response:
                    missing_fields.append(field)
            
            if missing_fields:
                self.log_result("dashboard", "Dashboard Stats Fields", False, f"Missing fields: {missing_fields}")
            else:
                self.log_result("dashboard", "Dashboard Stats Fields", True)
                print(f"✅ Customer Count: {response['customerCount']}")
                print(f"✅ Product Count: {response['productCount']}")
                print(f"✅ Total Invoices: {response['totalInvoices']}")
                print(f"✅ Total Revenue: ${response['totalRevenue']}")
                print(f"✅ Pending Revenue: ${response['pendingRevenue']}")
                print(f"✅ Recent Invoices: {len(response['recentInvoices'])}")
    
    def cleanup_test_data(self):
        """Clean up test data"""
        print("\n🧹 Cleaning up test data...")
        
        # Delete test customer (this should also clean up related data)
        if self.test_customer_id:
            success, response = self.make_request("DELETE", f"customers/{self.test_customer_id}", None, 200)
            if success:
                print("✅ Deleted test customer")
            else:
                print(f"❌ Failed to delete test customer: {response}")
        
        # Delete test product
        if self.test_product_id:
            success, response = self.make_request("DELETE", f"products/{self.test_product_id}", None, 200)
            if success:
                print("✅ Deleted test product")
            else:
                print(f"❌ Failed to delete test product: {response}")
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "="*60)
        print("🧪 BACKEND API TEST SUMMARY")
        print("="*60)
        
        total_passed = 0
        total_failed = 0
        
        for category, results in self.test_results.items():
            passed = results["passed"]
            failed = results["failed"]
            total_passed += passed
            total_failed += failed
            
            status = "✅" if failed == 0 else "❌"
            print(f"{status} {category.upper()}: {passed} passed, {failed} failed")
            
            if results["errors"]:
                for error in results["errors"]:
                    print(f"   ❌ {error}")
        
        print("-" * 60)
        print(f"TOTAL: {total_passed} passed, {total_failed} failed")
        
        if total_failed == 0:
            print("🎉 ALL TESTS PASSED!")
        else:
            print(f"⚠️  {total_failed} TESTS FAILED")
        
        return total_failed == 0
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting CRM Backend API Tests...")
        print(f"Base URL: {BASE_URL}")
        
        try:
            self.test_authentication()
            self.test_customer_management()
            self.test_product_management()
            self.test_invoice_system()
            self.test_payment_system()
            self.test_dashboard_stats()
            
        except Exception as e:
            print(f"❌ Test execution failed: {str(e)}")
        
        finally:
            self.cleanup_test_data()
            return self.print_summary()

if __name__ == "__main__":
    tester = CRMBackendTester()
    success = tester.run_all_tests()
    exit(0 if success else 1)