from django.urls import path
from .views import *

urlpatterns = [
    path('', GSTRateListCreateView.as_view(), name='gst-list'),
    path('active/', GSTActiveRateView.as_view(), name='gst-active'),
    path('applicable/', GSTApplicableView.as_view(), name='gst-applicable'),
    path('history/', GSTHistoryView.as_view(), name='gst-history'),
    path('<int:pk>/', GSTRateRetrieveUpdateDestroyView.as_view(), name='gst-detail'),
]