from django.contrib import admin
from .models import GSTRate

@admin.register(GSTRate)
class GSTRateAdmin(admin.ModelAdmin):
    list_display = ['name', 'total_rate', 'gst_type', 'effective_from', 'effective_to', 'is_active']
    list_filter = ['is_active', 'gst_type', 'effective_from']
    search_fields = ['name', 'hsn_code', 'sac_code']