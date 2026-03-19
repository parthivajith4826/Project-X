from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count, Sum, Avg, F, ExpressionWrapper, FloatField
from django.db.models.functions import Coalesce
from django.utils import timezone
from datetime import timedelta
from .models import Smith
from .serializers import (
    SmithSerializer, SmithListSerializer, 
    SmithCreateUpdateSerializer, SmithPerformanceSerializer,
    SmithBulkActionSerializer
)
from apps.core.pagination import StandardResultsSetPagination

class SmithListCreateView(generics.ListCreateAPIView):
    """
    GET: List all smiths with search, filter, pagination
    POST: Create new smith (Admin only)
    
    Search fields: name, code, phone, email, specialization
    Filter fields: branch, specialization, skill_level, status, availability
    """
    queryset = Smith.objects.select_related('assigned_branch', 'created_by', 'verified_by').all()
    pagination_class = StandardResultsSetPagination
    
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    
    # Filter fields with lookups - REMOVED efficiency_rating
    filterset_fields = {
        'assigned_branch': ['exact'],
        'specialization': ['exact'],
        'skill_level': ['exact'],
        'employment_type': ['exact'],
        'is_active': ['exact'],
        'is_available': ['exact'],
        'experience_years': ['gte', 'lte'],
        'created_at': ['gte', 'lte'],
        'total_work_orders': ['gte', 'lte'],  # Added
        'completed_orders': ['gte', 'lte'],    # Added
        'rejected_orders': ['gte', 'lte'],     # Added
    }
    
    # Search fields
    search_fields = [
        'name', 'code', 'phone', 'email',
        'specialization', 'city', 'notes'
    ]
    
    # Ordering fields - REMOVED efficiency_rating
    ordering_fields = [
        'name', 'code', 'experience_years', 'created_at',
        'total_work_orders', 'completed_orders', 
        'current_workload', 'avg_completion_days',
        'total_gold_processed'  # Added
    ]
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        """Use different serializers for list and create"""
        if self.request.method == 'GET':
            return SmithListSerializer
        return SmithCreateUpdateSerializer
    
    def get_permissions(self):
        """Different permissions for different methods"""
        if self.request.method == 'POST':
            permission_classes = [IsAdminUser]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    def list(self, request, *args, **kwargs):
        """Custom list response with metadata"""
        response = super().list(request, *args, **kwargs)
        
        # Add summary statistics
        if 'results' in response.data:
            total = Smith.objects.count()
            active = Smith.objects.filter(is_active=True).count()
            available = Smith.objects.filter(is_available=True).count()
            
            # Calculate average efficiency manually (since it's a property)
            smiths = Smith.objects.filter(is_active=True)
            total_efficiency = 0
            count = 0
            for smith in smiths:
                total_efficiency += smith.efficiency_rating
                count += 1
            avg_efficiency = round(total_efficiency / count, 2) if count > 0 else 0
            
            # Count by specialization
            specializations = Smith.objects.values('specialization').annotate(
                count=Count('id')
            ).order_by('-count')[:5]
            
            response.data['summary'] = {
                'total_smiths': total,
                'active_smiths': active,
                'available_smiths': available,
                'avg_efficiency': avg_efficiency,
                'utilization_rate': round((active / total * 100) if total > 0 else 0, 2),
                'top_specializations': specializations
            }
        
        return response
    
    def perform_create(self, serializer):
        """Set created_by to current user"""
        serializer.save(created_by=self.request.user)


class SmithRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve smith details
    PUT/PATCH: Update smith (Admin only)
    DELETE: Soft delete smith (deactivate) (Admin only)
    """
    queryset = Smith.objects.select_related(
        'assigned_branch', 'created_by', 'verified_by'
    ).all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        """Use different serializers for retrieve and update"""
        if self.request.method in ['PUT', 'PATCH']:
            return SmithCreateUpdateSerializer
        return SmithSerializer
    
    def get_permissions(self):
        """Different permissions for different methods"""
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            permission_classes = [IsAdminUser]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    def perform_destroy(self, instance):
        """Soft delete - deactivate instead of actual delete"""
        instance.is_active = False
        instance.is_available = False
        instance.availability_reason = "Deactivated"
        instance.save()
    
    def delete(self, request, *args, **kwargs):
        """Override delete to return custom response"""
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(
            {
                "message": f"Smith {instance.code} deactivated successfully",
                "id": instance.id,
                "is_active": False
            },
            status=status.HTTP_200_OK
        )


class SmithStatsView(generics.GenericAPIView):
    """
    GET: Get smith statistics and analytics
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Return comprehensive smith statistics"""
        
        # Overall stats
        total = Smith.objects.count()
        active = Smith.objects.filter(is_active=True).count()
        available = Smith.objects.filter(is_available=True).count()
        
        # Workload distribution
        workload_stats = Smith.objects.filter(is_active=True).aggregate(
            total_workload=Coalesce(Sum('current_workload'), 0),
            avg_workload=Coalesce(Avg('current_workload'), 0),
            total_capacity=Coalesce(Sum('max_workload'), 0)
        )
        
        # Performance metrics (manually calculate efficiency since it's a property)
        active_smiths = Smith.objects.filter(is_active=True)
        total_efficiency = 0
        total_completed = 0
        total_gold = 0
        total_avg_days = 0
        count_with_completion = 0
        
        for smith in active_smiths:
            total_efficiency += smith.efficiency_rating
            total_completed += smith.completed_orders
            total_gold += smith.total_gold_processed
            if smith.avg_completion_days > 0:
                total_avg_days += smith.avg_completion_days
                count_with_completion += 1
        
        avg_efficiency = round(total_efficiency / active_smiths.count(), 2) if active_smiths.count() > 0 else 0
        avg_completion_days = round(total_avg_days / count_with_completion, 2) if count_with_completion > 0 else 0
        
        # Specialization distribution
        specialization_stats = Smith.objects.filter(is_active=True)\
            .values('specialization')\
            .annotate(
                count=Count('id'),
                total_completed=Coalesce(Sum('completed_orders'), 0)
            ).order_by('-count')
        
        # Add specialization names
        for stat in specialization_stats:
            stat['name'] = dict(Smith.SPECIALIZATION_CHOICES).get(stat['specialization'], stat['specialization'])
        
        # Skill level distribution
        skill_level_stats = Smith.objects.filter(is_active=True)\
            .values('skill_level')\
            .annotate(count=Count('id'))\
            .order_by('skill_level')
        
        # Add skill level names
        for stat in skill_level_stats:
            stat['name'] = dict(Smith.SKILL_LEVEL_CHOICES).get(stat['skill_level'], stat['skill_level'])
        
        # Branch-wise distribution
        branch_stats = Smith.objects.filter(is_active=True)\
            .values('assigned_branch__name', 'assigned_branch_id')\
            .annotate(
                count=Count('id'),
                available=Count('id', filter=Q(is_available=True))
            ).order_by('-count')
        
        # Top performers (by completed orders)
        top_performers = Smith.objects.filter(is_active=True)\
            .order_by('-completed_orders')[:10]\
            .values('id', 'name', 'code', 'completed_orders')
        
        # Add efficiency to top performers manually
        top_performers_list = []
        for performer in top_performers:
            smith = Smith.objects.get(id=performer['id'])
            performer['efficiency_rating'] = smith.efficiency_rating
            top_performers_list.append(performer)
        
        return Response({
            'overview': {
                'total_smiths': total,
                'active_smiths': active,
                'inactive_smiths': total - active,
                'available_smiths': available,
                'unavailable_smiths': active - available,
                'active_percentage': round((active/total*100) if total > 0 else 0, 2),
                'availability_rate': round((available/active*100) if active > 0 else 0, 2),
            },
            'workload': {
                'current_total_workload': workload_stats['total_workload'],
                'average_workload': round(workload_stats['avg_workload'], 2),
                'total_capacity': workload_stats['total_capacity'],
                'capacity_utilization': round(
                    ((workload_stats['total_workload']) / (workload_stats['total_capacity'] or 1)) * 100, 
                    2
                )
            },
            'performance': {
                'average_efficiency': avg_efficiency,
                'total_orders_completed': total_completed,
                'total_gold_processed_kg': round(total_gold / 1000, 3),
                'average_completion_days': avg_completion_days
            },
            'distribution': {
                'by_specialization': specialization_stats,
                'by_skill_level': skill_level_stats,
                'by_branch': branch_stats
            },
            'top_performers': top_performers_list
        })


class SmithPerformanceView(generics.GenericAPIView):
    """
    GET: Get individual smith performance metrics
    """
    permission_classes = [IsAuthenticated]
    serializer_class = SmithPerformanceSerializer
    
    def get(self, request):
        """Get performance metrics for all smiths or specific ones"""
        smith_id = request.query_params.get('smith_id')
        
        if smith_id:
            queryset = Smith.objects.filter(id=smith_id)
        else:
            queryset = Smith.objects.filter(is_active=True)
        
        # Get the data and add computed efficiency
        smiths_data = []
        total_completed = 0
        total_orders = 0
        total_rejected = 0
        total_efficiency = 0
        
        for smith in queryset:
            smiths_data.append({
                'id': smith.id,
                'code': smith.code,
                'name': smith.name,
                'total_work_orders': smith.total_work_orders,
                'completed_orders': smith.completed_orders,
                'rejected_orders': smith.rejected_orders,
                'in_progress_orders': smith.in_progress_orders,
                'avg_completion_days': smith.avg_completion_days,
                'total_gold_processed': smith.total_gold_processed,
                'last_work_date': smith.last_work_date,
                'efficiency_rating': smith.efficiency_rating,
                'workload_percentage': smith.workload_percentage
            })
            
            total_completed += smith.completed_orders
            total_orders += smith.total_work_orders
            total_rejected += smith.rejected_orders
            total_efficiency += smith.efficiency_rating
        
        count = queryset.count()
        
        return Response({
            'summary': {
                'total_smiths': count,
                'total_orders': total_orders,
                'completed_orders': total_completed,
                'rejected_orders': total_rejected,
                'completion_rate': round(
                    ((total_completed) / (total_orders or 1)) * 100, 2
                ),
                'average_efficiency': round(total_efficiency / count, 2) if count > 0 else 0
            },
            'smiths': smiths_data
        })


class SmithSpecializationsView(generics.GenericAPIView):
    """
    GET: Get all available specializations with counts
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Return all specialization choices with counts"""
        specializations = []
        
        for code, name in Smith.SPECIALIZATION_CHOICES:
            # Count smiths with this as primary specialization
            primary_count = Smith.objects.filter(
                specialization=code,
                is_active=True
            ).count()
            
            # Count smiths with this in secondary specializations (JSON field)
            # This is more complex with JSON field, simplified for now
            secondary_count = 0
            all_smiths = Smith.objects.filter(is_active=True)
            for smith in all_smiths:
                if smith.secondary_specializations and code in smith.secondary_specializations:
                    secondary_count += 1
            
            specializations.append({
                'code': code,
                'name': name,
                'primary_smiths': primary_count,
                'secondary_smiths': secondary_count,
                'total_smiths': primary_count + secondary_count
            })
        
        return Response(sorted(specializations, key=lambda x: x['total_smiths'], reverse=True))


class SmithByBranchView(generics.GenericAPIView):
    """
    GET: Get smiths by branch
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, branch_id):
        """Return all smiths in a specific branch"""
        smiths = Smith.objects.filter(
            assigned_branch_id=branch_id,
            is_active=True
        ).select_related('assigned_branch')
        
        # Serialize with computed fields
        smiths_data = []
        for smith in smiths:
            smiths_data.append({
                'id': smith.id,
                'code': smith.code,
                'name': smith.name,
                'specialization': smith.specialization,
                'specialization_display': smith.get_specialization_display(),
                'skill_level': smith.skill_level,
                'phone': str(smith.phone),
                'assigned_branch': smith.assigned_branch_id,
                'branch_name': smith.assigned_branch.name,
                'current_workload': smith.current_workload,
                'max_workload': smith.max_workload,
                'is_available': smith.is_available,
                'efficiency_rating': smith.efficiency_rating,
                'last_work_date': smith.last_work_date
            })
        
        # Branch summary
        summary = {
            'total': len(smiths_data),
            'available': sum(1 for s in smiths_data if s['is_available']),
            'total_workload': sum(s['current_workload'] for s in smiths_data),
            'total_capacity': sum(s['max_workload'] for s in smiths_data),
            'utilization': round(
                (sum(s['current_workload'] for s in smiths_data) / 
                 (sum(s['max_workload'] for s in smiths_data) or 1)) * 100, 2
            )
        }
        
        return Response({
            'branch_id': branch_id,
            'branch_name': smiths[0].assigned_branch.name if smiths else None,
            'summary': summary,
            'smiths': smiths_data
        })


class SmithBulkActionView(generics.GenericAPIView):
    """
    POST: Bulk actions on smiths (Admin only)
    """
    permission_classes = [IsAdminUser]
    serializer_class = SmithBulkActionSerializer
    
    def post(self, request):
        """Perform bulk actions on selected smiths"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        action = serializer.validated_data['action']
        smith_ids = serializer.validated_data['smith_ids']
        
        if action == 'activate':
            updated = Smith.objects.filter(id__in=smith_ids, is_active=False).update(
                is_active=True,
                is_available=True
            )
            message = f"{updated} smiths activated"
        
        elif action == 'deactivate':
            updated = Smith.objects.filter(id__in=smith_ids, is_active=True).update(
                is_active=False,
                is_available=False,
                availability_reason="Bulk deactivation"
            )
            message = f"{updated} smiths deactivated"
        
        elif action == 'make_available':
            updated = Smith.objects.filter(
                id__in=smith_ids, 
                is_active=True,
                is_available=False
            ).update(
                is_available=True,
                availability_reason=""
            )
            message = f"{updated} smiths marked as available"
        
        elif action == 'make_unavailable':
            reason = serializer.validated_data.get('availability_reason', 'Bulk action')
            updated = Smith.objects.filter(
                id__in=smith_ids,
                is_active=True,
                is_available=True
            ).update(
                is_available=False,
                availability_reason=reason
            )
            message = f"{updated} smiths marked as unavailable"
        
        elif action == 'assign_branch':
            branch_id = serializer.validated_data['branch_id']
            updated = Smith.objects.filter(id__in=smith_ids).update(
                assigned_branch_id=branch_id
            )
            message = f"{updated} smiths reassigned to branch {branch_id}"
        
        elif action == 'update_skill_level':
            skill_level = serializer.validated_data['skill_level']
            updated = Smith.objects.filter(id__in=smith_ids).update(
                skill_level=skill_level
            )
            message = f"{updated} smiths updated to {skill_level} skill level"
        
        else:
            return Response(
                {"error": "Invalid action"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return Response({
            "message": message,
            "action": action,
            "smith_ids": smith_ids,
            "updated_count": updated
        })


class SmithAvailabilityCheckView(generics.GenericAPIView):
    """
    GET: Check availability for specific specializations
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Check available smiths for given specialization"""
        specialization = request.query_params.get('specialization')
        branch_id = request.query_params.get('branch_id')
        
        # Start with base queryset
        queryset = Smith.objects.filter(
            is_active=True,
            is_available=True
        )
        
        if specialization:
            # Filter by primary specialization
            primary_match = Q(specialization=specialization)
            
            # Filter by secondary specializations (JSON field contains)
            secondary_match = Q(secondary_specializations__contains=[specialization])
            
            queryset = queryset.filter(primary_match | secondary_match)
        
        if branch_id:
            queryset = queryset.filter(assigned_branch_id=branch_id)
        
        count = queryset.count()
        
        # Calculate available capacity
        total_capacity = 0
        current_load = 0
        for smith in queryset:
            total_capacity += smith.max_workload
            current_load += smith.current_workload
        
        available_capacity = total_capacity - current_load
        
        # Get first 10 smiths with details
        smiths_data = []
        for smith in queryset[:10]:
            smiths_data.append({
                'id': smith.id,
                'name': smith.name,
                'code': smith.code,
                'specialization': smith.get_specialization_display(),
                'current_workload': smith.current_workload,
                'max_workload': smith.max_workload,
                'efficiency_rating': smith.efficiency_rating
            })
        
        return Response({
            'specialization': specialization,
            'branch_id': branch_id,
            'available_smiths': count,
            'available_capacity': available_capacity,
            'total_capacity': total_capacity,
            'current_load': current_load,
            'smiths': smiths_data
        })
        