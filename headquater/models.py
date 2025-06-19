from django.db import models
from django.contrib.auth.models import AbstractUser, Permission
from django.contrib.contenttypes.models import ContentType
from django.conf import settings

class Role(models.Model):
    ROLE_TYPES = [
        ('super_admin', 'Super Admin'),
        ('finance_manager', 'Finance Manager'),
        ('operations_manager', 'Operations Manager'),
        ('compliance_officer', 'Compliance Officer'),
        ('data_analyst', 'Data Analyst'),
        ('customer_support_lead', 'Customer Support Lead'),
    ]

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    role_type = models.CharField(max_length=50, choices=ROLE_TYPES, null=True, blank=True)
    permissions = models.ManyToManyField(Permission, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Role'
        verbose_name_plural = 'Roles'

class Headquarters(AbstractUser):
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    is_headquater_admin = models.BooleanField(default=False)
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    last_login = models.DateTimeField(null=True, blank=True)
    
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.',
        related_name='hq_user_set',
        related_query_name='hq_user'
    )
    
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name='hq_user_set',
        related_query_name='hq_user'
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        verbose_name = 'Headquarters'
        verbose_name_plural = 'Headquarters'

    def __str__(self):
        return self.username

    def is_super_admin(self):
        """Check if user is a super admin"""
        # Django superuser has all permissions
        if self.is_superuser:
            return True
        return (self.role and self.role.role_type == 'super_admin') or self.is_headquater_admin

    def has_role_permission(self, permission_codename):
        """Check if user has specific permission"""
        # Django superuser has all permissions
        if self.is_superuser:
            return True
        if self.is_super_admin():
            return True
        if self.role:
            return self.role.permissions.filter(codename=permission_codename).exists()
        return False

    def can_access_user_management(self):
        """Check if user can access user management"""
        # Django superuser has all permissions
        if self.is_superuser:
            return True
        return self.is_super_admin() or self.has_role_permission('view_headquarters')

    def can_access_role_management(self):
        """Check if user can access role management"""
        # Django superuser has all permissions
        if self.is_superuser:
            return True
        return self.is_super_admin() or self.has_role_permission('view_role')

    def can_create_users(self):
        """Check if user can create new users"""
        # Django superuser has all permissions
        if self.is_superuser:
            return True
        return self.is_super_admin() or self.has_role_permission('add_headquarters')

    def can_edit_users(self):
        """Check if user can edit users"""
        # Django superuser has all permissions
        if self.is_superuser:
            return True
        return self.is_super_admin() or self.has_role_permission('change_headquarters')

    def can_delete_users(self):
        """Check if user can delete users"""
        # Django superuser has all permissions
        if self.is_superuser:
            return True
        return self.is_super_admin() or self.has_role_permission('delete_headquarters')

    def get_role_name(self):
        return self.role.name if self.role else 'No Role'

    def get_role_type(self):
        return self.role.role_type if self.role else None

class Branch(models.Model):
    branch_id = models.AutoField(primary_key=True)
    branch_name = models.CharField(max_length=255)
    address_line_1 = models.CharField(max_length=255, blank=True, null=True)
    address_line_2 = models.CharField(max_length=255, blank=True, null=True)
    contact_number = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(unique=True)
    manager_id = models.CharField(blank=True, null=True)  # You may want to use a ForeignKey to Headquarters or User if needed
    status = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='branches_created')

    def __str__(self):
        return self.branch_name

    class Meta:
        verbose_name = 'Branch'
        verbose_name_plural = 'Branches'
