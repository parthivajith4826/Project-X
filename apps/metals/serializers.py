from rest_framework import serializers
from django.core.validators import MinValueValidator
from .models import Metal, MetalRate

class MetalSerializer(serializers.ModelSerializer):
    """
    Metal serializer for CRUD operations
    """
    current_rate=serializers.SerializerMethodField()
    
    
    class Meta:
        
        model = Metal
        fields = [
            'id', 'name', 'code', 'metal_type', 'purity', 'purity_percentage',
            'unit', 'symbol', 'current_rate', 'is_active', 'display_order',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at', 'current_rate']
    
    def get_current_rate(self, obj):
        rate = MetalRate.objects.filter(metal=obj).order_by('-effective_date').first()
        return rate.rate if rate else None   
    

    def validate_purity_percentage(self, value):
        """Validate purity percentage"""
        if value <= 0 or value > 100:
            raise serializers.ValidationError("Purity percentage must be between 0 and 100")
        return value


class MetalListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for list views
    """
    current_rate=serializers.SerializerMethodField()
    class Meta:
        model = Metal
        fields = ['id', 'name', 'code', 'purity', 'symbol', 'current_rate', 'is_active']
        
    def get_current_rate(self,obj):
        rate=MetalRate.objects.filter(metal=obj).order_by('-effective_date').first()
        return rate.rate if rate else None
        


class MetalRateSerializer(serializers.ModelSerializer):
    """
    Metal rate serializer - INSERT ONLY
    """
    metal_name = serializers.CharField(source='metal.name', read_only=True)
    metal_code = serializers.CharField(source='metal.code', read_only=True)
    
    class Meta:
        model = MetalRate
        fields = [
            'id', 'metal', 'metal_name', 'metal_code',
            'rate', 'effective_date', 'source', 'notes',
            'created_at', 'created_by'
        ]
        read_only_fields = ['created_at', 'created_by']

    def validate(self, data):
        """Ensure rate is positive and effective_date is not in future too far"""
        if data['rate'] <= 0:
            raise serializers.ValidationError({"rate": "Rate must be positive"})
        
        # Don't allow dates too far in the future
        from django.utils import timezone
        from datetime import timedelta
        
        max_future = timezone.now() + timedelta(days=7)
        if data['effective_date'] > max_future:
            raise serializers.ValidationError({
                "effective_date": "Cannot set rates more than 7 days in future"
            })
        
        return data


class MetalRateBulkSerializer(serializers.Serializer):
    """
    Bulk import serializer for metal rates
    """
    rates = serializers.ListField(
        child=serializers.DictField()
    )
    
    def validate_rates(self, value):
        """Validate all rates in bulk"""
        if len(value) > 1000:
            raise serializers.ValidationError("Cannot import more than 1000 rates at once")
        
        validated_rates = []
        errors = []
        
        for idx, rate_data in enumerate(value):
            rate_serializer = MetalRateSerializer(data=rate_data)
            if rate_serializer.is_valid():
                validated_rates.append(rate_serializer.validated_data)
            else:
                errors.append({
                    'index': idx,
                    'errors': rate_serializer.errors
                })
        
        if errors:
            raise serializers.ValidationError({"bulk_errors": errors})
        
        return validated_rates