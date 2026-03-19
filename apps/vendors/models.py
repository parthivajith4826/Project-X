from django.db import models
from django.core.validators import RegexValidator, EmailValidator, MinLengthValidator
from django.utils import timezone
from apps.users.models import User
import re
from django.core.exceptions import ValidationError

class Vendor(models.Model):
    """
    Vendor model for Gold Jewellery ERP
    Tracks all suppliers of gold, finished jewellery, and accessories
    """
    
    # Vendor identification
    code = models.CharField(
        max_length=50, 
        unique=True,
        help_text="Unique vendor code (auto-generated if blank)"
    )
    name = models.CharField(
        max_length=200,
        db_index=True,
        help_text="Business/Legal name"
    )
    contact_person = models.CharField(
        max_length=200, 
        blank=True,
        help_text="Primary contact person name"
    )
    
    # Contact information
    phone = models.CharField(
        max_length=20,
        validators=[RegexValidator(regex=r'^\+?1?\d{9,15}$', message="Enter valid phone number")],
        help_text="Primary phone number"
    )
    alternate_phone = models.CharField(
        max_length=20, 
        blank=True,
        help_text="Alternate contact number"
    )
    email = models.EmailField(
        blank=True,
        validators=[EmailValidator()],
        help_text="Email address"
    )
    
    # Address details
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(
        max_length=10,
        validators=[RegexValidator(regex=r'^\d{6}$', message="Enter valid 6-digit pincode")]
    )
    country = models.CharField(max_length=100, default="India")
    
    # Business details
    gst_number = models.CharField(
        max_length=15,
        unique=True,
        blank=True,
        null=True,
        help_text="15-character GSTIN"
    )
    pan_number = models.CharField(
        max_length=10,
        blank=True,
        help_text="10-character PAN"
    )
    payment_terms = models.CharField(
        max_length=100,
        blank=True,
        help_text="e.g., Net 30, Immediate, 45 Days"
    )
    
    # Status and metadata
    is_active = models.BooleanField(
        default=True,
        help_text="Inactive vendors won't appear in dropdowns"
    )
    notes = models.TextField(
        blank=True,
        help_text="Internal notes about vendor"
    )
    
    # Audit fields
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        related_name='created_vendors'
    )
    
    # Performance metrics (updated by procurement system)
    total_purchases = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Total purchase amount from this vendor"
    )
    last_purchase_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date of last purchase"
    )
    purchase_count = models.IntegerField(
        default=0,
        help_text="Number of purchases made"
    )

    class Meta:
        db_table = 'vendors'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['name']),
            models.Index(fields=['gst_number']),
            models.Index(fields=['is_active']),
            models.Index(fields=['city', 'state']),
        ]
        verbose_name = 'Vendor'
        verbose_name_plural = 'Vendors'

    def __str__(self):
        return f"{self.code} - {self.name}"

    def save(self, *args, **kwargs):
        """Auto-generate vendor code if not provided"""
        if not self.code:
            # Generate code: VENDOR-YYYYMMDD-XXXX
            today = timezone.now().strftime('%Y%m%d')
            last_vendor = Vendor.objects.filter(
                code__startswith=f'VENDOR-{today}'
            ).order_by('-code').first()
            
            if last_vendor:
                last_num = int(last_vendor.code.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            
            self.code = f'VENDOR-{today}-{new_num:04d}'
        
        # Validate GST format if provided
        if self.gst_number:
            self.clean_gst()
        
        super().save(*args, **kwargs)

    def clean_gst(self):
        """
        Validate GST number format
        Format: 2 digits + 10 chars + 1 digit + 1 check + 1 blank
        """
        if self.gst_number and len(self.gst_number) != 15:
            raise ValidationError({'gst_number': 'GST number must be 15 characters'})
        
        # Basic pattern check
        pattern = r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}[Z]{1}[0-9A-Z]{1}$'
        if self.gst_number and not re.match(pattern, self.gst_number):
            raise ValidationError({'gst_number': 'Invalid GST number format'})

    @property
    def full_address(self):
        """Return formatted full address"""
        parts = [self.address_line1]
        if self.address_line2:
            parts.append(self.address_line2)
        parts.append(f"{self.city}, {self.state} - {self.pincode}")
        parts.append(self.country)
        return ', '.join(parts)

    @property
    def is_new(self):
        """Check if vendor is new (less than 30 days)"""
        return (timezone.now() - self.created_at).days < 30