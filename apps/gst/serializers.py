from rest_framework import serializers
from .models import GSTRate

class GSTRateSerializer(serializers.ModelSerializer):
    """
    GST rate serializer
    """
    
    class Meta:
        model = GSTRate
        fields = [
            'id', 'name', 'gst_type', 'total_rate',
            'cgst_rate', 'sgst_rate', 'igst_rate',
            'effective_from', 'effective_to', 'is_active',
            'hsn_code', 'sac_code', 'description',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, data):
        """Validate GST rate based on type"""
        gst_type = data.get('gst_type')
        
        # Ensure dates are valid
        if data.get('effective_to') and data['effective_from'] > data['effective_to']:
            raise serializers.ValidationError({
                "effective_to": "Effective to date must be after effective from date"
            })
        
        # Validate based on type
        if gst_type == 'CGST_SGST':
            if not data.get('cgst_rate') or not data.get('sgst_rate'):
                raise serializers.ValidationError(
                    "CGST and SGST rates required for CGST+SGST type"
                )
            if data['cgst_rate'] + data['sgst_rate'] != data['total_rate']:
                raise serializers.ValidationError(
                    "CGST + SGST must equal total rate"
                )
        
        elif gst_type == 'IGST':
            if not data.get('igst_rate'):
                raise serializers.ValidationError("IGST rate required for IGST type")
            if data['igst_rate'] != data['total_rate']:
                raise serializers.ValidationError("IGST rate must equal total rate")
        
        return data


class GSTApplicableSerializer(serializers.Serializer):
    """
    Serializer for applicable GST query
    """
    date = serializers.DateField(required=False)
    hsn_code = serializers.CharField(required=False, allow_blank=True)
    sac_code = serializers.CharField(required=False, allow_blank=True)