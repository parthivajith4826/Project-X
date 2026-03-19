from django.db import models

# Create your models here.
from django.db import models
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator
from django.utils import timezone
from apps.users.models import User
from apps.users.models import Branch
from decimal import Decimal
import re
from datetime import date

class Smith(models.Model):
    """
    Smith (Artisan) model for Gold Jewellery ERP
    Tracks craftsmen who transform raw gold into finished jewellery
    """
    
    # Specialization choices
    SPECIALIZATION_CHOICES = [
        ('RING', 'Ring Specialist'),
        ('CHAIN', 'Chain Maker'),
        ('EARRING', 'Earring Specialist'),
        ('NECKLACE', 'Necklace Expert'),
        ('BANGLE', 'Bangle Maker'),
        ('SETTINGS', 'Stone Setting Expert'),
        ('POLISHING', 'Polishing Specialist'),
        ('ENGRAVING', 'Engraving Expert'),
        ('CASTING', 'Casting Specialist'),
        ('GENERAL', 'General Jewellery Maker'),
        ('MASTER', 'Master Craftsman'),
    ]
    
    # Skill level choices
    SKILL_LEVEL_CHOICES = [
        ('TRAINEE', 'Trainee (0-2 years)'),
        ('JUNIOR', 'Junior Artisan (2-5 years)'),
        ('SENIOR', 'Senior Artisan (5-10 years)'),
        ('EXPERT', 'Expert (10-15 years)'),
        ('MASTER', 'Master Craftsman (15+ years)'),
    ]
    
    # Employment type
    EMPLOYMENT_TYPE_CHOICES = [
        ('FULL_TIME', 'Full Time'),
        ('PART_TIME', 'Part Time'),
        ('CONTRACT', 'Contract'),
        ('APPRENTICE', 'Apprentice'),
    ]
    
    # Charge type choices (for making charges)
    CHARGE_TYPE_CHOICES = [
        ('PER_GRAM', 'Per Gram'),
        ('PER_PIECE', 'Per Piece'),
        ('PERCENTAGE', 'Percentage of Metal Value'),
        ('FIXED', 'Fixed Monthly'),
    ]
    
    # =================================================================
    # BASIC INFORMATION
    # =================================================================
    code = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Unique smith code (auto-generated: SMTH-YYYYMMDD-XXXX)"
    )
    
    name = models.CharField(
        max_length=200,
        db_index=True,
        help_text="Full name of the artisan"
    )
    
    photo = models.ImageField(
        upload_to='smiths/photos/',
        blank=True,
        null=True,
        help_text="Profile photo"
    )
    
    # =================================================================
    # PROFESSIONAL DETAILS
    # =================================================================
    specialization = models.CharField(
        max_length=50,
        choices=SPECIALIZATION_CHOICES,
        db_index=True,
        help_text="Primary specialization"
    )
    
    secondary_specializations = models.JSONField(
        default=list,
        blank=True,
        help_text="Additional specializations (JSON array)"
    )
    
    skill_level = models.CharField(
        max_length=20,
        choices=SKILL_LEVEL_CHOICES,
        default='JUNIOR',
        db_index=True
    )
    
    employment_type = models.CharField(
        max_length=20,
        choices=EMPLOYMENT_TYPE_CHOICES,
        default='FULL_TIME'
    )
    
    joining_date = models.DateField(
        help_text="Date of joining"
    )
    
    experience_years = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(70)],
        help_text="Years of experience"
    )
    
    # =================================================================
    # CONTACT INFORMATION
    # =================================================================
    phone = models.CharField(
        max_length=20,
        unique=True,
        validators=[RegexValidator(regex=r'^\+?1?\d{9,15}$', message="Enter valid phone number")],
        help_text="Primary phone number with country code"
    )
    
    alternate_phone = models.CharField(
        max_length=20,
        blank=True,
        validators=[RegexValidator(regex=r'^\+?1?\d{9,15}$', message="Enter valid phone number")],
        help_text="Alternate contact number"
    )
    
    email = models.EmailField(
        blank=True,
        help_text="Email address (optional)"
    )
    
    # =================================================================
    # ADDRESS
    # =================================================================
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100)
    pincode = models.CharField(
        max_length=10,
        validators=[RegexValidator(regex=r'^\d{6}$', message="Enter valid 6-digit pincode")]
    )
    country = models.CharField(max_length=100, default="India")
    
    # =================================================================
    # BRANCH ASSIGNMENT
    # =================================================================
    assigned_branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        related_name='smiths',
        help_text="Branch where smith is currently assigned"
    )
    
    # =================================================================
    # COMPENSATION & CHARGES
    # =================================================================
    making_charge_type = models.CharField(
        max_length=20,
        choices=CHARGE_TYPE_CHOICES,
        default='PER_GRAM',
        help_text="How making charges are calculated"
    )
    
    making_charge_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Value based on charge type"
    )
    
    monthly_salary = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Monthly salary (if applicable)"
    )
    
    # =================================================================
    # PERFORMANCE METRICS (Updated by workflow module)
    # =================================================================
    total_work_orders = models.IntegerField(
        default=0,
        help_text="Total work orders assigned"
    )
    
    completed_orders = models.IntegerField(
        default=0,
        help_text="Successfully completed orders"
    )
    
    rejected_orders = models.IntegerField(
        default=0,
        help_text="Orders rejected due to quality issues"
    )
    
    in_progress_orders = models.IntegerField(
        default=0,
        help_text="Currently active orders"
    )
    
    avg_completion_days = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Average days to complete an order"
    )
    
    total_gold_processed = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        default=0,
        help_text="Total gold processed (in grams)"
    )
    
    last_work_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last date when work was completed"
    )
    
    # =================================================================
    # CURRENT WORKLOAD
    # =================================================================
    current_workload = models.IntegerField(
        default=0,
        help_text="Number of currently active assignments"
    )
    
    max_workload = models.IntegerField(
        default=5,
        help_text="Maximum concurrent assignments"
    )
    
    # =================================================================
    # STATUS
    # =================================================================
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Whether smith is currently employed"
    )
    
    is_available = models.BooleanField(
        default=True,
        help_text="Whether available for new work"
    )
    
    availability_reason = models.CharField(
        max_length=255,
        blank=True,
        help_text="Reason if not available (leave, training, etc.)"
    )
    
    # =================================================================
    # DOCUMENTS & VERIFICATION
    # =================================================================
    id_proof_type = models.CharField(
        max_length=50,
        blank=True,
        choices=[
            ('AADHAR', 'Aadhar Card'),
            ('PAN', 'PAN Card'),
            ('VOTER', 'Voter ID'),
            ('DRIVING', 'Driving License'),
            ('PASSPORT', 'Passport'),
        ]
    )
    id_proof_number = models.CharField(max_length=100, blank=True)
    
    address_proof_type = models.CharField(max_length=50, blank=True)
    address_proof_number = models.CharField(max_length=100, blank=True)
    
    verification_status = models.BooleanField(default=False)
    verification_date = models.DateField(null=True, blank=True)
    verified_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='verified_smiths'
    )
    
    # =================================================================
    # NOTES & METADATA
    # =================================================================
    notes = models.TextField(
        blank=True,
        help_text="General notes about the smith"
    )
    
    skills_notes = models.TextField(
        blank=True,
        help_text="Detailed skills, techniques, special abilities"
    )
    
    # Audit fields
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        related_name='created_smiths'
    )

    class Meta:
        db_table = 'smiths'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['name']),
            models.Index(fields=['specialization']),
            models.Index(fields=['skill_level']),
            models.Index(fields=['assigned_branch']),
            models.Index(fields=['is_active', 'is_available']),
        ]
        verbose_name = 'Smith (Artisan)'
        verbose_name_plural = 'Smiths (Artisans)'

    def __str__(self):
        return f"{self.code} - {self.name} ({self.get_specialization_display()})"

    def save(self, *args, **kwargs):
        """Auto-generate smith code and update computed fields"""
        if not self.code:
            self.code = self.generate_code()
        
        # Auto-calculate experience years if joining date is set
        if self.joining_date:
            today = date.today()
            self.experience_years = today.year - self.joining_date.year - (
                (today.month, today.day) < (self.joining_date.month, self.joining_date.day)
            )
        
        # Auto-update availability based on workload
        self.update_availability()
        
        super().save(*args, **kwargs)

    def generate_code(self):
        """Generate unique smith code"""
        today = timezone.now().strftime('%Y%m%d')
        last_smith = Smith.objects.filter(
            code__startswith=f'SMTH-{today}'
        ).order_by('-code').first()
        
        if last_smith:
            last_num = int(last_smith.code.split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f'SMTH-{today}-{new_num:04d}'

    def update_availability(self):
        """Update availability based on workload"""
        self.is_available = self.current_workload < self.max_workload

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
    def efficiency_rating(self):
        """Calculate efficiency rating"""
        if self.total_work_orders > 0:
            completion_rate = (self.completed_orders / self.total_work_orders) * 100
            quality_rate = 100 - ((self.rejected_orders / self.total_work_orders) * 100) if self.rejected_orders > 0 else 100
            return round((completion_rate + quality_rate) / 2, 2)
        return 0

    @property
    def workload_percentage(self):
        """Calculate workload percentage"""
        if self.max_workload > 0:
            return round((self.current_workload / self.max_workload) * 100, 2)
        return 0

    @property
    def experience_level_text(self):
        """Get experience level description"""
        if self.experience_years < 2:
            return "Entry Level"
        elif self.experience_years < 5:
            return "Intermediate"
        elif self.experience_years < 10:
            return "Experienced"
        elif self.experience_years < 15:
            return "Expert"
        else:
            return "Master"

    def can_accept_work(self):
        """Check if smith can accept new work"""
        return self.is_active and self.is_available and self.current_workload < self.max_workload

    def assign_work(self):
        """Increment workload when assigning new work"""
        self.current_workload += 1
        self.total_work_orders += 1
        self.update_availability()
        self.save()

    def complete_work(self, completed=True, rejected=False, gold_used=0, days_taken=0):
        """Update metrics when work is completed"""
        if completed:
            self.completed_orders += 1
            self.current_workload -= 1
        
        if rejected:
            self.rejected_orders += 1
        
        if gold_used > 0:
            self.total_gold_processed += gold_used
        
        if days_taken > 0:
            # Update average completion days
            total = (self.avg_completion_days * (self.completed_orders - 1) + days_taken) / self.completed_orders
            self.avg_completion_days = round(total, 2)
        
        self.last_work_date = timezone.now()
        self.update_availability()
        self.save()

    def get_specializations_list(self):
        """Get list of all specializations (primary + secondary)"""
        specializations = [self.specialization]
        if self.secondary_specializations:
            specializations.extend(self.secondary_specializations)
        return specializations