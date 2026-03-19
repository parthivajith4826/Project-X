from rest_framework import serializers
from django.core.validators import RegexValidator
from .models import Smith
from apps.users.serializers import BranchSerializer
import re

class SmithSerializer(serializers.ModelSerializer):
    """
    Comprehensive Smith serializer for CRUD operations
    """
    
    # Nested representations
    assigned_branch_detail = BranchSerializer(source='assigned_branch', read_only=True)
    
    # Read-only fields
    code = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True, format="%Y-%m-%d %H:%M")
    updated_at = serializers.DateTimeField(read_only=True, format="%Y-%m-%d %H:%M")
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    verified_by_name = serializers.CharField(source='verified_by.full_name', read_only=True)
    
    # Computed fields
    full_address = serializers.CharField(read_only=True)
    efficiency_rating = serializers.FloatField(read_only=True)
    workload_percentage = serializers.FloatField(read_only=True)
    experience_level_text = serializers.CharField(read_only=True)
    can_accept_work = serializers.BooleanField(read_only=True)
    specializations_list = serializers.ListField(read_only=True)
    
    # Display values for choices
    specialization_display = serializers.CharField(source='get_specialization_display', read_only=True)
    skill_level_display = serializers.CharField(source='get_skill_level_display', read_only=True)
    employment_type_display = serializers.CharField(source='get_employment_type_display', read_only=True)
    making_charge_type_display = serializers.CharField(source='get_making_charge_type_display', read_only=True)
    
    class Meta:
        model = Smith
        fields = [
            # Identification
            'id', 'code', 'name', 'photo',
            
            # Professional
            'specialization', 'specialization_display',
            'secondary_specializations', 'specializations_list',
            'skill_level', 'skill_level_display',
            'employment_type', 'employment_type_display',
            'joining_date', 'experience_years', 'experience_level_text',
            
            # Contact
            'phone', 'alternate_phone', 'email',
            
            # Address
            'address_line1', 'address_line2', 'city', 'state', 'pincode', 'country',
            'full_address',
            
            # Branch
            'assigned_branch', 'assigned_branch_detail',
            
            # Compensation
            'making_charge_type', 'making_charge_type_display',
            'making_charge_value', 'monthly_salary',
            
            # Performance
            'total_work_orders', 'completed_orders', 'rejected_orders',
            'in_progress_orders', 'avg_completion_days',
            'total_gold_processed', 'last_work_date',
            'efficiency_rating',
            
            # Workload
            'current_workload', 'max_workload', 'workload_percentage',
            'can_accept_work',
            
            # Status
            'is_active', 'is_available', 'availability_reason',
            
            # Documents
            'id_proof_type', 'id_proof_number',
            'address_proof_type', 'address_proof_number',
            'verification_status', 'verification_date', 'verified_by', 'verified_by_name',
            
            # Notes
            'notes', 'skills_notes',
            
            # Metadata
            'created_at', 'updated_at', 'created_by', 'created_by_name'
        ]
        read_only_fields = [
            'total_work_orders', 'completed_orders', 'rejected_orders',
            'in_progress_orders', 'avg_completion_days',
            'total_gold_processed', 'last_work_date',
            'current_workload', 'created_at', 'updated_at'
        ]

    def validate_phone(self, value):
        """Validate phone number"""
        # Remove any non-digit characters except +
        phone = re.sub(r'[^\d+]', '', value)
        if len(phone) < 10 or len(phone) > 15:
            raise serializers.ValidationError("Phone number must be between 10 and 15 digits")
        return value

    def validate_experience_years(self, value):
        """Validate experience years"""
        if value < 0:
            raise serializers.ValidationError("Experience years cannot be negative")
        if value > 70:
            raise serializers.ValidationError("Please enter valid experience years")
        return value

    def validate_making_charge_value(self, value):
        """Validate making charge value based on type"""
        if value < 0:
            raise serializers.ValidationError("Making charge value cannot be negative")
        return value

    def validate_secondary_specializations(self, value):
        """Validate secondary specializations"""
        if value:
            # Check if primary specialization is in secondary
            primary = self.initial_data.get('specialization')
            if primary and primary in value:
                raise serializers.ValidationError("Secondary specializations cannot include primary specialization")
            
            # Check for duplicates
            if len(value) != len(set(value)):
                raise serializers.ValidationError("Duplicate specializations found")
        
        return value

    def validate(self, data):
        """Cross-field validation"""
        # If not available, reason required
        if not data.get('is_available', True) and not data.get('availability_reason'):
            raise serializers.ValidationError({
                "availability_reason": "Reason required when smith is not available"
            })
        
        # If verified, verification details required
        if data.get('verification_status') and not data.get('verification_date'):
            raise serializers.ValidationError({
                "verification_date": "Verification date required when verified"
            })
        
        return data


class SmithListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for list views (optimized for performance)
    """
    branch_name = serializers.CharField(source='assigned_branch.name', read_only=True)
    specialization_display = serializers.CharField(source='get_specialization_display', read_only=True)
    
    class Meta:
        model = Smith
        fields = [
            'id', 'code', 'name', 'specialization', 'specialization_display',
            'skill_level', 'phone', 'assigned_branch', 'branch_name',
            'current_workload', 'max_workload', 'is_active', 'is_available',
            'efficiency_rating', 'last_work_date'
        ]


class SmithCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for create/update operations
    """
    class Meta:
        model = Smith
        fields = [
            'name', 'specialization', 'secondary_specializations', 'skill_level',
            'employment_type', 'joining_date', 'experience_years',
            'phone', 'alternate_phone', 'email',
            'address_line1', 'address_line2', 'city', 'state', 'pincode', 'country',
            'assigned_branch',
            'making_charge_type', 'making_charge_value', 'monthly_salary',
            'max_workload',
            'is_active', 'is_available', 'availability_reason',
            'id_proof_type', 'id_proof_number',
            'address_proof_type', 'address_proof_number',
            'verification_status', 'verification_date', 'verified_by',
            'notes', 'skills_notes'
        ]
    
    def create(self, validated_data):
        """Set created_by to current user"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['created_by'] = request.user
        return super().create(validated_data)


class SmithPerformanceSerializer(serializers.ModelSerializer):
    """
    Serializer for performance metrics
    """
    class Meta:
        model = Smith
        fields = [
            'id', 'code', 'name',
            'total_work_orders', 'completed_orders', 'rejected_orders',
            'in_progress_orders', 'avg_completion_days',
            'total_gold_processed', 'last_work_date',
            'efficiency_rating', 'workload_percentage'
        ]


class SmithBulkActionSerializer(serializers.Serializer):
    """
    Serializer for bulk actions
    """
    action = serializers.ChoiceField(choices=[
        'activate', 'deactivate', 'make_available', 'make_unavailable',
        'assign_branch', 'update_skill_level'
    ])
    smith_ids = serializers.ListField(child=serializers.IntegerField())
    
    # Optional fields for specific actions
    branch_id = serializers.IntegerField(required=False)
    skill_level = serializers.ChoiceField(required=False, choices=Smith.SKILL_LEVEL_CHOICES)
    availability_reason = serializers.CharField(required=False, allow_blank=True)
    
    def validate_smith_ids(self, value):
        if not value:
            raise serializers.ValidationError("At least one smith ID required")
        return value
    
    def validate(self, data):
        action = data.get('action')
        
        if action == 'assign_branch' and not data.get('branch_id'):
            raise serializers.ValidationError({"branch_id": "Branch ID required for assign_branch action"})
        
        if action == 'update_skill_level' and not data.get('skill_level'):
            raise serializers.ValidationError({"skill_level": "Skill level required for update_skill_level action"})
        
        if action == 'make_unavailable' and not data.get('availability_reason'):
            raise serializers.ValidationError({"availability_reason": "Reason required when making unavailable"})
        
        return data 