from rest_framework import viewsets, status, views
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from .models import Vendor, PurchaseOrder, PurchaseItem, GRN
from .serializers import VendorSerializer, PurchaseOrderSerializer, GRNSerializer
from inventory.models import Product, StockAdjustment
from accounting.services import AccountingService
from datetime import datetime
import decimal

class VendorViewSet(viewsets.ModelViewSet):
    queryset = Vendor.objects.all()
    serializer_class = VendorSerializer

class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.all()
    serializer_class = PurchaseOrderSerializer

    @action(detail=True, methods=['post'])
    def receive(self, request, pk=None):
        """
        Convert PO to GRN, Update Stock, Create Accounting Entry
        """
        po = self.get_object()
        if po.status != 'PENDING':
            return Response({"error": "PO already processed"}, status=status.HTTP_400_BAD_REQUEST)
        
        vendor_invoice_number = request.data.get('vendor_invoice_number')
        
        try:
            with transaction.atomic():
                # 1. Update PO Status
                po.status = 'RECEIVED'
                po.save()
                
                # 2. Create GRN
                grn = GRN.objects.create(
                    po=po,
                    vendor_invoice_number=vendor_invoice_number,
                    received_by=request.user if request.user.is_authenticated else None,
                    total_amount=po.total_amount, # Simplified, should verify actuals
                    tax_amount=0, # Calculate if needed
                    grand_total=po.total_amount
                )

                # 3. Update Inventory
                for item in po.items.all():
                    product = item.product
                    product.current_stock += item.quantity_ordered # Assuming full receipt
                    # Update Cost Price if Weighted Average?
                    # For now just update stock
                    product.save()
                    
                    StockAdjustment.objects.create(
                        product=product,
                        adjustment_type='INCREASE',
                        quantity=item.quantity_ordered,
                        reason='PURCHASE',
                        user=request.user if request.user.is_authenticated else None,
                        notes=f"GRN Ref: {grn.id}"
                    )

                # 4. Accounting Entry
                # Debit Inventory Asset (1003), Credit Accounts Payable (2001)
                AccountingService.create_journal_entry(
                    description=f"GRN for PO {po.po_number}",
                    reference_type="PURCHASE",
                    reference_id=grn.id,
                    user=request.user if request.user.is_authenticated else None,
                    lines=[
                        {'account_code': '1003', 'debit': po.total_amount, 'credit': 0},
                        {'account_code': '2001', 'debit': 0, 'credit': po.total_amount}
                    ]
                )

                return Response({'status': 'GRN Created', 'grn_id': grn.id})
                
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
