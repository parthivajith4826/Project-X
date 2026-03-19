from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.decorators import action
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count
from django.core.cache import cache
from django.shortcuts import get_object_or_404
from .models import (
    JewelleryType, JewelleryDesign, Accessory, 
    DesignAccessory, DesignCollection
)
from .serializers import (
    JewelleryTypeSerializer, JewelleryTypeListSerializer,
    JewelleryDesignSerializer, JewelleryDesignListSerializer,
    JewelleryDesignCreateUpdateSerializer,
    AccessorySerializer, AccessoryListSerializer,
    DesignAccessorySerializer, SKUGenerationSerializer,
    DesignDuplicateSerializer, DesignBulkStatusSerializer,
    DesignCollectionSerializer, DesignCollectionDetailSerializer
)
from apps.core.pagination import StandardResultsSetPagination


# ====================================================================
# JEWELLERY TYPE VIEWS
# ====================================================================

class JewelleryTypeListCreateView(generics.ListCreateAPIView):
    """
    GET: List all jewellery types
    POST: Create new jewellery type (Admin only)
    """
    queryset = JewelleryType.objects.all()
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    
    filterset_fields = {
        'is_active': ['exact'],
    }
    
    search_fields = ['name', 'code', 'description']
    ordering_fields = ['name', 'display_order', 'created_at']
    ordering = ['display_order', 'name']
    
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return JewelleryTypeListSerializer
        return JewelleryTypeSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [IsAuthenticated()]


class JewelleryTypeRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve jewellery type details
    PUT/PATCH: Update jewellery type (Admin only)
    DELETE: Soft delete (deactivate) (Admin only)
    """
    queryset = JewelleryType.objects.all()
    serializer_class = JewelleryTypeSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdminUser()]
        return [IsAuthenticated()]
    
    def perform_destroy(self, instance):
        """Soft delete - just deactivate"""
        instance.is_active = False
        instance.save()


class JewelleryTypeActiveListView(generics.ListAPIView):
    """
    GET: List only active jewellery types (for dropdowns)
    """
    serializer_class = JewelleryTypeListSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return JewelleryType.objects.filter(is_active=True).order_by('display_order', 'name')


# ====================================================================
# JEWELLERY DESIGN VIEWS
# ====================================================================

class JewelleryDesignListCreateView(generics.ListCreateAPIView):
    """
    GET: List all jewellery designs with advanced filtering
    POST: Create new jewellery design (Admin only)
    """
    queryset = JewelleryDesign.objects.select_related(
        'jewellery_type', 'metal', 'created_by'
    ).prefetch_related('designaccessory_set__accessory').all()
    
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    
    # Advanced filtering
    filterset_fields = {
        'jewellery_type': ['exact'],
        'metal': ['exact'],
        'is_active': ['exact'],
        'is_featured': ['exact'],
        'has_stones': ['exact'],
        'weight': ['gte', 'lte'],
        'created_at': ['gte', 'lte'],
    }
    
    # Search fields
    search_fields = [
        'name', 'design_code', 'description',
        'short_description', 'tags', 'hallmark_number'
    ]
    
    # Ordering fields
    ordering_fields = [
        'name', 'design_code', 'weight', 'created_at',
        'jewellery_type', 'metal'
    ]
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return JewelleryDesignListSerializer
        return JewelleryDesignCreateUpdateSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [IsAuthenticated()]
    
    def list(self, request, *args, **kwargs):
        """Custom list response with metadata"""
        response = super().list(request, *args, **kwargs)
        
        # Add summary statistics
        if 'results' in response.data:
            total = JewelleryDesign.objects.count()
            active = JewelleryDesign.objects.filter(is_active=True).count()
            
            # Count by type
            type_counts = JewelleryDesign.objects.values('jewellery_type__name').annotate(
                count=Count('id')
            ).order_by('-count')[:5]
            
            response.data['summary'] = {
                'total_designs': total,
                'active_designs': active,
                'inactive_designs': total - active,
                'top_types': type_counts
            }
        
        return response
    
    def perform_create(self, serializer):
        """Set created_by to current user"""
        serializer.save(created_by=self.request.user)


class JewelleryDesignRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve design details with full information
    PUT/PATCH: Update design (Admin only)
    DELETE: Soft delete (deactivate) (Admin only)
    """
    queryset = JewelleryDesign.objects.select_related(
        'jewellery_type', 'metal', 'created_by', 'parent_design'
    ).prefetch_related(
        'designaccessory_set__accessory', 'variants'
    )
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return JewelleryDesignCreateUpdateSerializer
        return JewelleryDesignSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdminUser()]
        return [IsAuthenticated()]
    
    def perform_destroy(self, instance):
        """Soft delete"""
        instance.is_active = False
        instance.save()
    
    @action(detail=True, methods=['post'])
    def add_accessory(self, request, pk=None):
        """Add accessory to design"""
        design = self.get_object()
        accessory_id = request.data.get('accessory_id')
        quantity = request.data.get('quantity', 1)
        
        if not accessory_id:
            return Response(
                {"error": "accessory_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            accessory = Accessory.objects.get(id=accessory_id, is_active=True)
        except Accessory.DoesNotExist:
            return Response(
                {"error": "Accessory not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create or update relationship
        da, created = DesignAccessory.objects.get_or_create(
            design=design,
            accessory=accessory,
            defaults={'quantity': quantity}
        )
        
        if not created:
            da.quantity = quantity
            da.save()
        
        serializer = JewelleryDesignSerializer(design)
        return Response(serializer.data)
    
    @action(detail=True, methods=['delete'])
    def remove_accessory(self, request, pk=None):
        """Remove accessory from design"""
        design = self.get_object()
        accessory_id = request.data.get('accessory_id')
        
        if not accessory_id:
            return Response(
                {"error": "accessory_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        deleted = DesignAccessory.objects.filter(
            design=design,
            accessory_id=accessory_id
        ).delete()
        
        if deleted[0] > 0:
            serializer = JewelleryDesignSerializer(design)
            return Response(serializer.data)
        else:
            return Response(
                {"error": "Accessory not found on this design"},
                status=status.HTTP_404_NOT_FOUND
            )


class SKUGenerateView(generics.GenericAPIView):
    """
    POST: Generate next available SKU(s) for a type-metal combination
    """
    serializer_class = SKUGenerationSerializer
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        jewellery_type = serializer.validated_data['_jewellery_type']
        metal = serializer.validated_data['_metal']
        count = serializer.validated_data['count']
        
        # Generate SKUs
        skus = []
        for i in range(count):
            # Create temporary design to generate SKU
            temp_design = JewelleryDesign(
                jewellery_type=jewellery_type,
                metal=metal,
                name="TEMP",
                weight=1,
                purity="22K"
            )
            skus.append(temp_design.generate_sku())
        
        return Response({
            'jewellery_type': jewellery_type.code,
            'metal': metal.code,
            'generated_skus': skus,
            'count': len(skus)
        })


class DesignDuplicateView(generics.GenericAPIView):
    """
    POST: Duplicate an existing design
    """
    serializer_class = DesignDuplicateSerializer
    permission_classes = [IsAdminUser]
    queryset = JewelleryDesign.objects.all()
    
    def post(self, request, pk):
        original = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Create duplicate
        duplicate = JewelleryDesign(
            name=serializer.validated_data.get('new_name', f"{original.name} (Copy)"),
            jewellery_type=original.jewellery_type,
            metal=original.metal,
            weight=original.weight,
            purity=original.purity,
            making_charge_type=original.making_charge_type,
            making_charge_value=original.making_charge_value,
            wastage_percent=original.wastage_percent,
            has_stones=original.has_stones,
            stone_weight=original.stone_weight,
            stone_type=original.stone_type,
            short_description=original.short_description,
            description=original.description,
            created_by=request.user
        )
        
        # Save to generate SKU
        duplicate.save()
        
        # Copy accessories if requested
        if serializer.validated_data.get('include_accessories', True):
            for da in original.designaccessory_set.all():
                DesignAccessory.objects.create(
                    design=duplicate,
                    accessory=da.accessory,
                    quantity=da.quantity
                )
        
        # Copy images if requested
        if serializer.validated_data.get('copy_images', True) and original.primary_image:
            # This is simplified - in production you'd copy the actual file
            duplicate.primary_image = original.primary_image
            duplicate.additional_images = original.additional_images
            duplicate.save()
        
        response_serializer = JewelleryDesignSerializer(duplicate)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class DesignBulkStatusUpdateView(generics.GenericAPIView):
    """
    POST: Bulk activate/deactivate designs
    """
    serializer_class = DesignBulkStatusSerializer
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        design_ids = serializer.validated_data['design_ids']
        is_active = serializer.validated_data['is_active']
        
        updated = JewelleryDesign.objects.filter(
            id__in=design_ids
        ).update(is_active=is_active)
        
        return Response({
            'message': f'Updated {updated} designs',
            'updated_count': updated,
            'is_active': is_active
        })


# ====================================================================
# ACCESSORY VIEWS
# ====================================================================

class AccessoryListCreateView(generics.ListCreateAPIView):
    """
    GET: List all accessories
    POST: Create new accessory (Admin only)
    """
    queryset = Accessory.objects.all()
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    
    filterset_fields = {
        'accessory_type': ['exact'],
        'is_active': ['exact'],
    }
    
    search_fields = ['name', 'code', 'description']
    
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return AccessoryListSerializer
        return AccessorySerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [IsAuthenticated()]


class AccessoryRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve accessory details
    PUT/PATCH: Update accessory (Admin only)
    DELETE: Delete accessory (Admin only)
    """
    queryset = Accessory.objects.all()
    serializer_class = AccessorySerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdminUser()]
        return [IsAuthenticated()]


# ====================================================================
# DESIGN COLLECTION VIEWS
# ====================================================================

class DesignCollectionListCreateView(generics.ListCreateAPIView):
    """
    GET: List all collections
    POST: Create new collection (Admin only)
    """
    queryset = DesignCollection.objects.all()
    serializer_class = DesignCollectionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [IsAuthenticated()]


class DesignCollectionDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Get collection details with designs
    PUT/PATCH: Update collection
    DELETE: Delete collection
    """
    queryset = DesignCollection.objects.all()
    serializer_class = DesignCollectionDetailSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdminUser()]
        return [IsAuthenticated()]
    
    @action(detail=True, methods=['post'])
    def add_designs(self, request, pk=None):
        """Add designs to collection"""
        collection = self.get_object()
        design_ids = request.data.get('design_ids', [])
        
        if not design_ids:
            return Response(
                {"error": "design_ids required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        designs = JewelleryDesign.objects.filter(id__in=design_ids)
        collection.designs.add(*designs)
        
        serializer = self.get_serializer(collection)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def remove_designs(self, request, pk=None):
        """Remove designs from collection"""
        collection = self.get_object()
        design_ids = request.data.get('design_ids', [])
        
        if not design_ids:
            return Response(
                {"error": "design_ids required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        collection.designs.remove(*design_ids)
        
        serializer = self.get_serializer(collection)
        return Response(serializer.data)
    
    
    
    # ====================================================================
# ADD THESE NEW VIEWS at the end of the file
# ====================================================================

class AddAccessoryToDesignView(generics.GenericAPIView):
    """
    POST: Add accessory to design
    """
    permission_classes = [IsAdminUser]
    queryset = JewelleryDesign.objects.all()
    
    def post(self, request, pk):
        design = get_object_or_404(JewelleryDesign, pk=pk)
        
        accessory_id = request.data.get('accessory_id')
        quantity = request.data.get('quantity', 1)
        
        if not accessory_id:
            return Response(
                {"error": "accessory_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            accessory = Accessory.objects.get(id=accessory_id, is_active=True)
        except Accessory.DoesNotExist:
            return Response(
                {"error": "Accessory not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create or update relationship
        da, created = DesignAccessory.objects.get_or_create(
            design=design,
            accessory=accessory,
            defaults={'quantity': quantity}
        )
        
        if not created:
            da.quantity = quantity
            da.save()
        
        serializer = JewelleryDesignSerializer(design)
        return Response(serializer.data)


class RemoveAccessoryFromDesignView(generics.GenericAPIView):
    """
    DELETE: Remove accessory from design
    """
    permission_classes = [IsAdminUser]
    queryset = JewelleryDesign.objects.all()
    
    def delete(self, request, pk):
        design = get_object_or_404(JewelleryDesign, pk=pk)
        
        accessory_id = request.data.get('accessory_id')
        
        if not accessory_id:
            return Response(
                {"error": "accessory_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        deleted = DesignAccessory.objects.filter(
            design=design,
            accessory_id=accessory_id
        ).delete()
        
        if deleted[0] > 0:
            serializer = JewelleryDesignSerializer(design)
            return Response(serializer.data)
        else:
            return Response(
                {"error": "Accessory not found on this design"},
                status=status.HTTP_404_NOT_FOUND
            )


class AddDesignsToCollectionView(generics.GenericAPIView):
    """
    POST: Add designs to collection
    """
    permission_classes = [IsAdminUser]
    queryset = DesignCollection.objects.all()
    
    def post(self, request, pk):
        collection = get_object_or_404(DesignCollection, pk=pk)
        design_ids = request.data.get('design_ids', [])
        
        if not design_ids:
            return Response(
                {"error": "design_ids required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        designs = JewelleryDesign.objects.filter(id__in=design_ids)
        collection.designs.add(*designs)
        
        serializer = DesignCollectionDetailSerializer(collection)
        return Response(serializer.data)


class RemoveDesignsFromCollectionView(generics.GenericAPIView):
    """
    POST: Remove designs from collection
    """
    permission_classes = [IsAdminUser]
    queryset = DesignCollection.objects.all()
    
    def post(self, request, pk):
        collection = get_object_or_404(DesignCollection, pk=pk)
        design_ids = request.data.get('design_ids', [])
        
        if not design_ids:
            return Response(
                {"error": "design_ids required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        collection.designs.remove(*design_ids)
        
        serializer = DesignCollectionDetailSerializer(collection)
        return Response(serializer.data)