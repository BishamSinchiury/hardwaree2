from django.db import models
from django.conf import settings

class Vendor(models.Model):
    name = models.CharField(max_length=255)
    pan_vat_number = models.CharField(max_length=20, blank=True, null=True)
    contact_person = models.CharField(max_length=100, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.CharField(max_length=100, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        db_table = '"purchases"."vendors"'

    def __str__(self):
        return self.name

class PurchaseOrder(models.Model):
    po_number = models.CharField(max_length=50, unique=True)
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)
    order_date = models.DateField(auto_now_add=True)
    expected_delivery_date = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=20, default='PENDING')
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, db_column='created_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        db_table = '"purchases"."purchase_orders"'

    def __str__(self):
        return self.po_number

class PurchaseItem(models.Model):
    po = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, db_column='po_id', related_name='items')
    product = models.ForeignKey('inventory.Product', on_delete=models.DO_NOTHING, db_column='product_id')
    quantity_ordered = models.DecimalField(max_digits=12, decimal_places=3)
    quantity_received = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    # total_cost is generated in DB, might be read-only in Django or just computed field
    
    class Meta:
        managed = True
        db_table = '"purchases"."purchase_items"'

    def __str__(self):
        return f"{self.product} in {self.po}"

class GRN(models.Model):
    po = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, db_column='po_id')
    vendor_invoice_number = models.CharField(max_length=50, blank=True, null=True)
    received_date = models.DateTimeField(auto_now_add=True)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, db_column='received_by')
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    grand_total = models.DecimalField(max_digits=14, decimal_places=2, null=True)

    class Meta:
        managed = True
        db_table = '"purchases"."grn"'
        verbose_name = "Goods Received Note"
        verbose_name_plural = "Goods Received Notes"

    def __str__(self):
        return f"GRN for {self.po}"
