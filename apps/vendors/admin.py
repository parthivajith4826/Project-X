from django.contrib import admin
from django.utils.html import format_html
from .models import Vendor

@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    """
    Admin configuration for Vendor model
    """
    list_display = [
        'code', 'name', 'contact_person', 'phone',
        'city', 'gst_status', 'is_active', 'total_purchases',
        'created_at'
    ]
    
    list_filter = [
        'is_active', 'city', 'state', 'country',
        'created_at', 'last_purchase_date'
    ]
    
    search_fields = [
        'code', 'name', 'contact_person',
        'phone', 'email', 'gst_number',
        'city', 'state', 'address_line1'
    ]
    
    readonly_fields = [
        'code', 'total_purchases', 'last_purchase_date',
        'purchase_count', 'created_at', 'updated_at',
        'created_by'
    ]
    
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'code', 'name', 'contact_person',
                ('phone', 'alternate_phone'), 'email'
            )
        }),
        
        ('Address', {
            'fields': (
                'address_line1', 'address_line2',
                ('city', 'state'), ('pincode', 'country')
            )
        }),
        
        ('Business Details', {
            'fields': (
                ('gst_number', 'pan_number'),
                'payment_terms', 'notes'
            )
        }),
        
        ('Status & Metadata', {
            'fields': (
                'is_active', 'created_by',
                ('created_at', 'updated_at')
            )
        }),
        
        ('Performance Metrics', {
            'fields': (
                'total_purchases', 'last_purchase_date',
                'purchase_count'
            ),
            'classes': ('collapse',)
        })
    )
    
    actions = ['activate_vendors', 'deactivate_vendors']
    
    def gst_status(self, obj):
        """Show GST status with color"""
        if obj.gst_number:
            return format_html(
                '<span style="color: green;">✓ {}</span>',
                obj.gst_number[:8] + '...'
            )
        return format_html('<span style="color: orange;">✗ Not Provided</span>')
    gst_status.short_description = 'GST'
    
    def activate_vendors(self, request, queryset):
        """Bulk activate vendors"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} vendors activated.')
    activate_vendors.short_description = "Activate selected vendors"
    
    def deactivate_vendors(self, request, queryset):
        """Bulk deactivate vendors"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} vendors deactivated.')
    deactivate_vendors.short_description = "Deactivate selected vendors"
    
    def save_model(self, request, obj, form, change):
        """Set created_by on save"""
        if not change:  # New object
            obj.created_by = request.user
        super().save_model(request, obj, form, change)