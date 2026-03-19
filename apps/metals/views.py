from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta
from .models import Metal, MetalRate
from .serializers import (
    MetalSerializer, MetalListSerializer,
    MetalRateSerializer, MetalRateBulkSerializer
)
from apps.core.pagination import StandardResultsSetPagination

class MetalListCreateView(generics.ListCreateAPIView):
    """
    GET: List all metals
    POST: Create new metal (Admin only)
    """
    queryset = Metal.objects.all()
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    
    filterset_fields = {
        'is_active': ['exact'],
        'metal_type': ['exact'],
        'unit': ['exact'],
    }
    
    search_fields = ['name', 'code', 'purity']
    ordering_fields = ['name', 'code', 'display_order', 'created_at']
    ordering = ['display_order', 'name']
    
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return MetalListSerializer
        return MetalSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [IsAuthenticated()]


class MetalRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve metal details
    PUT/PATCH: Update metal (Admin only)
    DELETE: Soft delete (deactivate) (Admin only)
    """
    queryset = Metal.objects.all()
    serializer_class = MetalSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdminUser()]
        return [IsAuthenticated()]
    
    def perform_destroy(self, instance):
        """Soft delete"""
        instance.is_active = False
        instance.save()


class MetalActiveListView(generics.ListAPIView):
    """
    GET: List only active metals (for dropdowns)
    """
    serializer_class = MetalListSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Metal.objects.filter(is_active=True).order_by('display_order', 'name')


class MetalRateCreateView(generics.CreateAPIView):
    """
    POST: Add new metal rate (INSERT ONLY)
    """
    queryset = MetalRate.objects.all()
    serializer_class = MetalRateSerializer
    permission_classes = [IsAdminUser]
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class MetalRateLatestView(generics.GenericAPIView):
    """
    GET: Get latest rates for all metals or specific metal
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, metal_id=None):
        if metal_id:
            # Latest rate for specific metal
            rate = MetalRate.objects.filter(
                metal_id=metal_id
            ).order_by('-effective_date').first()
            
            if not rate:
                return Response(
                    {"error": "No rate found for this metal"},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            serializer = MetalRateSerializer(rate)
            return Response(serializer.data)
        
        else:
            # Latest rate for all metals
            metals = Metal.objects.filter(is_active=True)
            result = []
            
            for metal in metals:
                rate = MetalRate.objects.filter(
                    metal=metal
                ).order_by('-effective_date').first()
                
                if rate:
                    result.append({
                        'metal_id': metal.id,
                        'metal_name': metal.name,
                        'metal_code': metal.code,
                        'purity': metal.purity,
                        'rate': rate.rate,
                        'effective_date': rate.effective_date,
                        'source': rate.source
                    })
            
            return Response(result)


class MetalRateHistoryView(generics.GenericAPIView):
    """
    GET: Get rate history with date range filtering
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        metal_id = request.query_params.get('metal_id')
        from_date = request.query_params.get('from_date')
        to_date = request.query_params.get('to_date')
        
        queryset = MetalRate.objects.all().order_by('-effective_date')
        
        if metal_id:
            queryset = queryset.filter(metal_id=metal_id)
        
        if from_date:
            queryset = queryset.filter(effective_date__date__gte=from_date)
        
        if to_date:
            queryset = queryset.filter(effective_date__date__lte=to_date)
        
        # Paginate
        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(queryset, request)
        
        serializer = MetalRateSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class MetalRateBulkImportView(generics.GenericAPIView):
    """
    POST: Bulk import metal rates
    """
    serializer_class = MetalRateBulkSerializer
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        rates_data = serializer.validated_data['rates']
        created_rates = []
        errors = []
        
        for rate_data in rates_data:
            try:
                rate = MetalRate.objects.create(
                    **rate_data,
                    created_by=request.user,
                    source='BULK'
                )
                created_rates.append(rate.id)
            except Exception as e:
                errors.append({
                    'data': rate_data,
                    'error': str(e)
                })
        
        return Response({
            'message': f'Successfully imported {len(created_rates)} rates',
            'created_ids': created_rates,
            'errors': errors if errors else None
        })


class MetalRateFreshnessCheckView(generics.GenericAPIView):
    """
    GET: Check if rates need update
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        threshold_hours = int(request.query_params.get('threshold_hours', 24))
        
        cutoff = timezone.now() - timedelta(hours=threshold_hours)
        
        stale_metals = []
        
        for metal in Metal.objects.filter(is_active=True):
            latest_rate = MetalRate.objects.filter(
                metal=metal
            ).order_by('-effective_date').first()
            
            if not latest_rate or latest_rate.created_at < cutoff:
                stale_metals.append({
                    'metal_id': metal.id,
                    'metal_name': metal.name,
                    'metal_code': metal.code,
                    'last_rate': latest_rate.rate if latest_rate else None,
                    'last_update': latest_rate.created_at if latest_rate else None,
                    'hours_since': (
                        (timezone.now() - latest_rate.created_at).total_seconds() / 3600
                        if latest_rate else None
                    )
                })
        
        return Response({
            'check_time': timezone.now(),
            'threshold_hours': threshold_hours,
            'stale_count': len(stale_metals),
            'stale_metals': stale_metals
        })