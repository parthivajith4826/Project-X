from django.urls import path
from .views import *

urlpatterns = [
    path('calculate/', PriceCalculateView.as_view(), name='price-calculate'),
    path('bulk/', BulkPriceCalculateView.as_view(), name='price-bulk'),
    path('breakup/<int:design_id>/', PriceBreakupView.as_view(), name='price-breakup'),
    path('formulas/', PricingFormulasView.as_view(), name='pricing-formulas'),
]