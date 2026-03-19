from django.contrib import admin
from .models import Metal, MetalRate


@admin.register(Metal)
class MetalAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'purity', 'get_current_rate', 'unit', 'is_active', 'display_order']
    list_filter = ['is_active', 'metal_type', 'unit']
    search_fields = ['name', 'code', 'purity']
    list_editable = ['display_order', 'is_active']

    def get_current_rate(self, obj):
        """
        Fetch latest metal rate
        """
        latest_rate = MetalRate.objects.filter(metal=obj).order_by('-effective_date').first()

        if latest_rate:
            return latest_rate.rate
        return "N/A"

    get_current_rate.short_description = "Current Rate"
    get_current_rate.admin_order_field = 'name'


@admin.register(MetalRate)
class MetalRateAdmin(admin.ModelAdmin):
    list_display = ['metal', 'rate', 'effective_date', 'source', 'created_at']
    list_filter = ['metal', 'source', 'effective_date']
    search_fields = ['metal__name', 'notes']
    readonly_fields = ['created_at', 'created_by']

    def has_delete_permission(self, request, obj=None):
        return False  # Prevent deleting historical rates

    def has_change_permission(self, request, obj=None):
        return False  # Prevent editing historical rates