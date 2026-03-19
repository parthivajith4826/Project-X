from django.db import models

# Create your models here.
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

class GSTRate(models.Model):
    """
    GST rate model with effective date ranges
    """
    
    GST_TYPE_CHOICES = [
        ('CGST_SGST', 'CGST + SGST'),
        ('IGST', 'IGST'),
        ('NIL', 'Nil Rated'),
        ('EXEMPT', 'Exempt'),
    ]
    
    name = models.CharField(
        max_length=100,
        help_text="GST name (Standard, Reduced, Zero)"
    )
    
    gst_type = models.CharField(
        max_length=20,
        choices=GST_TYPE_CHOICES,
        default='CGST_SGST'
    )
    
    # Total GST rate
    total_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Total GST percentage"
    )
    
    # Split for CGST+SGST
    cgst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        null=True,
        blank=True
    )
    
    sgst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        null=True,
        blank=True
    )
    
    igst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        null=True,
        blank=True
    )
    
    # Validity period
    effective_from = models.DateField(
        db_index=True,
        help_text="Date from which this rate is effective"
    )
    
    effective_to = models.DateField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Date until which this rate is effective (null = current)"
    )
    
    is_active = models.BooleanField(
        default=True,
        db_index=True
    )
    
    # Classification
    hsn_code = models.CharField(
        max_length=20,
        blank=True,
        help_text="HSN code for goods (jewellery)"
    )
    
    sac_code = models.CharField(
        max_length=20,
        blank=True,
        help_text="SAC code for services (making charges)"
    )
    
    description = models.TextField(
        blank=True,
        help_text="Detailed description of applicable items"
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
        db_table = 'gst_rates'
        indexes = [
            models.Index(fields=['effective_from', 'effective_to']),
            models.Index(fields=['hsn_code']),
            models.Index(fields=['sac_code']),
        ]
        ordering = ['-effective_from']

    def __str__(self):
        return f"{self.name} - {self.total_rate}% (from {self.effective_from})"

    def clean(self):
        """Validate GST rates"""
        from django.core.exceptions import ValidationError
        
        # For CGST+SGST, both should be provided and sum to total
        if self.gst_type == 'CGST_SGST':
            if self.cgst_rate is None or self.sgst_rate is None:
                raise ValidationError("CGST and SGST rates required for CGST+SGST type")
            if self.cgst_rate + self.sgst_rate != self.total_rate:
                raise ValidationError("CGST + SGST must equal total rate")
        
        # For IGST, only igst_rate should be provided
        elif self.gst_type == 'IGST':
            if self.igst_rate is None:
                raise ValidationError("IGST rate required for IGST type")
            if self.igst_rate != self.total_rate:
                raise ValidationError("IGST rate must equal total rate")

    @classmethod
    def get_applicable_rate(cls, date=None):
        """
        Get applicable GST rate for a given date
        """
        if date is None:
            date = timezone.now().date()
        
        return cls.objects.filter(
            effective_from__lte=date,
            is_active=True
        ).filter(
            models.Q(effective_to__isnull=True) | models.Q(effective_to__gte=date)
        ).order_by('-effective_from').first()

    @classmethod
    def get_for_hnsc_sac(cls, hsn_code=None, sac_code=None, date=None):
        """
        Get applicable GST rate for specific HSN/SAC code
        """
        if date is None:
            date = timezone.now().date()
        
        queryset = cls.objects.filter(
            effective_from__lte=date,
            is_active=True
        ).filter(
            models.Q(effective_to__isnull=True) | models.Q(effective_to__gte=date)
        )
        
        if hsn_code:
            queryset = queryset.filter(hsn_code=hsn_code)
        if sac_code:
            queryset = queryset.filter(sac_code=sac_code)
        
        return queryset.order_by('-effective_from').first()