from django.db import models
from django.core.validators import RegexValidator, EmailValidator
from django.utils import timezone
from phonenumber_field.modelfields import PhoneNumberField
from apps.users.models import User
import re
from datetime import date

class Customer(models.Model):
    """
    Customer model for Gold Jewellery ERP
    Tracks all customers, their purchases, and loyalty information
    """
    
    # Tier choices
     
    TIER_CHOICES = [
        ('REGULAR', 'Regular (0-50k)'),
        ('SILVER', 'Silver (50k-2L)'),
        ('GOLD', 'Gold (2L-5L)'),
        ('PLATINUM', 'Platinum (5L+)'),
    ]
    
    # Gender choices
    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    ]
    
    # Customer identification
    code = models.CharField(
        max_length=50, 
        unique=True,
        db_index=True,
        help_text="Unique customer code (auto-generated)"
    )
    name = models.CharField(
        max_length=200,
        db_index=True,
        help_text="Customer full name"
    )
    
    # Contact information
    phone = PhoneNumberField(
        unique=True,
        help_text="Primary phone number (with country code)"
    )
    alternate_phone = PhoneNumberField(
        blank=True,
        help_text="Alternate contact number"
    )
    email = models.EmailField(
        blank=True,
        validators=[EmailValidator()],
        help_text="Email address"
    )
    
    # Address
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100)
    pincode = models.CharField(
        max_length=10,
        validators=[RegexValidator(regex=r'^\d{6}$', message="Enter valid 6-digit pincode")]
    )
    country = models.CharField(max_length=100, default="India")
    
    # Demographics
    date_of_birth = models.DateField(
        null=True, 
        blank=True,
        help_text="For birthday wishes & offers"
    )
    anniversary_date = models.DateField(
        null=True, 
        blank=True,
        help_text="For anniversary offers"
    )
    gender = models.CharField(
        max_length=1,
        choices=GENDER_CHOICES,
        blank=True
    )
    occupation = models.CharField(max_length=100, blank=True)
    
    # Loyalty program
    loyalty_tier = models.CharField(
        max_length=20,
        choices=TIER_CHOICES,
        default='REGULAR',
        db_index=True
    )
    loyalty_points = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Accumulated loyalty points"
    )
    
    # Purchase statistics (updated by sales module)
    total_purchases = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Lifetime purchase amount"
    )
    total_purchase_count = models.IntegerField(
        default=0,
        help_text="Number of purchases made"
    )
    last_purchase_date = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True
    )
    average_purchase_value = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Average transaction value"
    )
    
    # Status flags
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Inactive customers won't appear in dropdowns"
    )
    is_blacklisted = models.BooleanField(
        default=False,
        help_text="Blacklisted customers cannot make purchases"
    )
    blacklist_reason = models.TextField(blank=True)
    
    # GST for business customers
    gst_number = models.CharField(
        max_length=15,
        blank=True,
        help_text="For B2B customers only"
    )
    pan_number = models.CharField(
        max_length=10,
        blank=True,
        help_text="PAN card number"
    )
    
    # Notes
    notes = models.TextField(
        blank=True,
        help_text="Internal notes about customer"
    )
    preferences = models.JSONField(
        default=dict,
        blank=True,
        help_text="Customer preferences (gold type, design preferences)"
    )
    
    # Audit fields
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        related_name='created_customers'
    )

    class Meta:
        db_table = 'customers'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['name']),
            models.Index(fields=['phone']),
            models.Index(fields=['email']),
            models.Index(fields=['city', 'state']),
            models.Index(fields=['loyalty_tier']),
            models.Index(fields=['last_purchase_date']),
        ]
        verbose_name = 'Customer'
        verbose_name_plural = 'Customers'

    def __str__(self):
        return f"{self.code} - {self.name} ({self.phone})"

    def save(self, *args, **kwargs):
        """Auto-generate customer code if not provided"""
        if not self.code:
            # Generate code: CUST-YYYYMMDD-XXXX
            today = timezone.now().strftime('%Y%m%d')
            last_customer = Customer.objects.filter(
                code__startswith=f'CUST-{today}'
            ).order_by('-code').first()
            
            if last_customer:
                last_num = int(last_customer.code.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            
            self.code = f'CUST-{today}-{new_num:04d}'
        
        # Update tier based on total purchases
        self.update_tier()
        
        # Update average purchase value
        if self.total_purchase_count > 0:
            self.average_purchase_value = self.total_purchases / self.total_purchase_count
        
        super().save(*args, **kwargs)

    def update_tier(self):
        """Update loyalty tier based on total purchases"""
        if self.total_purchases >= 500000:  # 5L+
            self.loyalty_tier = 'PLATINUM'
        elif self.total_purchases >= 200000:  # 2L - 5L
            self.loyalty_tier = 'GOLD'
        elif self.total_purchases >= 50000:  # 50k - 2L
            self.loyalty_tier = 'SILVER'
        else:
            self.loyalty_tier = 'REGULAR'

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
        """Check if customer is new (less than 30 days)"""
        return (timezone.now() - self.created_at).days < 30

    @property
    def is_birthday_month(self):
        """Check if current month is customer's birthday month"""
        if self.date_of_birth:
            return date.today().month == self.date_of_birth.month
        return False

    @property
    def tier_discount(self):
        """Get discount percentage based on tier"""
        discounts = {
            'REGULAR': 0,
            'SILVER': 2,
            'GOLD': 5,
            'PLATINUM': 10
        }
        return discounts.get(self.loyalty_tier, 0)

    def add_purchase(self, amount):
        """Update purchase statistics (called by sales module)"""
        self.total_purchases += amount
        self.total_purchase_count += 1
        self.last_purchase_date = timezone.now()
        
        # Add loyalty points (1 point per 100 spent)
        self.loyalty_points += amount / 100
        
        self.update_tier()
        self.save()

    def can_purchase(self):
        """Check if customer can make purchases"""
        return self.is_active and not self.is_blacklisted
    
