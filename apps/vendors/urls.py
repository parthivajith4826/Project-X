from django.urls import path
from .views import (
    VendorListCreateView,
    VendorRetrieveUpdateDestroyView,
    VendorStatsView,
    VendorBulkActionView
)

urlpatterns = [
    # List and create
    path('', VendorListCreateView.as_view(), name='vendor-list'),
    
    # Statistics
    path('stats/', VendorStatsView.as_view(), name='vendor-stats'),
    
    # Bulk actions
    path('bulk/', VendorBulkActionView.as_view(), name='vendor-bulk'),
    
    # Detail, update, delete
    path('<int:pk>/', VendorRetrieveUpdateDestroyView.as_view(), name='vendor-detail'),
]