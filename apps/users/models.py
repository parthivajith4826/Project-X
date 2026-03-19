from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser, PermissionsMixin, BaseUserManager
)
from django.utils import timezone


# =========================
# Role Model (NEW)
# =========================
class Role(models.Model):
    """Defines user roles in the system"""
    name = models.CharField(max_length=50, unique=True)  # Admin, Staff, Accountant
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'roles'


# =========================
# Branch Model (Reference)
# =========================
class Branch(models.Model):
    """Branch master - will be expanded later"""
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.name

    class Meta:
        db_table = 'branches'


# =========================
# Custom User Manager
# =========================
class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role_id", 1)  # Admin role

        return self.create_user(email, password, **extra_fields)


# =========================
# Custom User Model (FIXED)
# =========================
class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=20, blank=True)
    
    # 🔥 FIX 1: Add role (NULL allowed for superuser)
    role = models.ForeignKey(
        Role, 
        on_delete=models.PROTECT, 
        null=True,  # Superuser can be null
        blank=True,
        related_name='users'
    )
    
    # 🔥 FIX 2: Add branch assignment
    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        null=True,  # Admin might not have branch
        blank=True,
        related_name='staff_members'
    )

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    
    # Track who created this user
    created_by = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_users'
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    def __str__(self):
        return f"{self.full_name} ({self.email})"

    class Meta:
        db_table = 'users'
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['role', 'branch']),
        ]


# =========================
# User Activity Log (Optional but Recommended)
# =========================
class UserActivityLog(models.Model):
    """Track important user actions"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activities')
    action = models.CharField(max_length=255)  # LOGIN, CREATE_SALE, etc.
    details = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_activity_logs'
        ordering = ['-created_at']