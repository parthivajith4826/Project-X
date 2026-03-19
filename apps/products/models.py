import os
import uuid
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from django.utils import timezone
from django.utils.text import slugify
from apps.metals.models import Metal
from apps.users.models import User

def design_image_path(instance, filename):
    """Generate file path for design images"""
    ext = filename.split('.')[-1]
    filename = f"{instance.design_code}_{uuid.uuid4().hex[:8]}.{ext}"
    return os.path.join('designs', filename)


class JewelleryType(models.Model):
    """
    Types of jewellery like Ring, Necklace, Bangle etc
    """
    name = models.CharField(
        max_length=100, 
        unique=True,
        db_index=True,
        help_text="Display name (e.g., 'Ring', 'Necklace')"
    )
    
    code = models.CharField(
        max_length=20, 
        unique=True,
        help_text="Short code for SKU generation (e.g., 'RG', 'NK')"
    )
    
    description = models.TextField(
        blank=True, 
        null=True,
        help_text="Detailed description of this jewellery type"
    )
    
    # Default values for designs of this type
    default_making_charge_type = models.CharField(
        max_length=20,
        choices=[
            ('PER_GRAM', 'Per Gram'),
            ('PER_PIECE', 'Per Piece'),
            ('PERCENTAGE', 'Percentage'),
            ('FIXED', 'Fixed')
        ],
        default='PER_GRAM'
    )
    
    default_making_charge_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )
    
    default_wastage_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=5.0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    
    # Image
    image = models.ImageField(
        upload_to='jewellery_types/',
        blank=True,
        null=True,
        help_text="Representative image for this type"
    )
    
    # Metadata
    display_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_jewellery_types'
    )

    class Meta:
        db_table = "jewellery_types"
        ordering = ["display_order", "name"]
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"

    def save(self, *args, **kwargs):
        """Auto-generate code if not provided"""
        if not self.code and self.name:
            self.code = self.name[:2].upper()
        super().save(*args, **kwargs)


class JewelleryDesign(models.Model):
    """
    Jewellery design/product model - Core of the entire system
    """
    
    # Basic Information
    name = models.CharField(
        max_length=200,
        db_index=True,
        help_text="Display name of the design"
    )
    
    design_code = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Unique SKU for this design"
    )
    
    # Relationships
    jewellery_type = models.ForeignKey(
        JewelleryType,
        on_delete=models.PROTECT,
        related_name="designs"
    )
    
    metal = models.ForeignKey(
        Metal,
        on_delete=models.PROTECT,
        related_name="designs",
        help_text="Primary metal used"
    )
    
    # Physical attributes
    weight = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(0.001)],
        help_text="Standard weight in grams"
    )
    
    purity = models.CharField(
        max_length=20,
        help_text="22K, 24K, 18K, 92.5% etc"
    )
    
    # Making charge configuration (can override type defaults)
    making_charge_type = models.CharField(
        max_length=20,
        choices=[
            ('PER_GRAM', 'Per Gram'),
            ('PER_PIECE', 'Per Piece'),
            ('PERCENTAGE', 'Percentage of Metal Value'),
            ('FIXED', 'Fixed Amount')
        ],
        default='PER_GRAM'
    )
    
    making_charge_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Value based on charge type"
    )
    
    # Wastage configuration
    wastage_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=5.0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Expected wastage percentage"
    )
    
    # Stone details (optional)
    has_stones = models.BooleanField(default=False)
    stone_weight = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    stone_type = models.CharField(max_length=100, blank=True)
    stone_count = models.IntegerField(null=True, blank=True)
    
    # Hallmark/GIA details
    hallmark_number = models.CharField(max_length=100, blank=True)
    gia_certificate = models.CharField(max_length=100, blank=True)
    
    # Media
    primary_image = models.ImageField(
        upload_to=design_image_path,
        null=True,
        blank=True
    )
    
    # Images as JSON array
    additional_images = models.JSONField(
        default=list,
        blank=True,
        help_text="JSON array of additional image URLs"
    )
    
    # 3D model/file (optional)
    model_file = models.FileField(
        upload_to='design_models/',
        null=True,
        blank=True
    )
    
    # Descriptions
    short_description = models.CharField(
        max_length=255,
        blank=True,
        help_text="Short description for listings"
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        help_text="Detailed description"
    )
    
    # Tags and categories
    tags = models.JSONField(
        default=list,
        blank=True,
        help_text="JSON array of tags for search"
    )
    
    # Accessories (many-to-many with through model for quantity)
    accessories = models.ManyToManyField(
        'Accessory',
        through='DesignAccessory',
        related_name='designs',
        blank=True
    )
    
    # Variants (self-referential for variants like different sizes)
    parent_design = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='variants'
    )
    variant_attributes = models.JSONField(
        default=dict,
        blank=True,
        help_text="Variant-specific attributes like size, color"
    )
    
    # Status
    is_active = models.BooleanField(default=True, db_index=True)
    is_customizable = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    
    # SEO
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(blank=True)
    slug = models.SlugField(max_length=250, unique=True, blank=True)
    
    # Audit
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_designs'
    )

    class Meta:
        db_table = "jewellery_designs"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['design_code']),
            models.Index(fields=['name']),
            models.Index(fields=['jewellery_type', 'metal']),
            models.Index(fields=['is_active', 'is_featured']),
            models.Index(fields=['slug']),
        ]

    def __str__(self):
        return f"{self.name} ({self.design_code})"

    def save(self, *args, **kwargs):
        """Auto-generate SKU if not provided and create slug"""
        if not self.design_code:
            self.design_code = self.generate_sku()
        
        if not self.slug:
            self.slug = slugify(f"{self.name}-{self.design_code}")
        
        super().save(*args, **kwargs)

    def generate_sku(self):
        """
        Generate unique SKU: TYPE-METAL-SEQUENCE
        Example: RG-AU22-001 (Ring, 22K Gold, sequence 1)
        """
        type_code = self.jewellery_type.code if self.jewellery_type else 'XX'
        metal_code = self.metal.code if self.metal else 'XX'
        
        # Get last sequence for this type-metal combination
        last_design = JewelleryDesign.objects.filter(
            design_code__startswith=f"{type_code}-{metal_code}-"
        ).order_by('design_code').last()
        
        if last_design:
            try:
                last_seq = int(last_design.design_code.split('-')[-1])
                new_seq = last_seq + 1
            except (ValueError, IndexError):
                new_seq = 1
        else:
            new_seq = 1
        
        return f"{type_code}-{metal_code}-{new_seq:03d}"

    @property
    def effective_making_charge_type(self):
        """Get making charge type (design overrides type)"""
        if self.making_charge_value > 0:
            return self.making_charge_type
        return self.jewellery_type.default_making_charge_type if self.jewellery_type else 'PER_GRAM'

    @property
    def effective_making_charge_value(self):
        """Get making charge value (design overrides type)"""
        if self.making_charge_value > 0:
            return self.making_charge_value
        return self.jewellery_type.default_making_charge_value if self.jewellery_type else 0

    @property
    def effective_wastage_percent(self):
        """Get wastage percent (design overrides type)"""
        if self.wastage_percent != 5.0:  # Not default
            return self.wastage_percent
        return self.jewellery_type.default_wastage_percent if self.jewellery_type else 5.0

    @property
    def total_accessory_price(self):
        """Calculate total price of all accessories"""
        total = 0
        for da in self.designaccessory_set.all():
            total += da.accessory.price * da.quantity
        return total


class Accessory(models.Model):
    """
    Accessories like boxes, pouches, certificates that can be added to designs
    """
    
    ACCESSORY_TYPES = [
        ('BOX', 'Jewellery Box'),
        ('POUCH', 'Pouch'),
        ('CERTIFICATE', 'Certificate'),
        ('TAG', 'Price Tag'),
        ('CLEANING', 'Cleaning Cloth'),
        ('OTHER', 'Other'),
    ]
    
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=50, unique=True)
    accessory_type = models.CharField(max_length=20, choices=ACCESSORY_TYPES)
    
    description = models.TextField(blank=True)
    weight = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Weight in grams (if applicable)"
    )
    
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    gst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=18.00,
        help_text="GST percentage for this accessory"
    )
    
    image = models.ImageField(upload_to='accessories/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'accessories'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} - ₹{self.price}"


class DesignAccessory(models.Model):
    """
    Through model for design-accessory relationship with quantity
    """
    design = models.ForeignKey(JewelleryDesign, on_delete=models.CASCADE)
    accessory = models.ForeignKey(Accessory, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    
    class Meta:
        db_table = 'design_accessories'
        unique_together = ['design', 'accessory']


class DesignVariant(models.Model):
    """
    Variants of a design (different sizes, colors, etc.)
    """
    design = models.ForeignKey(JewelleryDesign, on_delete=models.CASCADE, related_name='variant_set')
    
    size = models.CharField(max_length=50, blank=True)  # e.g., '16cm', '18cm'
    weight = models.DecimalField(max_digits=10, decimal_places=3)
    price_adjustment = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    sku_suffix = models.CharField(max_length=20)
    
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'design_variants'
        unique_together = ['design', 'sku_suffix']


class DesignCollection(models.Model):
    """
    Collections/Groups of designs (e.g., 'Wedding Collection', 'Daily Wear')
    """
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='collections/', null=True, blank=True)
    
    designs = models.ManyToManyField(JewelleryDesign, related_name='collections')
    
    is_active = models.BooleanField(default=True)
    display_order = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'design_collections'
        ordering = ['display_order', 'name']