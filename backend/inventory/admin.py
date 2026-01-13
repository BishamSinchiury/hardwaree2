from django.contrib import admin
from .models import Category, Brand, Product, StockAdjustment

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'slug')
    search_fields = ('name',)

@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('name',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'price_display', 'current_stock', 'item_type')
    search_fields = ('name', 'sku', 'barcode')
    list_filter = ('item_type', 'category', 'brand')
    
    def price_display(self, obj):
        return obj.selling_price
    price_display.short_description = "Price"

@admin.register(StockAdjustment)
class StockAdjustmentAdmin(admin.ModelAdmin):
    list_display = ('product', 'adjustment_type', 'quantity', 'reason', 'created_at')
    list_filter = ('adjustment_type', 'reason')
