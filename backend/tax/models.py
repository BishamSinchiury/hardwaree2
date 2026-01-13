from django.db import models
from django.conf import settings

class SalesRegister(models.Model):
    # This maps to a view, so no primary key by default. Django needs one.
    # The view doesn't have a specific ID but invoice_number serves as a unique key effectively.
    # Or create a synthetic ID in view. For now, we can use invoice_number as pk if unique.
    invoice_number = models.CharField(max_length=50, primary_key=True)
    invoice_date = models.DateTimeField()
    customer_name = models.CharField(max_length=255)
    customer_pan = models.CharField(max_length=20)
    total_sales = models.DecimalField(max_digits=14, decimal_places=2)
    taxable_amount = models.DecimalField(max_digits=14, decimal_places=2)
    vat = models.DecimalField(max_digits=14, decimal_places=2)
    grand_total = models.DecimalField(max_digits=14, decimal_places=2)
    created_by = models.IntegerField() # Just ID reference

    class Meta:
        managed = False
        db_table = '"tax"."sales_register"'

    def __str__(self):
        return self.invoice_number

class PurchaseRegister(models.Model):
    # This maps to view. The vendor_invoice_number plus vendor might be unique or not.
    # The view joins grn, po, vendor. GRN ID might be a good PK if included, but it wasn't.
    # I'll rely on vendor_invoice_number as PK for read-only access, but be careful.
    vendor_invoice_number = models.CharField(max_length=50, primary_key=True)
    received_date = models.DateTimeField()
    vendor_name = models.CharField(max_length=255)
    vendor_pan = models.CharField(max_length=20)
    vat_input = models.DecimalField(max_digits=14, decimal_places=2)
    grand_total = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        managed = False
        db_table = '"tax"."purchase_register"'

    def __str__(self):
        return self.vendor_invoice_number
