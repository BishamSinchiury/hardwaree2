from django.db import models
from django.conf import settings

class Category(models.Model):
    name = models.CharField(max_length=100)
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='children')
    slug = models.CharField(max_length=100, unique=True, null=True)

    class Meta:
        managed = True
        db_table = '"inventory"."categories"'
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

class Brand(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        managed = True
        db_table = '"inventory"."brands"'

    def __str__(self):
        return self.name

class Product(models.Model):
    ITEM_TYPES = [
        ('LOOSE', 'Loose Items'),
        ('BOXED', 'Boxed Items'),
        ('HEAVY', 'Heavy Materials'),
    ]
    
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=50, unique=True)
    barcode = models.CharField(max_length=100, unique=True, null=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    brand = models.ForeignKey(Brand, on_delete=models.SET_NULL, null=True, blank=True)
    
    item_type = models.CharField(max_length=20, choices=ITEM_TYPES)
    unit = models.CharField(max_length=20)
    
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=13.0)
    
    current_stock = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    min_stock_level = models.DecimalField(max_digits=12, decimal_places=3, default=5)
    reorder_level = models.DecimalField(max_digits=12, decimal_places=3, default=10)
    
    location_rack = models.CharField(max_length=50, blank=True, null=True)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = True
        db_table = '"inventory"."products"'

    def __str__(self):
        return self.name

class StockAdjustment(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    adjustment_type = models.CharField(max_length=20)
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    reason = models.CharField(max_length=50)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, db_column='user_id')
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        db_table = '"inventory"."stock_adjustments"'

    def __str__(self):
        return f"{self.adjustment_type} - {self.product.name}"
