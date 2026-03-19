from django.urls import path
from .views import *

urlpatterns = [
    path('', MetalListCreateView.as_view(), name='metal-list'),
    path('active/', MetalActiveListView.as_view(), name='metal-active'),
    path('<int:pk>/', MetalRetrieveUpdateDestroyView.as_view(), name='metal-detail'),
    
    # Metal rates
    path('rates/', MetalRateCreateView.as_view(), name='rate-create'),
    path('rates/latest/', MetalRateLatestView.as_view(), name='rates-latest'),
    path('rates/latest/<int:metal_id>/', MetalRateLatestView.as_view(), name='rate-latest-metal'),
    path('rates/history/', MetalRateHistoryView.as_view(), name='rate-history'),
    path('rates/bulk/', MetalRateBulkImportView.as_view(), name='rate-bulk'),
    path('rates/check-freshness/', MetalRateFreshnessCheckView.as_view(), name='rate-freshness'),
]