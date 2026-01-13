from rest_framework import generics, status, views
from rest_framework.response import Response
from django.db import transaction
from .models import Invoice, InvoiceItem, Customer
from inventory.models import Product, StockAdjustment
from accounting.services import AccountingService # We will implement helpers later
from .serializers import InvoiceSerializer, CustomerSerializer
from datetime import datetime
import decimal

class CreateInvoiceView(views.APIView):
    def post(self, request):
        data = request.data
        items_data = data.get('items', [])
        customer_id = data.get('customer_id')
        payment_method = data.get('payment_method', 'CASH')
        discount_amount = decimal.Decimal(data.get('discount_amount', 0))
        
        if not items_data:
            return Response({"error": "No items provided"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with transaction.atomic():
                # 1. Generate Invoice Number
                from accounting.models import FiscalYear
                try:
                    fy_obj = FiscalYear.objects.get(is_active=True)
                    fiscal_year = fy_obj.name
                except FiscalYear.DoesNotExist:
                     # Fallback or Error
                     today = datetime.now()
                     fiscal_year = f"{today.year if today.month > 4 else today.year-1}/{str(today.year+1 if today.month > 4 else today.year)[-2:]}"
                
                # Find last invoice in this fiscal year (if needed) or just global
                last_invoice = Invoice.objects.filter(fiscal_year=fiscal_year).order_by('-id').first()
                # Parse last sequence if needed, or just use ID. Using ID is safer for uniqueness but FY prefix is better.
                # Let's use simple ID for now as per previous logic, but ideally we track sequence per FY.
                # Assuming ID auto-increments globally.
                new_id = (last_invoice.id + 1) if last_invoice else (Invoice.objects.last().id + 1 if Invoice.objects.last() else 1)
                
                invoice_number = f"INV-{fiscal_year}-{new_id:05d}"
                
                # 2. Calculate Totals
                sub_total = 0
                taxable_amount_total = 0
                tax_total = 0
                
                invoice_items = []
                
                for item in items_data:
                    product_id = item['product_id']
                    qty = decimal.Decimal(item['quantity'])
                    product = Product.objects.select_for_update().get(id=product_id)
                    
                    if product.current_stock < qty and product.item_type != 'SERVICE':
                         raise Exception(f"Insufficient stock for {product.name}")
                    
                    # Deduct Stock
                    product.current_stock -= qty
                    product.save()
                    
                    # Log Stock Movement (TODO: Move to signal or separate service)
                    # StockMovement.objects.create(...)
                    
                    # Pricing
                    price = product.selling_price
                    line_total = price * qty
                    
                    # Tax (VAT 13% if applicable)
                    # Simplified: Assume price is exclusive or inclusive? 
                    # Usually Hardware store is Exclusive or Inclusive. Nepal is 13% VAT.
                    # Let's assume Unit Price is Tax Exclusive for calculation simplicity or derived
                    # We'll use the provided 'unit_price' from frontend or product price.
                    
                    # If we use product.selling_price as exclusive:
                    tax_rate = product.tax_rate
                    tax = (line_total * tax_rate) / 100
                    
                    invoice_items.append({
                        'product': product,
                        'product_name': product.name,
                        'quantity': qty,
                        'unit_price': price,
                        'discount': 0, # Item level discount
                        'tax_amount': tax,
                        'total': line_total + tax
                    })
                    
                    sub_total += line_total
                    tax_total += tax
                
                grand_total = sub_total + tax_total - discount_amount
                
                # 3. Create Invoice
                invoice = Invoice.objects.create(
                    invoice_number=invoice_number,
                    customer_id=customer_id,
                    sub_total=sub_total,
                    discount_amount=discount_amount,
                    taxable_amount=sub_total, # Assuming no non-taxable items for simplicity
                    tax_amount=tax_total,
                    grand_total=grand_total,
                    payment_method=payment_method,
                    status='PAID' if payment_method == 'CASH' else 'PENDING',
                    created_by=request.user if request.user.is_authenticated else None,
                    fiscal_year=fiscal_year
                )
                
                # 4. Create Invoice Items
                for i_data in invoice_items:
                    InvoiceItem.objects.create(
                        invoice=invoice,
                        product=i_data['product'],
                        product_name=i_data['product_name'],
                        quantity=i_data['quantity'],
                        unit_price=i_data['unit_price'],
                        discount=i_data['discount'],
                        tax_amount=i_data['tax_amount'],
                        total=i_data['total']
                    )

                # 5. Accounting Entry
                # Debit Cash (1001) or Accounts Receivable (1004)
                # Credit Sales (4000)
                # Credit VAT Output (2002)
                
                start_lines = []
                if payment_method == 'CASH':
                    start_lines.append({'account_code': '1001', 'debit': grand_total, 'credit': 0})
                else:
                    start_lines.append({'account_code': '1004', 'debit': grand_total, 'credit': 0})
                
                # Sales Revenue is Subtotal (Tax Exclusive ideally, or we account tax separately)
                # In this logic: sum of lines was (price*qty), tax was added on top.
                # So Sales = sub_total (minus item discounts if any included in sub_total?)
                # sub_total here is sum of (selling_price * qty).
                # discount_amount is global discount.
                
                sales_revenue = sub_total - discount_amount
                
                start_lines.append({'account_code': '4000', 'debit': 0, 'credit': sales_revenue})
                
                if tax_total > 0:
                     start_lines.append({'account_code': '2002', 'debit': 0, 'credit': tax_total})
                     
                AccountingService.create_journal_entry(
                    description=f"Invoice {invoice_number}",
                    reference_type="SALES",
                    reference_id=invoice.id,
                    user=request.user if request.user.is_authenticated else None,
                    lines=start_lines
                )
                
                serializer = InvoiceSerializer(invoice)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
                
        except Product.DoesNotExist:
            return Response({"error": "Product not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
