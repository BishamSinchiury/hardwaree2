from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from inventory.models import Product, Category, Brand
from sales.models import Customer, Invoice
from accounts.models import User
from accounting.models import ChartOfAccount
from decimal import Decimal

class HardwareStoreTests(TestCase):
    def setUp(self):
        # 1. Setup Master Data
        self.category = Category.objects.create(name="Tools", slug="tools")
        self.brand = Brand.objects.create(name="Makita")
        self.product = Product.objects.create(
            name="Drill Machine",
            sku="DRILL-001",
            category=self.category,
            brand=self.brand,
            item_type="O",
            unit="pcs",
            selling_price=5000,
            cost_price=4000,
            current_stock=10,
            tax_rate=13
        )
        
        self.customer = Customer.objects.create(name="Ram Bahadur", phone="9800000000")
        
        # 2. Setup Accounts for Accounting
        ChartOfAccount.objects.create(code='1001', name='Cash', type='ASSET')
        ChartOfAccount.objects.create(code='4000', name='Sales', type='INCOME')
        ChartOfAccount.objects.create(code='2002', name='VAT Output', type='LIABILITY')

        self.client = APIClient()
        self.user = User.objects.create_superuser(username='admin', password='password', full_name="Admin")
        self.client.force_authenticate(user=self.user)

    def test_billing_inventory_deduction(self):
        """
        Test that selling an item reduces stock
        """
        initial_stock = self.product.current_stock
        qty_to_sell = 2
        
        payload = {
            "customer_id": self.customer.id,
            "items": [
                {"product_id": self.product.id, "quantity": qty_to_sell}
            ],
            "payment_method": "CASH"
        }
        
        response = self.client.post('/api/sales/invoice/create/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        # Verify Inventory
        self.product.refresh_from_db()
        self.assertEqual(self.product.current_stock, initial_stock - qty_to_sell)
        
    def test_billing_tax_calculation(self):
        """
        Verify VAT Calculation
        """
        qty = 1
        price = 5000
        tax_rate = 13
        expected_tax = (price * qty * tax_rate) / 100
        
        payload = {
            "customer_id": self.customer.id,
            "items": [
                {"product_id": self.product.id, "quantity": qty}
            ]
        }
        
        response = self.client.post('/api/sales/invoice/create/', payload, format='json')
        data = response.data
        
        self.assertEqual(float(data['tax_amount']), expected_tax)
        self.assertEqual(float(data['grand_total']), (price*qty) + expected_tax)

    def test_start_to_finish_sale(self):
        # Todo: Verify Accounting entries were made (once hooked up in sales/views.py)
        pass
