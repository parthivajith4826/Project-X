from django.urls import path
from .views import (
    CustomerListCreateView,
    CustomerRetrieveUpdateDestroyView,
    CustomerStatsView,
    CustomerTierUpdateView,
    CustomerBulkActionView
)

urlpatterns = [
    # List and create
    path('', CustomerListCreateView.as_view(), name='customer-list'),
    
    # Statistics
    path('stats/', CustomerStatsView.as_view(), name='customer-stats'),
    
    # Tier management
    path('tiers/update/', CustomerTierUpdateView.as_view(), name='customer-tier-update'),
    
    # Bulk actions
    path('bulk/', CustomerBulkActionView.as_view(), name='customer-bulk'),
    
    # Detail, update, delete
    path('<int:pk>/', CustomerRetrieveUpdateDestroyView.as_view(), name='customer-detail'),
]