from django.shortcuts import render

# Create your views here.
from django.db import models
from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from .models import Vendor
from apps.vendors.serializers import VendorSerializer, VendorListSerializer, VendorCreateUpdateSerializer
from apps.core.pagination import StandardResultsSetPagination

class VendorListCreateView(generics.ListCreateAPIView):
    """
    GET: List all vendors with search, filter, pagination
    POST: Create new vendor (Admin only)
    
    Search fields: name, code, contact_person, phone, email, gst_number
    Filter fields: is_active, city, state
    """
    queryset = Vendor.objects.all()
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    
    # Filter fields
    filterset_fields = {
        'is_active': ['exact'],
        'city': ['exact', 'icontains'],
        'state': ['exact'],
        'created_at': ['gte', 'lte'],
    }
    
    # Search fields
    search_fields = [
        'name', 'code', 'contact_person',
        'phone', 'email', 'gst_number',
        'city', 'state'
    ]
    
    # Ordering fields
    ordering_fields = ['name', 'code', 'created_at', 'total_purchases', 'last_purchase_date']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        """Use different serializers for list and create"""
        if self.request.method == 'GET':
            return VendorListSerializer
        return VendorCreateUpdateSerializer
    
    def get_permissions(self):
        """Different permissions for different methods"""
        if self.request.method == 'POST':
            # Only admins can create vendors
            permission_classes = [IsAdminUser]
        else:
            # Any authenticated user can view
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Optimize queryset with select_related"""
        queryset = Vendor.objects.all()

        if self.request.method == 'GET':
            queryset = queryset.select_related('created_by')
            # optionally:
            # queryset = queryset.prefetch_related('some_m2m')

        return queryset
    
    def list(self, request, *args, **kwargs):
        """Custom list response with metadata"""
        response = super().list(request, *args, **kwargs)
        
        # Add summary statistics
        if 'results' in response.data:
            total_active = Vendor.objects.filter(is_active=True).count()
            total_inactive = Vendor.objects.filter(is_active=False).count()
            
            response.data['summary'] = {
                'total_vendors': total_active + total_inactive,
                'active_vendors': total_active,
                'inactive_vendors': total_inactive
            }
        
        return response
    
    def perform_create(self, serializer):
        """Set created_by to current user"""
        serializer.save(created_by=self.request.user)


class VendorRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve vendor details
    PUT/PATCH: Update vendor (Admin only)
    DELETE: Soft delete vendor (deactivate) (Admin only)
    """
    queryset = Vendor.objects.all()
    serializer_class = VendorSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        """Different permissions for different methods"""
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            permission_classes = [IsAdminUser]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    def get_serializer_class(self):
        """Use different serializer for update operations"""
        if self.request.method in ['PUT', 'PATCH']:
            return VendorCreateUpdateSerializer
        return VendorSerializer
    
    def perform_destroy(self, instance):
        """
        Soft delete - just deactivate instead of actual delete
        """
        instance.is_active = False
        instance.save()
    
    def delete(self, request, *args, **kwargs):
        """
        Override delete to return custom response
        """
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(
            {
                "message": f"Vendor {instance.code} deactivated successfully",
                "id": instance.id,
                "is_active": False
            },
            status=status.HTTP_200_OK
        )


class VendorStatsView(generics.GenericAPIView):
    """
    GET: Get vendor statistics
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Return vendor statistics"""
        total = Vendor.objects.count()
        active = Vendor.objects.filter(is_active=True).count()
        inactive = total - active
        
        # Get top vendors by purchase
        top_vendors = Vendor.objects.filter(is_active=True)\
            .order_by('-total_purchases')[:5]\
            .values('id', 'name', 'total_purchases')
        
        # Recent vendors
        recent = Vendor.objects.order_by('-created_at')[:5]\
            .values('id', 'name', 'code', 'created_at')
        
        # State-wise distribution
        state_stats = Vendor.objects.filter(is_active=True)\
            .values('state')\
            .annotate(count=models.Count('id'))\
            .order_by('-count')
        
        return Response({
            'total_vendors': total,
            'active_vendors': active,
            'inactive_vendors': inactive,
            'active_percentage': round((active/total*100) if total > 0 else 0, 2),
            'top_vendors': top_vendors,
            'recent_vendors': recent,
            'state_distribution': state_stats
        })


class VendorBulkActionView(generics.GenericAPIView):
    """
    POST: Bulk actions on vendors (Admin only)
    """
    permission_classes = [IsAdminUser]
    queryset = Vendor.objects.all()
    
    def post(self, request):
        """Perform bulk actions"""
        action = request.data.get('action')
        vendor_ids = request.data.get('vendor_ids', [])
        
        if not vendor_ids:
            return Response(
                {"error": "No vendor IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if action == 'deactivate':
            vendors = Vendor.objects.filter(id__in=vendor_ids, is_active=True)
            count = vendors.update(is_active=False)
            message = f"{count} vendors deactivated"
        
        elif action == 'activate':
            vendors = Vendor.objects.filter(id__in=vendor_ids, is_active=False)
            count = vendors.update(is_active=True)
            message = f"{count} vendors activated"
        
        elif action == 'delete':
            # Permanent delete - careful!
            if request.user.is_superuser:
                count, _ = Vendor.objects.filter(id__in=vendor_ids).delete()
                message = f"{count} vendors permanently deleted"
            else:
                return Response(
                    {"error": "Only superusers can permanently delete"},
                    status=status.HTTP_403_FORBIDDEN
                )
        
        else:
            return Response(
                {"error": "Invalid action"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return Response({
            "message": message,
            "action": action,
            "vendor_ids": vendor_ids
        })