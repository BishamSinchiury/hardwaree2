from django.urls import path
from .views import CreateInvoiceView

urlpatterns = [
    path('invoice/create/', CreateInvoiceView.as_view(), name='create-invoice'),
]
# TODO: Add viewsets for invoice listing if needed
