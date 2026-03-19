from rest_framework import serializers
from django.core.validators import MinValueValidator
from django.utils.text import slugify
from .models import (
    JewelleryType, JewelleryDesign, Accessory, 
    DesignAccessory, DesignVariant, DesignCollection
)
from apps.metals.serializers import MetalSerializer

class JewelleryTypeSerializer(serializers.ModelSerializer):
    """
    Serializer for Jewellery Type
    """
    design_count = serializers.SerializerMethodField()
    
    class Meta:
        model = JewelleryType
        fields = [
            'id', 'name', 'code', 'description', 'image',
            'default_making_charge_type', 'default_making_charge_value',
            'default_wastage_percent', 'display_order', 'is_active',
            'design_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_design_count(self, obj):
        return obj.designs.filter(is_active=True).count()
    
    def validate_code(self, value):
        """Ensure code is uppercase and unique"""
        value = value.upper()
        if JewelleryType.objects.filter(code=value).exclude(pk=self.instance.pk if self.instance else None).exists():
            raise serializers.ValidationError("Code must be unique")
        return value


class JewelleryTypeListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views"""
    class Meta:
        model = JewelleryType
        fields = ['id', 'name', 'code', 'image', 'is_active', 'display_order']


class AccessorySerializer(serializers.ModelSerializer):
    """Serializer for Accessories"""
    class Meta:
        model = Accessory
        fields = [
            'id', 'name', 'code', 'accessory_type',
            'description', 'weight', 'price', 'gst_rate',
            'image', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class AccessoryListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for accessory list"""
    class Meta:
        model = Accessory
        fields = ['id', 'name', 'code', 'price', 'image', 'is_active']


class DesignAccessorySerializer(serializers.ModelSerializer):
    """Serializer for design-accessory relationship"""
    accessory_details = AccessoryListSerializer(source='accessory', read_only=True)
    
    class Meta:
        model = DesignAccessory
        fields = ['id', 'accessory', 'accessory_details', 'quantity']


class JewelleryDesignSerializer(serializers.ModelSerializer):
    """
    Comprehensive serializer for Jewellery Design
    """
    jewellery_type_name = serializers.CharField(source='jewellery_type.name', read_only=True)
    jewellery_type_code = serializers.CharField(source='jewellery_type.code', read_only=True)
    
    metal_name = serializers.CharField(source='metal.name', read_only=True)
    metal_code = serializers.CharField(source='metal.code', read_only=True)
    metal_purity = serializers.CharField(source='metal.purity', read_only=True)
    
    accessories = DesignAccessorySerializer(source='designaccessory_set', many=True, read_only=True)
    
    # Computed fields
    effective_making_charge_type = serializers.CharField(read_only=True)
    effective_making_charge_value = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    effective_wastage_percent = serializers.DecimalField(max_digits=5, decimal_places=2, read_only=True)
    total_accessory_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    # Image URLs
    primary_image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = JewelleryDesign
        fields = [
            # Identification
            'id', 'name', 'design_code', 'slug',
            
            # Relationships
            'jewellery_type', 'jewellery_type_name', 'jewellery_type_code',
            'metal', 'metal_name', 'metal_code', 'metal_purity',
            
            # Physical
            'weight', 'purity',
            
            # Making charge
            'making_charge_type', 'making_charge_value',
            'effective_making_charge_type', 'effective_making_charge_value',
            
            # Wastage
            'wastage_percent', 'effective_wastage_percent',
            
            # Stones
            'has_stones', 'stone_weight', 'stone_type', 'stone_count',
            
            # Certification
            'hallmark_number', 'gia_certificate',
            
            # Media
            'primary_image', 'primary_image_url', 'additional_images',
            'model_file',
            
            # Descriptions
            'short_description', 'description', 'tags',
            
            # Accessories
            'accessories', 'total_accessory_price',
            
            # Variants
            'parent_design', 'variant_attributes',
            
            # Status
            'is_active', 'is_customizable', 'is_featured',
            
            # SEO
            'meta_title', 'meta_description',
            
            # Metadata
            'created_at', 'updated_at', 'created_by'
        ]
        read_only_fields = ['design_code', 'slug', 'created_at', 'updated_at', 'created_by']
    
    def get_primary_image_url(self, obj):
        """Get full URL for primary image"""
        if obj.primary_image:
            return obj.primary_image.url
        return None
    
    def validate_weight(self, value):
        """Ensure weight is positive and reasonable"""
        if value <= 0:
            raise serializers.ValidationError("Weight must be positive")
        if value > 1000:  # 1kg max for single design
            raise serializers.ValidationError("Weight seems too high (max 1000g)")
        return value
    
    def validate(self, data):
        """Cross-field validation"""
        # If has_stones is True, stone details should be provided
        if data.get('has_stones'):
            if not data.get('stone_weight'):
                raise serializers.ValidationError({
                    "stone_weight": "Stone weight required when has_stones is True"
                })
        
        # Validate making charge based on type
        making_charge_type = data.get('making_charge_type')
        making_charge_value = data.get('making_charge_value', 0)
        
        if making_charge_type == 'PERCENTAGE' and making_charge_value > 100:
            raise serializers.ValidationError({
                "making_charge_value": "Percentage cannot exceed 100%"
            })
        
        return data


class JewelleryDesignListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for list views
    """
    jewellery_type_name = serializers.CharField(source='jewellery_type.name', read_only=True)
    metal_name = serializers.CharField(source='metal.name', read_only=True)
    primary_image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = JewelleryDesign
        fields = [
            'id', 'name', 'design_code', 
            'jewellery_type_name', 'metal_name',
            'weight', 'purity', 'primary_image_url',
            'is_active', 'is_featured', 'created_at'
        ]
    
    def get_primary_image_url(self, obj):
        if obj.primary_image:
            return obj.primary_image.url
        return None


class JewelleryDesignCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for create/update operations
    """
    class Meta:
        model = JewelleryDesign
        fields = [
            'name', 'jewellery_type', 'metal', 'weight', 'purity',
            'making_charge_type', 'making_charge_value', 'wastage_percent',
            'has_stones', 'stone_weight', 'stone_type', 'stone_count',
            'hallmark_number', 'gia_certificate',
            'primary_image', 'additional_images',
            'short_description', 'description', 'tags',
            'is_active', 'is_customizable', 'is_featured',
            'meta_title', 'meta_description',
            'parent_design', 'variant_attributes'
        ]
    
    def create(self, validated_data):
        """Set created_by to current user"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['created_by'] = request.user
        return super().create(validated_data)


class SKUGenerationSerializer(serializers.Serializer):
    """
    Serializer for SKU generation request
    """
    jewellery_type_id = serializers.IntegerField()
    metal_id = serializers.IntegerField()
    count = serializers.IntegerField(default=1, min_value=1, max_value=100)
    
    def validate(self, data):
        """Validate that the type and metal exist"""
        from .models import JewelleryType, JewelleryDesign
        from apps.metals.models import Metal
        
        try:
            jewellery_type = JewelleryType.objects.get(id=data['jewellery_type_id'])
        except JewelleryType.DoesNotExist:
            raise serializers.ValidationError({"jewellery_type_id": "Type not found"})
        
        try:
            metal = Metal.objects.get(id=data['metal_id'])
        except Metal.DoesNotExist:
            raise serializers.ValidationError({"metal_id": "Metal not found"})
        
        # Store objects for later use
        data['_jewellery_type'] = jewellery_type
        data['_metal'] = metal
        
        return data


class DesignDuplicateSerializer(serializers.Serializer):
    """
    Serializer for design duplication
    """
    new_name = serializers.CharField(required=False)
    new_code = serializers.CharField(required=False)
    include_accessories = serializers.BooleanField(default=True)
    copy_images = serializers.BooleanField(default=True)


class DesignBulkStatusSerializer(serializers.Serializer):
    """
    Serializer for bulk status update
    """
    design_ids = serializers.ListField(child=serializers.IntegerField())
    is_active = serializers.BooleanField()
    
    def validate_design_ids(self, value):
        if len(value) > 100:
            raise serializers.ValidationError("Cannot update more than 100 designs at once")
        return value


class DesignCollectionSerializer(serializers.ModelSerializer):
    """
    Serializer for design collections
    """
    design_count = serializers.SerializerMethodField()
    
    class Meta:
        model = DesignCollection
        fields = [
            'id', 'name', 'code', 'description', 'image',
            'design_count', 'is_active', 'display_order',
            'created_at'
        ]
    
    def get_design_count(self, obj):
        return obj.designs.filter(is_active=True).count()


class DesignCollectionDetailSerializer(serializers.ModelSerializer):
    """
    Detailed serializer with designs included
    """
    designs = JewelleryDesignListSerializer(many=True, read_only=True)
    
    class Meta:
        model = DesignCollection
        fields = [
            'id', 'name', 'code', 'description', 'image',
            'designs', 'is_active', 'display_order', 'created_at'
        ]