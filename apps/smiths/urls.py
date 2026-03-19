from django.urls import path
from .views import (
    SmithListCreateView,
    SmithRetrieveUpdateDestroyView,
    SmithStatsView,
    SmithPerformanceView,
    SmithSpecializationsView,
    SmithByBranchView,
    SmithBulkActionView,
    SmithAvailabilityCheckView
)

urlpatterns = [
    # List and create
    path('', SmithListCreateView.as_view(), name='smith-list'),
    
    # Statistics
    path('stats/', SmithStatsView.as_view(), name='smith-stats'),
    
    # Performance metrics
    path('performance/', SmithPerformanceView.as_view(), name='smith-performance'),
    
    # Specializations
    path('specializations/', SmithSpecializationsView.as_view(), name='smith-specializations'),
    
    # Availability check
    path('availability/', SmithAvailabilityCheckView.as_view(), name='smith-availability'),
    
    # Bulk actions
    path('bulk/', SmithBulkActionView.as_view(), name='smith-bulk'),
    
    # By branch
    path('branch/<int:branch_id>/', SmithByBranchView.as_view(), name='smith-by-branch'),
    
    # Detail, update, delete
    path('<int:pk>/', SmithRetrieveUpdateDestroyView.as_view(), name='smith-detail'),
]