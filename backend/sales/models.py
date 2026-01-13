from django.db import models
from django.conf import settings

class Customer(models.Model):
    name = models.CharField(max_length=255)
    pan_vat_number = models.CharField(max_length=20, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    is_credit_allowed = models.BooleanField(default=False)
    credit_limit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        db_table = '"sales"."customers"'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

class Invoice(models.Model):
    invoice_number = models.CharField(max_length=50, unique=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    
    sub_total = models.DecimalField(max_digits=14, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    taxable_amount = models.DecimalField(max_digits=14, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2)
    grand_total = models.DecimalField(max_digits=14, decimal_places=2)
    
    payment_method = models.CharField(max_length=20, default='CASH')
    status = models.CharField(max_length=20, default='PAID')
    
    is_printed = models.BooleanField(default=False)
    is_locked = models.BooleanField(default=False)
    
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, db_column='created_by')
    created_at = models.DateTimeField(auto_now_add=True)
    fiscal_year = models.CharField(max_length=20, blank=True, null=True)

    class Meta:
        managed = True
        db_table = '"sales"."invoices"'
        ordering = ['-created_at']

    def __str__(self):
        return self.invoice_number

class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    # Use string reference for product to avoid circular import if possible, but standard is fine
    product = models.ForeignKey('inventory.Product', on_delete=models.DO_NOTHING, db_column='product_id') 
    product_name = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        managed = True
        db_table = '"sales"."invoice_items"'

    def __str__(self):
        return f"{self.product_name} ({self.quantity})"
