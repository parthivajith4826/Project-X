from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone
from django.db import models
from apps.metals.models import Metal, MetalRate
from apps.gst.models import GSTRate
from apps.products.models import JewelleryDesign
from apps.pricing.models import MakingChargeRule, WastageRule, PriceHistory
import logging

logger = logging.getLogger(__name__)

class PricingEngine:
    """
    Core pricing engine for jewellery price calculation
    
    Formula:
    Metal Value = Net Weight × Metal Rate
    Wastage Amount = Metal Value × (Wastage% / 100)
    Making Charge = Based on rule (per gram/fixed/percentage)
    Subtotal = Metal Value + Wastage + Making Charge
    GST = Subtotal × (GST% / 100)
    Total = Subtotal + GST
    """
    
    def calculate_price(self, design_id=None, metal_id=None, purity=None,
                       gross_weight=None, net_weight=None,
                       metal_rate_override=None,
                       making_charge_override=None,
                       wastage_percentage_override=None,
                       gst_rate_id=None,
                       is_accessory=False,
                       fixed_price=None,
                       date=None):
        """
        Calculate final price with full breakup
        
        Args:
            design_id: ID of jewellery design (optional)
            metal_id: ID of metal (required if no design_id)
            purity: Purity like '22K', '24K' (required if no design_id)
            gross_weight: Total weight including wastage
            net_weight: Actual gold weight after wastage
            metal_rate_override: Override metal rate (optional)
            making_charge_override: Override making charge (optional)
            wastage_percentage_override: Override wastage % (optional)
            gst_rate_id: Specific GST rate to use (optional)
            is_accessory: Whether this is an accessory
            fixed_price: Fixed price for accessories
            date: Date for rate lookup (default: today)
        
        Returns:
            dict: Complete price breakup
        """
        
        if date is None:
            date = timezone.now().date()
        
        # For accessories, simple calculation
        if is_accessory:
            return self._calculate_accessory_price(
                fixed_price, gst_rate_id, date
            )
        
        # Validate inputs
        if not net_weight or not gross_weight:
            raise ValueError("Net weight and gross weight are required")
        
        if net_weight > gross_weight:
            raise ValueError("Net weight cannot exceed gross weight")
        
        # Get design details if provided
        design = None
        jewellery_type = None
        
        if design_id:
            try:
                design = JewelleryDesign.objects.select_related(
                    'jewellery_type'
                ).get(id=design_id, is_active=True)
                
                metal_id = design.metal_id
                purity = design.purity
                jewellery_type = design.jewellery_type
                
            except JewelleryDesign.DoesNotExist:
                raise ValueError(f"Design {design_id} not found")
        
        # Get metal
        if not metal_id:
            raise ValueError("Metal ID is required")
        
        try:
            metal = Metal.objects.get(id=metal_id, is_active=True)
        except Metal.DoesNotExist:
            raise ValueError(f"Metal {metal_id} not found")
        
        # Get metal rate
        if metal_rate_override is not None:
            metal_rate = Decimal(str(metal_rate_override))
            latest_rate = None
        else:
            latest_rate = MetalRate.objects.filter(
                metal_id=metal_id,
                effective_date__date__lte=date
            ).order_by('-effective_date').first()
            
            if not latest_rate:
                raise ValueError(f"No metal rate found for metal {metal_id}")
            
            metal_rate = latest_rate.rate
        
        # Calculate metal value
        metal_value = net_weight * metal_rate
        
        # Calculate wastage
        if wastage_percentage_override is not None:
            wastage_percentage = Decimal(str(wastage_percentage_override))
        else:
            wastage_percentage = self._get_wastage_percentage(
                jewellery_type, purity
            )
        
        wastage_amount = metal_value * (wastage_percentage / Decimal('100'))
        
        # Calculate making charge
        if making_charge_override is not None:
            making_charge_amount = Decimal(str(making_charge_override))
            making_charge_type = "OVERRIDE"
            making_charge_rate = making_charge_amount
        else:
            making_charge_amount, making_charge_type, making_charge_rate = \
                self._calculate_making_charge(
                    jewellery_type=jewellery_type,
                    metal=metal,
                    net_weight=net_weight,
                    metal_value=metal_value,
                    date=date
                )
        
        # Calculate subtotal
        subtotal = metal_value + wastage_amount + making_charge_amount
        
        # Calculate GST
        gst = self._calculate_gst(
            subtotal=subtotal,
            gst_rate_id=gst_rate_id,
            date=date
        )
        
        # Final total
        total = subtotal + gst['amount']
        
        # Build breakup
        breakup = {
            'input_summary': {
                'design_name': design.name if design else 'Custom',
                'jewellery_type': jewellery_type.name if jewellery_type else 'Unknown',
                'metal_name': metal.name,
                'purity': purity or metal.purity,
                'gross_weight': float(gross_weight),
                'net_weight': float(net_weight),
                'wastage_weight': float(gross_weight - net_weight),
            },
            'metal': {
                'rate': float(metal_rate),
                'value': float(metal_value.quantize(Decimal('0.01'), ROUND_HALF_UP)),
            },
            'wastage': {
                'percentage': float(wastage_percentage),
                'amount': float(wastage_amount.quantize(Decimal('0.01'), ROUND_HALF_UP)),
            },
            'making_charge': {
                'type': making_charge_type,
                'rate': float(making_charge_rate) if making_charge_rate else 0,
                'amount': float(making_charge_amount.quantize(Decimal('0.01'), ROUND_HALF_UP)),
            },
            'subtotal': float(subtotal.quantize(Decimal('0.01'), ROUND_HALF_UP)),
            'gst': {
                'percentage': float(gst['percentage']),
                'cgst': float(gst.get('cgst', 0)),
                'sgst': float(gst.get('sgst', 0)),
                'igst': float(gst.get('igst', 0)),
                'amount': float(gst['amount'].quantize(Decimal('0.01'), ROUND_HALF_UP)),
            },
            'total': float(total.quantize(Decimal('0.01'), ROUND_HALF_UP)),
            'breakup_detail': {
                'Metal Value': f"{float(net_weight):.3f}g × ₹{float(metal_rate):.2f}/g = ₹{float(metal_value):.2f}",
                'Wastage': f"{float(wastage_percentage):.1f}% of metal = ₹{float(wastage_amount):.2f}",
                'Making Charge': f"₹{float(making_charge_amount):.2f}",
                'Subtotal': f"₹{float(subtotal):.2f}",
                'GST': f"{float(gst['percentage']):.1f}% = ₹{float(gst['amount']):.2f}",
                'Total': f"₹{float(total):.2f}"
            }
        }
        
        # Store history
        try:
            PriceHistory.objects.create(
                design_id=design_id,
                metal_rate_id=latest_rate.id if latest_rate else None,
                gst_rate_id=gst.get('rate_id'),
                input_params={
                    'design_id': design_id,
                    'metal_id': metal_id,
                    'purity': purity,
                    'gross_weight': str(gross_weight),
                    'net_weight': str(net_weight),
                },
                calculation_breakup=breakup,
                final_price=total
            )
        except Exception as e:
            logger.error(f"Failed to store price history: {e}")
        
        return breakup
    
    def _calculate_accessory_price(self, fixed_price, gst_rate_id, date):
        """Calculate price for accessories"""
        if fixed_price is None:
            raise ValueError("Fixed price required for accessories")
        
        fixed_price = Decimal(str(fixed_price))
        
        # Calculate GST
        gst = self._calculate_gst(
            subtotal=fixed_price,
            gst_rate_id=gst_rate_id,
            date=date
        )
        
        total = fixed_price + gst['amount']
        
        breakup = {
            'input_summary': {
                'type': 'Accessory',
            },
            'fixed_price': float(fixed_price.quantize(Decimal('0.01'), ROUND_HALF_UP)),
            'gst': {
                'percentage': float(gst['percentage']),
                'amount': float(gst['amount'].quantize(Decimal('0.01'), ROUND_HALF_UP)),
            },
            'total': float(total.quantize(Decimal('0.01'), ROUND_HALF_UP)),
            'breakup_detail': {
                'Base Price': f"₹{float(fixed_price):.2f}",
                'GST': f"({float(gst['percentage']):.1f}%) = ₹{float(gst['amount']):.2f}",
                'Total': f"₹{float(total):.2f}"
            }
        }
        
        return breakup
    
    def _get_wastage_percentage(self, jewellery_type, purity):
        """Get wastage percentage for jewellery type and purity"""
        if not jewellery_type:
            return Decimal('5.0')  # Default 5%
        
        try:
            rule = WastageRule.objects.get(
                jewellery_type=jewellery_type,
                metal_purity=purity,
                is_active=True
            )
            return rule.wastage_percentage
        except WastageRule.DoesNotExist:
            # Try to find any rule for this jewellery type
            try:
                rule = WastageRule.objects.filter(
                    jewellery_type=jewellery_type,
                    is_active=True
                ).first()
                if rule:
                    return rule.wastage_percentage
            except:
                pass
            return Decimal('5.0')  # Default 5%
    
    def _calculate_making_charge(self, jewellery_type, metal, net_weight, metal_value, date):
        """Calculate making charge based on rules"""
        
        if not jewellery_type:
            return Decimal('500'), 'DEFAULT', Decimal('500')
        
        try:
            # Get applicable rule - first try with specific metal
            rule = MakingChargeRule.objects.filter(
                jewellery_type=jewellery_type,
                metal=metal,
                effective_from__lte=date,
                is_active=True
            ).filter(
                models.Q(effective_to__isnull=True) | models.Q(effective_to__gte=date)
            ).order_by('-effective_from').first()
            
            if not rule:
                # Try rule without metal specified
                rule = MakingChargeRule.objects.filter(
                    jewellery_type=jewellery_type,
                    metal__isnull=True,
                    effective_from__lte=date,
                    is_active=True
                ).filter(
                    models.Q(effective_to__isnull=True) | models.Q(effective_to__gte=date)
                ).order_by('-effective_from').first()
            
            if not rule:
                return Decimal('500'), 'DEFAULT', Decimal('500')
            
            # Calculate based on rule type
            if rule.charge_type == 'PER_GRAM':
                amount = net_weight * rule.charge_value
            elif rule.charge_type == 'PER_PIECE':
                amount = rule.charge_value
            elif rule.charge_type == 'PERCENTAGE':
                if rule.applicable_on == 'METAL_VALUE':
                    amount = metal_value * (rule.charge_value / Decimal('100'))
                else:
                    amount = net_weight * (rule.charge_value / Decimal('100'))
            else:  # FIXED
                amount = rule.charge_value
            
            # Apply min/max constraints
            if rule.min_charge and amount < rule.min_charge:
                amount = rule.min_charge
            if rule.max_charge and amount > rule.max_charge:
                amount = rule.max_charge
            
            return amount, rule.charge_type, rule.charge_value
            
        except Exception as e:
            logger.error(f"Error calculating making charge: {e}")
            return Decimal('500'), 'DEFAULT', Decimal('500')
    
    def _calculate_gst(self, subtotal, gst_rate_id=None, date=None):
        """Calculate GST on subtotal"""
        if date is None:
            date = timezone.now().date()
        
        # Get GST rate
        if gst_rate_id:
            try:
                gst_rate = GSTRate.objects.get(id=gst_rate_id, is_active=True)
            except GSTRate.DoesNotExist:
                gst_rate = GSTRate.get_applicable_rate(date)
        else:
            gst_rate = GSTRate.get_applicable_rate(date)
        
        if not gst_rate:
            return {
                'percentage': Decimal('0'),
                'amount': Decimal('0'),
                'rate_id': None
            }
        
        # Calculate GST amount
        gst_amount = subtotal * (gst_rate.total_rate / Decimal('100'))
        
        result = {
            'percentage': gst_rate.total_rate,
            'amount': gst_amount,
            'rate_id': gst_rate.id,
        }
        
        # Split for different types
        if gst_rate.gst_type == 'CGST_SGST':
            half = gst_amount / 2
            result['cgst'] = half
            result['sgst'] = half
        elif gst_rate.gst_type == 'IGST':
            result['igst'] = gst_amount
        
        return result


# Create singleton instance
pricing_engine = PricingEngine()


class PricingService:
    """
    High-level pricing service for external use
    """
    
    def __init__(self):
        self.engine = pricing_engine
    
    def calculate_design_price(self, design_id, weight, **kwargs):
        """
        Calculate price for a specific design
        
        Args:
            design_id: ID of the jewellery design
            weight: Weight in grams
            **kwargs: Additional parameters passed to calculate_price
        """
        return self.engine.calculate_price(
            design_id=design_id,
            gross_weight=weight,
            net_weight=weight,
            **kwargs
        )
    
    def calculate_bulk(self, items):
        """
        Calculate prices for multiple items
        
        Args:
            items: List of parameter dictionaries for calculate_price
        
        Returns:
            List of results with success/error status
        """
        results = []
        for item in items:
            try:
                result = self.engine.calculate_price(**item)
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
        
        return results