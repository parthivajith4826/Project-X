from rest_framework import serializers
from phonenumber_field.serializerfields import PhoneNumberField
from .models import Customer
import re

class CustomerSerializer(serializers.ModelSerializer):
    """
    Customer serializer for CRUD operations
    """
    
    # Use PhoneNumberField for proper validation
    phone = PhoneNumberField()
    alternate_phone = PhoneNumberField(required=False, allow_blank=True)
    
    # Read-only fields
    code = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True, format="%Y-%m-%d %H:%M")
    updated_at = serializers.DateTimeField(read_only=True, format="%Y-%m-%d %H:%M")
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    
    # Computed fields
    full_address = serializers.CharField(read_only=True)
    is_new = serializers.BooleanField(read_only=True)
    is_birthday_month = serializers.BooleanField(read_only=True)
    tier_discount = serializers.IntegerField(read_only=True)
    can_purchase = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Customer
        fields = [
            # Identification
            'id', 'code', 'name',
            
            # Contact
            'phone', 'alternate_phone', 'email',
            
            # Address
            'address_line1', 'address_line2', 'city', 'state', 'pincode', 'country',
            'full_address',
            
            # Demographics
            'date_of_birth', 'anniversary_date', 'gender', 'occupation',
            
            # Loyalty
            'loyalty_tier', 'loyalty_points', 'tier_discount',
            
            # Purchase stats
            'total_purchases', 'total_purchase_count', 
            'last_purchase_date', 'average_purchase_value',
            
            # Status
            'is_active', 'is_blacklisted', 'blacklist_reason',
            'is_new', 'is_birthday_month', 'can_purchase',
            
            # Business
            'gst_number', 'pan_number',
            
            # Notes & preferences
            'notes', 'preferences',
            
            # Metadata
            'created_at', 'updated_at', 'created_by', 'created_by_name'
        ]
        read_only_fields = [
            'code', 'total_purchases', 'total_purchase_count',
            'last_purchase_date', 'average_purchase_value',
            'loyalty_points', 'created_at', 'updated_at'
        ]

    def validate_pincode(self, value):
        """Validate pincode format"""
        if value and not re.match(r'^\d{6}$', value):
            raise serializers.ValidationError("Pincode must be 6 digits")
        return value

    def validate_gst_number(self, value):
        """Validate GST number if provided"""
        if value:
            value = value.upper().replace(' ', '')
            pattern = r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}[Z]{1}[0-9A-Z]{1}$'
            if not re.match(pattern, value):
                raise serializers.ValidationError("Invalid GST number format")
        return value

    def validate_pan_number(self, value):
        """Validate PAN number if provided"""
        if value:
            value = value.upper()
            pattern = r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$'
            if not re.match(pattern, value):
                raise serializers.ValidationError("Invalid PAN number format")
        return value

    def validate(self, data):
        """Cross-field validation"""
        # If blacklisted, reason is required
        if data.get('is_blacklisted') and not data.get('blacklist_reason'):
            raise serializers.ValidationError({
                "blacklist_reason": "Reason required when blacklisting customer"
            })
        
        return data


class CustomerListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for list views (optimized)
    """
    phone = serializers.CharField()  # String representation for list
    
    class Meta:
        model = Customer
        fields = [
            'id', 'code', 'name', 'phone', 'email',
            'city', 'loyalty_tier', 'loyalty_points',
            'total_purchases', 'last_purchase_date',
            'is_active', 'is_blacklisted', 'created_at'
        ]


class CustomerCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for create/update operations
    """
    phone = PhoneNumberField()
    alternate_phone = PhoneNumberField(required=False, allow_blank=True)
    
    class Meta:
        model = Customer
        fields = [
            'name', 'phone', 'alternate_phone', 'email',
            'address_line1', 'address_line2', 'city', 'state', 'pincode', 'country',
            'date_of_birth', 'anniversary_date', 'gender', 'occupation',
            'gst_number', 'pan_number',
            'notes', 'preferences',
            'is_active', 'is_blacklisted', 'blacklist_reason'
        ]
    
    def create(self, validated_data):
        """Set created_by to current user"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['created_by'] = request.user
        return super().create(validated_data)


class CustomerTierUpdateSerializer(serializers.Serializer):
    """
    Serializer for manually updating customer tier
    """
    customer_ids = serializers.ListField(child=serializers.IntegerField())
    new_tier = serializers.ChoiceField(choices=Customer.TIER_CHOICES)
    
    def validate_customer_ids(self, value):
        if not value:
            raise serializers.ValidationError("At least one customer ID required")
        return value