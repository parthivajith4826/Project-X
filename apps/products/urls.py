from django.urls import path
from .views import *

urlpatterns = [
    # Jewellery Types
    path('types/', JewelleryTypeListCreateView.as_view(), name='type-list'),
    path('types/active/', JewelleryTypeActiveListView.as_view(), name='type-active'),
    path('types/<int:pk>/', JewelleryTypeRetrieveUpdateDestroyView.as_view(), name='type-detail'),
    
    # Designs
    path('designs/', JewelleryDesignListCreateView.as_view(), name='design-list'),
    path('designs/sku/generate/', SKUGenerateView.as_view(), name='sku-generate'),
    path('designs/bulk-status/', DesignBulkStatusUpdateView.as_view(), name='design-bulk-status'),
    path('designs/<int:pk>/', JewelleryDesignRetrieveUpdateDestroyView.as_view(), name='design-detail'),
    path('designs/<int:pk>/duplicate/', DesignDuplicateView.as_view(), name='design-duplicate'),
    
    # 🔴 FIXED: These should be separate views, not actions on the detail view
    path('designs/<int:pk>/add-accessory/', AddAccessoryToDesignView.as_view(), name='design-add-accessory'),
    path('designs/<int:pk>/remove-accessory/', RemoveAccessoryFromDesignView.as_view(), name='design-remove-accessory'),
    
    # Accessories
    path('accessories/', AccessoryListCreateView.as_view(), name='accessory-list'),
    path('accessories/<int:pk>/', AccessoryRetrieveUpdateDestroyView.as_view(), name='accessory-detail'),
    
    # Collections
    path('collections/', DesignCollectionListCreateView.as_view(), name='collection-list'),
    path('collections/<int:pk>/', DesignCollectionDetailView.as_view(), name='collection-detail'),
    
    # 🔴 FIXED: These should be separate views
    path('collections/<int:pk>/add-designs/', AddDesignsToCollectionView.as_view(), name='collection-add-designs'),
    path('collections/<int:pk>/remove-designs/', RemoveDesignsFromCollectionView.as_view(), name='collection-remove-designs'),
]