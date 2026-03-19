from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from .models import GSTRate
from .serializers import GSTRateSerializer, GSTApplicableSerializer

class GSTRateListCreateView(generics.ListCreateAPIView):
    """
    GET: List all GST rates
    POST: Create new GST rate (Admin only)
    """
    queryset = GSTRate.objects.all()
    serializer_class = GSTRateSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    
    filterset_fields = {
        'is_active': ['exact'],
        'gst_type': ['exact'],
        'total_rate': ['exact', 'gte', 'lte'],
    }
    
    search_fields = ['name', 'hsn_code', 'sac_code']
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [IsAuthenticated()]


class GSTRateRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve GST rate details
    PUT/PATCH: Update GST rate (Admin only)
    DELETE: Deactivate GST rate (Admin only)
    """
    queryset = GSTRate.objects.all()
    serializer_class = GSTRateSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdminUser()]
        return [IsAuthenticated()]
    
    def perform_destroy(self, instance):
        """Soft delete - just deactivate"""
        instance.is_active = False
        instance.save()


class GSTActiveRateView(generics.GenericAPIView):
    """
    GET: Get currently active GST rate
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        rate = GSTRate.get_applicable_rate()
        
        if not rate:
            return Response(
                {"error": "No active GST rate found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = GSTRateSerializer(rate)
        return Response(serializer.data)


class GSTApplicableView(generics.GenericAPIView):
    """
    POST: Get applicable GST rate for specific date/HSN/SAC
    """
    serializer_class = GSTApplicableSerializer
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        date = serializer.validated_data.get('date', timezone.now().date())
        hsn_code = serializer.validated_data.get('hsn_code')
        sac_code = serializer.validated_data.get('sac_code')
        
        rate = GSTRate.get_for_hnsc_sac(
            hsn_code=hsn_code,
            sac_code=sac_code,
            date=date
        )
        
        if not rate:
            # Fallback to standard rate
            rate = GSTRate.get_applicable_rate(date)
        
        if not rate:
            return Response(
                {"error": "No GST rate found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = GSTRateSerializer(rate)
        return Response(serializer.data)


class GSTHistoryView(generics.GenericAPIView):
    """
    GET: Get GST rate history
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        rates = GSTRate.objects.all().order_by('-effective_from')
        
        # Filter by date if provided
        date = request.query_params.get('date')
        if date:
            rates = rates.filter(effective_from__lte=date).filter(
                models.Q(effective_to__isnull=True) | models.Q(effective_to__gte=date)
            )
        
        serializer = GSTRateSerializer(rates, many=True)
        return Response(serializer.data)