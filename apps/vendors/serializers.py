from rest_framework import serializers
from django.core.exceptions import ValidationError
import re
from apps.vendors.models import Vendor

class VendorSerializer(serializers.ModelSerializer):
    """
    Vendor serializer for CRUD operations
    """
    
    # Read-only fields
    created_at = serializers.DateTimeField(read_only=True, format="%Y-%m-%d %H:%M")
    updated_at = serializers.DateTimeField(read_only=True, format="%Y-%m-%d %H:%M")
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    
    # Computed fields
    full_address = serializers.CharField(read_only=True)
    is_new = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Vendor
        fields = [
            'id', 'code', 'name', 'contact_person',
            'phone', 'alternate_phone', 'email',
            'address_line1', 'address_line2', 'city', 'state', 'pincode', 'country',
            'gst_number', 'pan_number', 'payment_terms',
            'is_active', 'notes',
            'total_purchases', 'last_purchase_date', 'purchase_count',
            'created_at', 'updated_at', 'created_by', 'created_by_name',
            'full_address', 'is_new'
        ]
        read_only_fields = [
            'id', 'code', 'total_purchases', 'last_purchase_date', 
            'purchase_count', 'created_at', 'updated_at'
        ]
    
    def validate_phone(self, value):
        """Validate phone number"""
        # Remove any non-digit characters
        phone = re.sub(r'\D', '', value)
        if len(phone) < 10 or len(phone) > 15:
            raise serializers.ValidationError("Phone number must be between 10 and 15 digits")
        return value
    
    def validate_gst_number(self, value):
        """Validate GST number format"""
        if value:
            # Remove whitespace and convert to uppercase
            value = value.replace(' ', '').upper()
            
            # Check length
            if len(value) != 15:
                raise serializers.ValidationError("GST number must be exactly 15 characters")
            
            # Basic pattern: 2 digits + 10 chars + 1 digit + 1 check + 1 blank
            pattern = r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}[Z]{1}[0-9A-Z]{1}$'
            if not re.match(pattern, value):
                raise serializers.ValidationError("Invalid GST number format")
        
        return value
    
    def validate_pan_number(self, value):
        """Validate PAN number format"""
        if value:
            value = value.upper()
            # PAN format: 5 letters + 4 numbers + 1 letter
            pattern = r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$'
            if not re.match(pattern, value):
                raise serializers.ValidationError("Invalid PAN number format")
        return value
    
    def validate(self, data):
        """
        Cross-field validation
        """
        # If email is provided, ensure it's valid
        if data.get('email') and '@' not in data['email']:
            raise serializers.ValidationError({"email": "Enter a valid email address"})
        
        return data


class VendorListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for list views (optimized)
    """
    class Meta:
        model = Vendor
        fields = [
            'id', 'code', 'name', 'contact_person',
            'phone', 'email', 'city', 'state',
            'gst_number', 'is_active', 'total_purchases',
            'last_purchase_date', 'created_at'
        ]


class VendorCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for create/update operations
    """
    class Meta:
        model = Vendor
        fields = [
            'name', 'contact_person', 'phone', 'alternate_phone', 'email',
            'address_line1', 'address_line2', 'city', 'state', 'pincode', 'country',
            'gst_number', 'pan_number', 'payment_terms', 'notes', 'is_active'
        ]
    
    def create(self, validated_data):
        """Set created_by to current user"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['created_by'] = request.user
        return super().create(validated_data)