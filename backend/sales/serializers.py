from rest_framework import serializers
from .models import Customer, Invoice, InvoiceItem
from inventory.models import Product

class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = '__all__'

class InvoiceItemSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField()
    
    class Meta:
        model = InvoiceItem
        fields = ['product_id', 'product_name', 'quantity', 'unit_price', 'discount', 'tax_amount', 'total']

class InvoiceSerializer(serializers.ModelSerializer):
    items = InvoiceItemSerializer(many=True)
    customer_id = serializers.IntegerField()

    class Meta:
        model = Invoice
        fields = [
            'id', 'invoice_number', 'customer_id', 
            'sub_total', 'discount_amount', 'taxable_amount', 
            'tax_amount', 'grand_total', 
            'payment_method', 'status', 'is_printed', 'is_locked',
            'created_at', 'items'
        ]
        read_only_fields = ['invoice_number', 'created_at']

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        invoice = Invoice.objects.create(**validated_data)
        for item_data in items_data:
            InvoiceItem.objects.create(invoice=invoice, **item_data)
        return invoice
