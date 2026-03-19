from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Sum, Count, Avg
from django.utils import timezone
from datetime import timedelta
from .models import Customer
from .serializers import (
    CustomerSerializer, CustomerListSerializer, 
    CustomerCreateUpdateSerializer, CustomerTierUpdateSerializer
)
from apps.core.pagination import StandardResultsSetPagination

class CustomerListCreateView(generics.ListCreateAPIView):
    """
    GET: List all customers with search, filter, pagination
    POST: Create new customer
    
    Search fields: name, phone, email, code
    Filter fields: is_active, city, loyalty_tier, is_blacklisted
    """
    queryset = Customer.objects.all()
    pagination_class = StandardResultsSetPagination
    permission_classes = [IsAuthenticated]
    
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    
    # Filter fields
    filterset_fields = {
        'is_active': ['exact'],
        'is_blacklisted': ['exact'],
        'city': ['exact', 'icontains'],
        'loyalty_tier': ['exact'],
        'created_at': ['gte', 'lte'],
        'last_purchase_date': ['gte', 'lte', 'isnull'],
    }
    
    # Search fields
    search_fields = [
        'name', 'code', 'phone', 'email',
        'city', 'gst_number', 'pan_number'
    ]
    
    # Ordering fields
    ordering_fields = [
        'name', 'code', 'created_at', 
        'total_purchases', 'last_purchase_date',
        'loyalty_points'
    ]
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        """Use different serializers for list and create"""
        if self.request.method == 'GET':
            return CustomerListSerializer
        return CustomerCreateUpdateSerializer
    
    def get_queryset(self):
        """Optimize queryset"""
        queryset = super().get_queryset()
        
        # Add performance optimizations
        if self.request.method == 'GET':
            queryset = queryset.select_related('created_by')
        
        return queryset
    
    def list(self, request, *args, **kwargs):
        """Custom list response with metadata"""
        response = super().list(request, *args, **kwargs)
        
        # Add summary statistics
        if 'results' in response.data:
            total_active = Customer.objects.filter(is_active=True).count()
            total_inactive = Customer.objects.filter(is_active=False).count()
            total_blacklisted = Customer.objects.filter(is_blacklisted=True).count()
            
            # Recent signups (last 30 days)
            recent = Customer.objects.filter(
                created_at__gte=timezone.now() - timedelta(days=30)
            ).count()
            
            response.data['summary'] = {
                'total_customers': total_active + total_inactive,
                'active_customers': total_active,
                'inactive_customers': total_inactive,
                'blacklisted_customers': total_blacklisted,
                'recent_signups_30d': recent
            }
        
        return response
    
    def perform_create(self, serializer):
        """Set created_by to current user"""
        serializer.save(created_by=self.request.user)


class CustomerRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve customer details
    PUT/PATCH: Update customer
    DELETE: Soft delete customer (deactivate)
    """
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        """Use different serializer for update operations"""
        if self.request.method in ['PUT', 'PATCH']:
            return CustomerCreateUpdateSerializer
        return CustomerSerializer
    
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
                "message": f"Customer {instance.code} deactivated successfully",
                "id": instance.id,
                "is_active": False
            },
            status=status.HTTP_200_OK
        )


class CustomerStatsView(generics.GenericAPIView):
    """
    GET: Get customer statistics and analytics
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Return customer statistics"""
        total = Customer.objects.count()
        active = Customer.objects.filter(is_active=True).count()
        
        # Tier distribution
        tier_stats = Customer.objects.filter(is_active=True)\
            .values('loyalty_tier')\
            .annotate(
                count=Count('id'),
                total_purchases=Sum('total_purchases'),
                avg_purchase=Avg('total_purchases')
            ).order_by('loyalty_tier')
        
        # Top customers by purchase
        top_customers = Customer.objects.filter(is_active=True)\
            .order_by('-total_purchases')[:10]\
            .values('id', 'name', 'code', 'total_purchases', 'loyalty_tier')
        
        # City-wise distribution
        city_stats = Customer.objects.filter(is_active=True)\
            .values('city')\
            .annotate(count=Count('id'))\
            .order_by('-count')[:10]
        
        # Recent purchases (customers who bought in last 30 days)
        recent_buyers = Customer.objects.filter(
            is_active=True,
            last_purchase_date__gte=timezone.now() - timedelta(days=30)
        ).count()
        
        # Inactive customers (no purchase in 90 days)
        inactive_90d = Customer.objects.filter(
            is_active=True,
            last_purchase_date__lt=timezone.now() - timedelta(days=90)
        ).count()
        
        # Birthday this month
        current_month = timezone.now().month
        birthday_month = Customer.objects.filter(
            is_active=True,
            date_of_birth__month=current_month
        ).count()
        
        return Response({
            'overview': {
                'total_customers': total,
                'active_customers': active,
                'active_percentage': round((active/total*100) if total > 0 else 0, 2),
                'recent_buyers_30d': recent_buyers,
                'inactive_90d': inactive_90d,
                'birthday_this_month': birthday_month
            },
            'tier_distribution': tier_stats,
            'top_customers': top_customers,
            'top_cities': city_stats,
            'lifetime_value': {
                'total_revenue': Customer.objects.aggregate(Sum('total_purchases'))['total_purchases__sum'] or 0,
                'avg_customer_value': Customer.objects.filter(total_purchases__gt=0).aggregate(
                    Avg('total_purchases')
                )['total_purchases__avg'] or 0
            }
        })


class CustomerTierUpdateView(generics.GenericAPIView):
    """
    POST: Manually update customer tiers (Admin only)
    """
    permission_classes = [IsAuthenticated]
    serializer_class = CustomerTierUpdateSerializer
    
    def post(self, request):
        """Update tiers for selected customers"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        customer_ids = serializer.validated_data['customer_ids']
        new_tier = serializer.validated_data['new_tier']
        
        updated = Customer.objects.filter(
            id__in=customer_ids
        ).update(loyalty_tier=new_tier)
        
        return Response({
            'message': f'{updated} customers updated to {new_tier} tier',
            'updated_count': updated,
            'new_tier': new_tier
        })


class CustomerBulkActionView(generics.GenericAPIView):
    """
    POST: Bulk actions on customers (Admin only)
    """
    permission_classes = [IsAuthenticated]
    queryset = Customer.objects.all()
    
    def post(self, request):
        """Perform bulk actions"""
        action = request.data.get('action')
        customer_ids = request.data.get('customer_ids', [])
        
        if not customer_ids:
            return Response(
                {"error": "No customer IDs provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if action == 'deactivate':
            customers = Customer.objects.filter(id__in=customer_ids, is_active=True)
            count = customers.update(is_active=False)
            message = f"{count} customers deactivated"
        
        elif action == 'activate':
            customers = Customer.objects.filter(id__in=customer_ids, is_active=False)
            count = customers.update(is_active=True)
            message = f"{count} customers activated"
        
        elif action == 'blacklist':
            reason = request.data.get('reason', 'Bulk blacklist')
            customers = Customer.objects.filter(id__in=customer_ids)
            count = customers.update(
                is_blacklisted=True,
                blacklist_reason=reason
            )
            message = f"{count} customers blacklisted"
        
        elif action == 'remove_blacklist':
            customers = Customer.objects.filter(id__in=customer_ids, is_blacklisted=True)
            count = customers.update(
                is_blacklisted=False,
                blacklist_reason=''
            )
            message = f"{count} customers removed from blacklist"
        
        else:
            return Response(
                {"error": "Invalid action"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return Response({
            "message": message,
            "action": action,
            "customer_ids": customer_ids,
            "updated_count": count
        })