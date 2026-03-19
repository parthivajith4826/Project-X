from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import Smith

@admin.register(Smith)
class SmithAdmin(admin.ModelAdmin):
    """
    Advanced admin configuration for Smith model
    """
    
    list_display = [
        'code', 
        'name_with_photo',
        'specialization_colored',
        'skill_level_badge',
        'assigned_branch_link',
        'phone',
        'workload_indicator',
        'efficiency_stars',
        'status_badges',
        'last_work_date_display'
    ]
    
    list_filter = [
        'specialization',
        'skill_level',
        'employment_type',
        'assigned_branch',
        'is_active',
        'is_available',
        'verification_status',
        ('joining_date', admin.DateFieldListFilter),
    ]
    
    search_fields = [
        'code', 'name', 'phone', 'email',
        'specialization', 'city', 'id_proof_number'
    ]
    
    readonly_fields = [
        'code', 'total_work_orders', 'completed_orders',
        'rejected_orders', 'in_progress_orders', 'avg_completion_days',
        'total_gold_processed', 'last_work_date', 'current_workload',
        'efficiency_rating_display', 'created_at', 'updated_at',
        'created_by'
    ]
    
    fieldsets = (
        ('🔑 Identification', {
            'fields': (
                ('code', 'name'),
                'photo'
            )
        }),
        
        ('🛠️ Professional Details', {
            'fields': (
                ('specialization', 'skill_level'),
                'secondary_specializations',
                ('employment_type', 'joining_date'),
                'experience_years'
            )
        }),
        
        ('📞 Contact Information', {
            'fields': (
                ('phone', 'alternate_phone'),
                'email'
            )
        }),
        
        ('📍 Address', {
            'fields': (
                'address_line1',
                'address_line2',
                ('city', 'state'),
                ('pincode', 'country')
            )
        }),
        
        ('🏢 Branch Assignment', {
            'fields': ('assigned_branch',)
        }),
        
        ('💰 Compensation', {
            'fields': (
                ('making_charge_type', 'making_charge_value'),
                'monthly_salary'
            )
        }),
        
        ('📊 Performance Metrics', {
            'fields': (
                ('total_work_orders', 'completed_orders'),
                ('rejected_orders', 'in_progress_orders'),
                ('avg_completion_days', 'total_gold_processed'),
                'last_work_date',
                'efficiency_rating_display'
            ),
            'classes': ('collapse',)
        }),
        
        ('⚡ Workload Management', {
    'fields': (
        ('current_workload', 'max_workload'),
        ('is_available', 'availability_reason')
    )
}),

('✅ Status & Verification', {
    'fields': (
        ('is_active',),
        ('verification_status', 'verification_date'),
        ('verified_by',)
    )
}),
        
        ('📋 Documents', {
            'fields': (
                ('id_proof_type', 'id_proof_number'),
                ('address_proof_type', 'address_proof_number'),
            ),
            'classes': ('collapse',)
        }),
        
        ('📝 Notes', {
            'fields': ('notes', 'skills_notes')
        }),
        
        ('📅 System Metadata', {
            'fields': (
                ('created_by',),
                ('created_at', 'updated_at')
            ),
            'classes': ('collapse',)
        })
    )
    
    actions = [
        'make_available',
        'make_unavailable',
        'activate_smiths',
        'deactivate_smiths',
        'verify_smiths',
        'update_skill_level'
    ]
    
    # =================================================================
    # Custom Display Methods
    # =================================================================
    
    def name_with_photo(self, obj):
        """Show name with photo thumbnail"""
        if obj.photo:
            return format_html(
                '<img src="{}" width="30" height="30" style="border-radius: 50%; margin-right: 5px;"> {}',
                obj.photo.url,
                obj.name
            )
        return obj.name
    name_with_photo.short_description = 'Name'
    name_with_photo.admin_order_field = 'name'
    
    def specialization_colored(self, obj):
        """Show specialization with color coding"""
        colors = {
            'RING': '#4CAF50',
            'CHAIN': '#2196F3',
            'EARRING': '#9C27B0',
            'NECKLACE': '#FF9800',
            'BANGLE': '#F44336',
            'SETTINGS': '#009688',
            'POLISHING': '#673AB7',
            'MASTER': '#FFD700',
        }
        color = colors.get(obj.specialization, '#607D8B')
        return format_html(
            '<span style="color: {}; font-weight: bold;">●</span> {}',
            color,
            obj.get_specialization_display()
        )
    specialization_colored.short_description = 'Specialization'
    
    def skill_level_badge(self, obj):
        """Show skill level as badge"""
        colors = {
            'TRAINEE': '#9E9E9E',
            'JUNIOR': '#2196F3',
            'SENIOR': '#FF9800',
            'EXPERT': '#F44336',
            'MASTER': '#FFD700',
        }
        return format_html(
            '<span style="background: {}; color: {}; padding: 3px 8px; border-radius: 10px; font-size: 0.8em;">{}</span>',
            colors.get(obj.skill_level, '#9E9E9E'),
            'white' if obj.skill_level != 'MASTER' else 'black',
            obj.get_skill_level_display()
        )
    skill_level_badge.short_description = 'Skill Level'
    
    def assigned_branch_link(self, obj):
        """Link to branch admin"""
        url = reverse('admin:branches_branch_change', args=[obj.assigned_branch.id])
        return format_html('<a href="{}">{}</a>', url, obj.assigned_branch.name)
    assigned_branch_link.short_description = 'Branch'
    
    def workload_indicator(self, obj):
        """Visual workload indicator"""
        percentage = obj.workload_percentage
        if percentage < 50:
            color = '#4CAF50'
            emoji = '🟢'
        elif percentage < 80:
            color = '#FF9800'
            emoji = '🟠'
        else:
            color = '#F44336'
            emoji = '🔴'
        
        return format_html(
            '<span style="color: {};">{} {}/{} ({:.0f}%)</span>',
            color,
            emoji,
            obj.current_workload,
            obj.max_workload,
            percentage
        )
    workload_indicator.short_description = 'Workload'
    
    def efficiency_stars(self, obj):
        """Show efficiency rating as stars"""
        rating = obj.efficiency_rating
        stars = '⭐' * int(rating / 20) if rating > 0 else '—'
        return format_html(
            '<span title="{}% efficiency">{} {:.1f}%</span>',
            rating,
            stars,
            rating
        )
    efficiency_stars.short_description = 'Efficiency'
    
    def status_badges(self, obj):
        """Show status badges"""
        badges = []
        
        if not obj.is_active:
            badges.append('<span style="background: #9E9E9E; color: white; padding: 2px 8px; border-radius: 3px;">Inactive</span>')
        elif not obj.is_available:
            badges.append(f'<span style="background: #FF9800; color: white; padding: 2px 8px; border-radius: 3px;">Unavailable</span>')
        
        if obj.verification_status:
            badges.append('<span style="background: #4CAF50; color: white; padding: 2px 8px; border-radius: 3px;">✓ Verified</span>')
        
        if obj.can_accept_work():
            badges.append('<span style="background: #2196F3; color: white; padding: 2px 8px; border-radius: 3px;">Available</span>')
        
        return format_html(' '.join(badges) if badges else '—')
    status_badges.short_description = 'Status'
    
    def last_work_date_display(self, obj):
        """Display last work date with color coding"""
        if not obj.last_work_date:
            return 'No work yet'
        
        days_ago = (timezone.now() - obj.last_work_date).days
        if days_ago < 7:
            color = '#4CAF50'
        elif days_ago < 30:
            color = '#FF9800'
        else:
            color = '#F44336'
        
        return format_html(
            '<span style="color: {};">{} ({}d ago)</span>',
            color,
            obj.last_work_date.strftime('%Y-%m-%d'),
            days_ago
        )
    last_work_date_display.short_description = 'Last Work'
    
    def efficiency_rating_display(self, obj):
        """Display efficiency rating with progress bar"""
        rating = obj.efficiency_rating
        return format_html(
            '''
            <div style="background: #f0f0f0; width: 200px; height: 20px; border-radius: 10px;">
                <div style="background: #4CAF50; width: {}%; height: 100%; border-radius: 10px; text-align: center; color: white; line-height: 20px;">
                    {:.1f}%
                </div>
            </div>
            ''',
            rating,
            rating
        )
    efficiency_rating_display.short_description = 'Efficiency Rating'
    
    # =================================================================
    # Bulk Actions
    # =================================================================
    
    def make_available(self, request, queryset):
        updated = queryset.filter(is_active=True).update(
            is_available=True,
            availability_reason=''
        )
        self.message_user(request, f'{updated} smiths marked as available.')
    make_available.short_description = "Mark selected as Available"
    
    def make_unavailable(self, request, queryset):
        updated = queryset.filter(is_active=True, is_available=True).update(
            is_available=False,
            availability_reason='Admin action'
        )
        self.message_user(request, f'{updated} smiths marked as unavailable.')
    make_unavailable.short_description = "Mark selected as Unavailable"
    
    def activate_smiths(self, request, queryset):
        updated = queryset.filter(is_active=False).update(
            is_active=True,
            is_available=True
        )
        self.message_user(request, f'{updated} smiths activated.')
    activate_smiths.short_description = "Activate selected smiths"
    
    def deactivate_smiths(self, request, queryset):
        updated = queryset.filter(is_active=True).update(
            is_active=False,
            is_available=False,
            availability_reason='Deactivated via admin'
        )
        self.message_user(request, f'{updated} smiths deactivated.')
    deactivate_smiths.short_description = "Deactivate selected smiths"
    
    def verify_smiths(self, request, queryset):
        updated = queryset.filter(verification_status=False).update(
            verification_status=True,
            verification_date=timezone.now(),
            verified_by=request.user
        )
        self.message_user(request, f'{updated} smiths verified.')
    verify_smiths.short_description = "Verify selected smiths"
    
    def update_skill_level(self, request, queryset):
        """Custom action with intermediate page"""
        if 'apply' in request.POST:
            skill_level = request.POST['skill_level']
            updated = queryset.update(skill_level=skill_level)
            self.message_user(request, f'{updated} smiths updated to {skill_level}')
            return
        return None  # This will show the intermediate page
    
    update_skill_level.short_description = "Update skill level"
    
    def save_model(self, request, obj, form, change):
        """Set created_by on save"""
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)