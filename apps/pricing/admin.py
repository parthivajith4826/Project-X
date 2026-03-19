from django.contrib import admin
from .models import MakingChargeRule, WastageRule, PriceHistory

@admin.register(MakingChargeRule)
class MakingChargeRuleAdmin(admin.ModelAdmin):
    list_display = ['name', 'jewellery_type', 'metal', 'charge_type', 'charge_value', 'is_active']
    list_filter = ['is_active', 'charge_type', 'jewellery_type']

@admin.register(WastageRule)
class WastageRuleAdmin(admin.ModelAdmin):
    list_display = ['jewellery_type', 'metal_purity', 'wastage_percentage', 'is_active']
    list_filter = ['is_active', 'jewellery_type']

@admin.register(PriceHistory)
class PriceHistoryAdmin(admin.ModelAdmin):
    list_display = ['design_id', 'final_price', 'created_at']
    readonly_fields = ['input_params', 'calculation_breakup', 'final_price']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False