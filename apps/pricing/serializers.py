from rest_framework import serializers
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal

class PriceCalculationSerializer(serializers.Serializer):
    """
    Serializer for price calculation request
    """
    # Either design_id OR (metal_id + purity) must be provided
    design_id = serializers.IntegerField(required=False, allow_null=True)
    metal_id = serializers.IntegerField(required=False, allow_null=True)
    purity = serializers.CharField(required=False, allow_blank=True, max_length=20)
    
    # Weight inputs
    gross_weight = serializers.DecimalField(
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(Decimal('0.001'))]
    )
    net_weight = serializers.DecimalField(
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(Decimal('0.001'))]
    )
    
    # Optional overrides
    metal_rate_override = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True,
        validators=[MinValueValidator(0)]
    )
    
    making_charge_override = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        allow_null=True,
        validators=[MinValueValidator(0)]
    )
    
    wastage_percentage_override = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        required=False,
        allow_null=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    
    gst_rate_id = serializers.IntegerField(required=False, allow_null=True)
    
    # For accessories
    is_accessory = serializers.BooleanField(default=False)
    fixed_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        allow_null=True,
        validators=[MinValueValidator(0)]
    )
    
    def validate(self, data):
        """Validate input combinations"""
        # Check if we have enough info to calculate
        if not data.get('is_accessory'):
            has_design = data.get('design_id') is not None
            has_metal = data.get('metal_id') is not None and data.get('purity')
            
            if not (has_design or has_metal):
                raise serializers.ValidationError(
                    "Either design_id or (metal_id + purity) must be provided"
                )
        
        # Net weight cannot exceed gross weight
        if data['net_weight'] > data['gross_weight']:
            raise serializers.ValidationError({
                "net_weight": "Net weight cannot exceed gross weight"
            })
        
        # For accessories, fixed price is required
        if data.get('is_accessory') and not data.get('fixed_price'):
            raise serializers.ValidationError({
                "fixed_price": "Fixed price required for accessories"
            })
        
        return data


class BulkPriceCalculationSerializer(serializers.Serializer):
    """
    Serializer for bulk price calculation
    """
    items = PriceCalculationSerializer(many=True)
    
    def validate_items(self, value):
        if len(value) > 100:
            raise serializers.ValidationError("Cannot process more than 100 items at once")
        return value