from django.db import models
from django.core.validators import MinValueValidator
from apps.users.models import User

class Metal(models.Model):
    """
    Metal model for Gold, Silver, Platinum, etc.
    """
    
    METAL_TYPES = [
        ('PRECIOUS', 'Precious Metal'),
        ('BASE', 'Base Metal'),
        ('ALLOY', 'Alloy'),
    ]
    
    # Core fields
    name = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Metal name (Gold, Silver, Platinum)"
    )
    
    code = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        help_text="Metal code (AU, AG, PT)"
    )
    
    metal_type = models.CharField(
        max_length=20,
        choices=METAL_TYPES,
        default='PRECIOUS'
    )
    
    purity = models.CharField(
        max_length=50,
        help_text="Purity description (24K, 22K, 92.5%)"
    )
    
    purity_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Purity percentage (99.9, 91.6, 92.5)"
    )
    
    # Units
    UNIT_CHOICES = [
        ('gram', 'Gram'),
        ('kg', 'Kilogram'),
        ('tola', 'Tola (11.66g)'),
        ('ounce', 'Ounce (31.1g)'),
    ]
    
    unit = models.CharField(
        max_length=20,
        choices=UNIT_CHOICES,
        default='gram'
    )
    
    # Display
    symbol = models.CharField(
        max_length=10,
        help_text="Display symbol (₹, $, €)"
    )
    
    # Status
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Whether this metal is currently in use"
    )
    
    display_order = models.IntegerField(
        default=0,
        help_text="Order for display in dropdowns"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_metals'
    )

    class Meta:
        db_table = 'metals'
        ordering = ['display_order', 'name']
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return f"{self.name} ({self.code}) - {self.purity}"

    @property
    def display_name(self):
        """Display name with purity"""
        return f"{self.name} - {self.purity}"


class MetalRate(models.Model):
    """
    Metal rate history - INSERT ONLY, NEVER UPDATE OR DELETE
    This is the source of truth for all metal prices
    """
    
    SOURCE_CHOICES = [
        ('API', 'Live API'),
        ('MANUAL', 'Manual Entry'),
        ('BULK', 'Bulk Import'),
        ('SYSTEM', 'System Update'),
    ]
    
    metal = models.ForeignKey(
        Metal,
        on_delete=models.PROTECT,
        related_name='rates'
    )
    
    rate = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Rate per unit (in base currency)"
    )
    
    effective_date = models.DateTimeField(
        db_index=True,
        help_text="Date when this rate becomes effective"
    )
    
    source = models.CharField(
        max_length=20,
        choices=SOURCE_CHOICES,
        default='MANUAL'
    )
    
    notes = models.TextField(
        blank=True,
        help_text="Additional notes about this rate"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # API tracking
    api_response = models.JSONField(
        null=True,
        blank=True,
        help_text="Raw API response for audit"
    )

    class Meta:
        db_table = 'metal_rates'
        indexes = [
            models.Index(fields=['metal', '-effective_date']),
            models.Index(fields=['effective_date']),
        ]
        ordering = ['-effective_date']
        # Ensure we don't have duplicate rates for same metal at same time
        unique_together = ['metal', 'effective_date']

    def __str__(self):
        return f"{self.metal.code}: {self.rate} @ {self.effective_date}"

    def save(self, *args, **kwargs):
        """Override save to ensure this is insert-only"""
        if self.pk:
            raise ValueError("MetalRate cannot be updated - create new rate instead")
        
        # Update metal's current rate
        super().save(*args, **kwargs)
        
        # Update the metal's current_rate field
        # metal = self.metal
        # metal.current_rate = self.rate
        # metal.save(update_fields=['current_rate'])


class MetalPriceAlert(models.Model):
    """
    Alerts for metal price thresholds
    """
    metal = models.ForeignKey(Metal, on_delete=models.CASCADE)
    threshold_type = models.CharField(max_length=10, choices=[('ABOVE', 'Above'), ('BELOW', 'Below')])
    threshold_value = models.DecimalField(max_digits=12, decimal_places=2)
    is_active = models.BooleanField(default=True)
    notified_users = models.ManyToManyField(User, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)