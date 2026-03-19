from django.contrib import admin
from django.utils.html import format_html
from .models import (
    JewelleryType, JewelleryDesign, Accessory, 
    DesignAccessory, DesignVariant, DesignCollection
)

@admin.register(JewelleryType)
class JewelleryTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'display_order', 'designs_count', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name', 'code']
    list_editable = ['display_order']
    
    def designs_count(self, obj):
        return obj.designs.count()
    designs_count.short_description = 'Designs'


class DesignAccessoryInline(admin.TabularInline):
    model = DesignAccessory
    extra = 1


@admin.register(JewelleryDesign)
class JewelleryDesignAdmin(admin.ModelAdmin):
    list_display = [
        'design_code', 'name', 'jewellery_type', 
        'metal', 'weight', 'is_active', 'is_featured',
        'thumbnail_preview'
    ]
    
    list_filter = [
        'jewellery_type', 'metal', 'is_active', 
        'is_featured', 'has_stones', 'created_at'
    ]
    
    search_fields = ['design_code', 'name', 'description']
    readonly_fields = ['design_code', 'slug', 'created_at', 'updated_at']
    
    inlines = [DesignAccessoryInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'name', 'design_code', 'slug',
                'jewellery_type', 'metal'
            )
        }),
        
        ('Physical Attributes', {
            'fields': ('weight', 'purity')
        }),
        
        ('Pricing Configuration', {
            'fields': (
                'making_charge_type', 'making_charge_value',
                'wastage_percent'
            )
        }),
        
        ('Stone Details', {
            'fields': (
                'has_stones', 'stone_weight', 
                'stone_type', 'stone_count'
            ),
            'classes': ('collapse',)
        }),
        
        ('Certification', {
            'fields': ('hallmark_number', 'gia_certificate'),
            'classes': ('collapse',)
        }),
        
        ('Media', {
            'fields': ('primary_image', 'additional_images', 'model_file')
        }),
        
        ('Descriptions', {
            'fields': ('short_description', 'description', 'tags')
        }),
        
        ('Status', {
            'fields': ('is_active', 'is_featured', 'is_customizable')
        }),
        
        ('SEO', {
            'fields': ('meta_title', 'meta_description'),
            'classes': ('collapse',)
        }),
        
        ('Variant', {
            'fields': ('parent_design', 'variant_attributes'),
            'classes': ('collapse',)
        }),
        
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def thumbnail_preview(self, obj):
        if obj.primary_image:
            return format_html(
                '<img src="{}" width="50" height="50" style="object-fit: cover; border-radius: 5px;" />',
                obj.primary_image.url
            )
        return "No Image"
    thumbnail_preview.short_description = 'Preview'


@admin.register(Accessory)
class AccessoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'accessory_type', 'price', 'is_active']
    list_filter = ['accessory_type', 'is_active']
    search_fields = ['name', 'code']


@admin.register(DesignCollection)
class DesignCollectionAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'display_order', 'designs_count', 'is_active']
    filter_horizontal = ['designs']
    
    def designs_count(self, obj):
        return obj.designs.count()
    designs_count.short_description = 'Designs'