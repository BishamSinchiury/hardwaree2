from rest_framework import serializers
from .models import Vendor, PurchaseOrder, PurchaseItem, GRN
from inventory.models import Product

class VendorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = '__all__'

class PurchaseItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_id = serializers.IntegerField()

    class Meta:
        model = PurchaseItem
        fields = ['id', 'product_id', 'product_name', 'quantity_ordered', 'quantity_received', 'unit_cost']

class PurchaseOrderSerializer(serializers.ModelSerializer):
    items = PurchaseItemSerializer(many=True)
    vendor_name = serializers.CharField(source='vendor.name', read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = ['id', 'po_number', 'vendor', 'vendor_name', 'order_date', 'expected_delivery_date', 'status', 'total_amount', 'items']
    
    def create(self, validated_data):
        items_data = validated_data.pop('items')
        po = PurchaseOrder.objects.create(**validated_data)
        for item in items_data:
            product = Product.objects.get(id=item['product_id'])
            PurchaseItem.objects.create(po=po, product=product, **item)
        return po

class GRNSerializer(serializers.ModelSerializer):
    class Meta:
        model = GRN
        fields = '__all__'
