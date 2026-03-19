from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from apps.metals.models import Metal
from apps.products.models import JewelleryType

class MakingChargeRule(models.Model):
    """
    Rules for calculating making charges
    """
    
    CHARGE_TYPE_CHOICES = [
        ('PER_GRAM', 'Per Gram'),
        ('PER_PIECE', 'Per Piece'),
        ('PERCENTAGE', 'Percentage of Metal Value'),
        ('FIXED', 'Fixed Amount'),
        ('SLAB', 'Slab Based'),
    ]
    
    APPLICABLE_ON_CHOICES = [
        ('METAL_VALUE', 'Metal Value'),
        ('GROSS_WEIGHT', 'Gross Weight'),
        ('NET_WEIGHT', 'Net Weight'),
    ]
    
    name = models.CharField(
        max_length=200,
        help_text="Rule name (e.g., 'Gold Ring Making Charge')"
    )
    
    # Applicability
    jewellery_type = models.ForeignKey(
        JewelleryType,
        on_delete=models.CASCADE,
        related_name='making_charge_rules'
    )
    
    metal = models.ForeignKey(
        Metal,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text="Leave blank for all metals"
    )
    
    min_weight = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Minimum weight for this rule"
    )
    
    max_weight = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Maximum weight for this rule"
    )
    
    # Charge calculation
    charge_type = models.CharField(
        max_length=20,
        choices=CHARGE_TYPE_CHOICES,
        default='PER_GRAM'
    )
    
    applicable_on = models.CharField(
        max_length=20,
        choices=APPLICABLE_ON_CHOICES,
        default='NET_WEIGHT'
    )
    
    charge_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Value based on charge_type"
    )
    
    # Constraints
    min_charge = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Minimum charge (if any)"
    )
    
    max_charge = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Maximum charge (if any)"
    )
    
    # Validity
    effective_from = models.DateField()
    effective_to = models.DateField(
        null=True,
        blank=True
    )
    
    is_active = models.BooleanField(
        default=True,
        db_index=True
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True
    )

    class Meta:
        db_table = 'making_charge_rules'
        indexes = [
            models.Index(fields=['jewellery_type', 'metal']),
            models.Index(fields=['effective_from', 'effective_to']),
        ]
        ordering = ['jewellery_type', 'metal', '-effective_from']

    def __str__(self):
        return f"{self.name} - {self.get_charge_type_display()}: {self.charge_value}"


class WastageRule(models.Model):
    """
    Rules for wastage percentage by jewellery type and purity
    """
    
    jewellery_type = models.ForeignKey(
        JewelleryType,
        on_delete=models.CASCADE,
        related_name='wastage_rules'
    )
    
    metal_purity = models.CharField(
        max_length=20,
        help_text="Purity (22K, 24K, 92.5%)"
    )
    
    wastage_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Standard wastage percentage"
    )
    
    min_wastage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Minimum wastage percentage"
    )
    
    max_wastage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Maximum wastage percentage"
    )
    
    # Complex rules can be defined in JSON
    rule_config = models.JSONField(
        null=True,
        blank=True,
        help_text="Additional configuration for complex wastage rules"
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'wastage_rules'
        unique_together = ['jewellery_type', 'metal_purity']


class PriceHistory(models.Model):
    """
    Track calculated prices for audit
    """
    design_id = models.IntegerField(db_index=True, null=True, blank=True)
    metal_rate_id = models.IntegerField(null=True, blank=True)
    gst_rate_id = models.IntegerField(null=True, blank=True)
    
    input_params = models.JSONField()  # Store all inputs
    calculation_breakup = models.JSONField()  # Store full breakup
    final_price = models.DecimalField(max_digits=15, decimal_places=2)
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True
    )

    class Meta:
        db_table = 'price_history'
        indexes = [
            models.Index(fields=['design_id', '-created_at']),
        ]