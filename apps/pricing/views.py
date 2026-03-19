from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.cache import cache
from decimal import Decimal
from .services.pricing_engine import PricingService
from .serializers import (
    PriceCalculationSerializer, 
    BulkPriceCalculationSerializer
)
from apps.products.models import JewelleryDesign

pricing_service = PricingService()

class PriceCalculateView(generics.GenericAPIView):
    """
    POST: Calculate price for jewellery
    """
    serializer_class = PriceCalculationSerializer
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Calculate price using validated data
            result = pricing_service.engine.calculate_price(
                **serializer.validated_data
            )
            
            return Response(result)
            
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {"error": f"Price calculation failed: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class PriceBreakupView(generics.GenericAPIView):
    """
    GET: Get price breakup for a specific design
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, design_id):
        weight = request.query_params.get('weight')
        
        if not weight:
            return Response(
                {"error": "Weight parameter is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            weight = Decimal(str(weight))
        except:
            return Response(
                {"error": "Invalid weight value"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Verify design exists
            design = JewelleryDesign.objects.get(id=design_id, is_active=True)
            
            # Calculate price
            result = pricing_service.engine.calculate_price(
                design_id=design_id,
                gross_weight=weight,
                net_weight=weight
            )
            
            return Response(result)
            
        except JewelleryDesign.DoesNotExist:
            return Response(
                {"error": "Design not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {"error": f"Price calculation failed: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class BulkPriceCalculateView(generics.GenericAPIView):
    """
    POST: Calculate prices for multiple items
    """
    serializer_class = BulkPriceCalculationSerializer
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        items = serializer.validated_data['items']
        results = []
        
        for item in items:
            try:
                result = pricing_service.engine.calculate_price(**item)
                results.append({
                    'success': True,
                    'input': item,
                    'result': result
                })
            except Exception as e:
                results.append({
                    'success': False,
                    'input': item,
                    'error': str(e)
                })
        
        return Response({
            'total_items': len(items),
            'successful': sum(1 for r in results if r['success']),
            'failed': sum(1 for r in results if not r['success']),
            'results': results
        })


class PricingFormulasView(generics.GenericAPIView):
    """
    GET: List available pricing formulas and rules
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from apps.pricing.models import MakingChargeRule, WastageRule
        
        # Get active making charge rules
        making_rules = MakingChargeRule.objects.filter(
            is_active=True
        ).select_related('jewellery_type', 'metal').values(
            'id', 
            'name', 
            'jewellery_type__name', 
            'metal__name',
            'charge_type', 
            'charge_value', 
            'min_charge', 
            'max_charge'
        )[:20]
        
        # Get active wastage rules
        wastage_rules = WastageRule.objects.filter(
            is_active=True
        ).select_related('jewellery_type').values(
            'id', 
            'jewellery_type__name', 
            'metal_purity',
            'wastage_percentage', 
            'min_wastage', 
            'max_wastage'
        )[:20]
        
        return Response({
            'formulas': {
                'metal_value': 'Net Weight × Metal Rate',
                'wastage': 'Metal Value × (Wastage% / 100)',
                'making_charge': 'Based on rule (per gram/fixed/percentage)',
                'subtotal': 'Metal Value + Wastage + Making Charge',
                'gst': 'Subtotal × (GST% / 100)',
                'total': 'Subtotal + GST'
            },
            'making_charge_rules': list(making_rules),
            'wastage_rules': list(wastage_rules)
        })