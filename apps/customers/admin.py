from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from datetime import timedelta
from .models import Customer

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    """
    Admin configuration for Customer model
    """
    list_display = [
        'code', 'name', 'phone', 'email',
        'city', 'loyalty_tier_colored', 'total_purchases',
        'last_purchase_date', 'status_badges', 'created_at'
    ]
    
    list_filter = [
        'loyalty_tier', 'is_active', 'is_blacklisted',
        'city', 'state', 'created_at', 'last_purchase_date'
    ]
    
    search_fields = [
        'code', 'name', 'phone', 'email',
        'city', 'gst_number', 'pan_number'
    ]
    
    readonly_fields = [
        'code', 'total_purchases', 'total_purchase_count',
        'last_purchase_date', 'average_purchase_value',
        'loyalty_points', 'created_at', 'updated_at',
        'created_by'
    ]
    
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'code', 'name',
                ('phone', 'alternate_phone'), 'email'
            )
        }),
        
        ('Address', {
            'fields': (
                'address_line1', 'address_line2',
                ('city', 'state'), ('pincode', 'country')
            )
        }),
        
        ('Demographics', {
            'fields': (
                ('date_of_birth', 'anniversary_date'),
                'gender', 'occupation'
            ),
            'classes': ('collapse',)
        }),
        
        ('Loyalty Program', {
            'fields': (
                'loyalty_tier', 'loyalty_points',
                'total_purchases', 'total_purchase_count',
                'last_purchase_date', 'average_purchase_value'
            )
        }),
        
        ('Status', {
            'fields': (
                ('is_active', 'is_blacklisted'),
                'blacklist_reason'
            )
        }),
        
        ('Business Details', {
            'fields': (
                ('gst_number', 'pan_number'),
                'notes', 'preferences'
            ),
            'classes': ('collapse',)
        }),
        
        ('Metadata', {
            'fields': (
                'created_by',
                ('created_at', 'updated_at')
            ),
            'classes': ('collapse',)
        })
    )
    
    actions = [
        'activate_customers', 
        'deactivate_customers',
        'blacklist_customers',
        'upgrade_to_silver',
        'upgrade_to_gold',
        'upgrade_to_platinum'
    ]
    
    def loyalty_tier_colored(self, obj):
        """Show loyalty tier with colors"""
        colors = {
            'REGULAR': 'gray',
            'SILVER': 'silver',
            'GOLD': 'gold',
            'PLATINUM': 'blue'
        }
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            colors.get(obj.loyalty_tier, 'black'),
            obj.loyalty_tier
        )
    loyalty_tier_colored.short_description = 'Tier'
    
    def status_badges(self, obj):
        """Show status badges"""
        badges = []
        if not obj.is_active:
            badges.append('<span style="background: gray; color: white; padding: 2px 8px; border-radius: 3px;">Inactive</span>')
        if obj.is_blacklisted:
            badges.append('<span style="background: red; color: white; padding: 2px 8px; border-radius: 3px;">Blacklisted</span>')
        if obj.is_new:
            badges.append('<span style="background: green; color: white; padding: 2px 8px; border-radius: 3px;">New</span>')
        if obj.is_birthday_month:
            badges.append('<span style="background: purple; color: white; padding: 2px 8px; border-radius: 3px;">🎂 Birthday</span>')
        
        return format_html(' '.join(badges) if badges else '—')
    status_badges.short_description = 'Status'
    
    # Bulk actions
    def activate_customers(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} customers activated.')
    
    def deactivate_customers(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} customers deactivated.')
    
    def blacklist_customers(self, request, queryset):
        updated = queryset.update(
            is_blacklisted=True,
            blacklist_reason='Blacklisted via admin action'
        )
        self.message_user(request, f'{updated} customers blacklisted.')
    
    def upgrade_to_silver(self, request, queryset):
        updated = queryset.update(loyalty_tier='SILVER')
        self.message_user(request, f'{updated} customers upgraded to Silver.')
    
    def upgrade_to_gold(self, request, queryset):
        updated = queryset.update(loyalty_tier='GOLD')
        self.message_user(request, f'{updated} customers upgraded to Gold.')
    
    def upgrade_to_platinum(self, request, queryset):
        updated = queryset.update(loyalty_tier='PLATINUM')
        self.message_user(request, f'{updated} customers upgraded to Platinum.')
    
    def save_model(self, request, obj, form, change):
        """Set created_by on save"""
        if not change:  # New object
            obj.created_by = request.user
        super().save_model(request, obj, form, change)