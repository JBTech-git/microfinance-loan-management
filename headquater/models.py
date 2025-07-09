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
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Role'
        verbose_name_plural = 'Roles'

    def is_super_admin(self, employee):
        return employee.role and employee.role.role_type == 'super_admin'

    def can_access_user_management(self, employee):
        return employee.role and employee.role.role_type in ['super_admin', 'operations_manager']

    def can_access_role_management(self, employee):
        return employee.role and employee.role.role_type in ['super_admin', 'operations_manager']

    def can_create_users(self, employee):
        return employee.role and employee.role.role_type in ['super_admin', 'operations_manager']

    def can_edit_users(self, employee):
        return employee.role and employee.role.role_type in ['super_admin', 'operations_manager']

    def can_delete_users(self, employee):
        return employee.role and employee.role.role_type == 'super_admin'

    def get_role_type(self, employee):
        return employee.role.role_type if employee.role else None

class HeadquarterEmployee(AbstractUser):
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    is_headquater_admin = models.BooleanField(default=False)
    role = models.ForeignKey(
        'Role',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='headquarter_employees'
    )
    is_active = models.BooleanField(default=True)
    last_login = models.DateTimeField(null=True, blank=True)
    
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.',
        related_name='headquarter_employees',
        related_query_name='headquarter_employee'
    )
    
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name='headquarter_employees',
        related_query_name='headquarter_employee'
    )
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        verbose_name = 'Headquarter Employee'
        verbose_name_plural = 'Headquarter Employees'

    def __str__(self):
        return self.username

    def get_full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

    def get_short_name(self):
        return self.first_name

    def has_perm(self, perm, obj=None):
        return self.is_active and self.is_headquater_admin

    def has_module_perms(self, app_label):
        return self.is_active and self.is_headquater_admin

    def get_role_name(self):
        return self.role.name if self.role else 'No Role'

    def get_role_type(self):
        return self.role.role_type if self.role else None

    def can_access_user_management(self):
        return self.role and self.role.can_access_user_management(self)

    def can_access_role_management(self):
        return self.role and self.role.can_access_role_management(self)

    def can_create_users(self):
        return self.role and self.role.can_create_users(self)

    def can_edit_users(self):
        return self.role and self.role.can_edit_users(self)

    def can_delete_users(self):
        return self.role and self.role.can_delete_users(self)

class Branch(models.Model):
    branch_id = models.AutoField(primary_key=True)
    branch_name = models.CharField(max_length=255)
    address_line_1 = models.CharField(max_length=255, default='')
    address_line_2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100, default='')
    state = models.CharField(max_length=100, default='')
    postal_code = models.CharField(max_length=20, default='')
    country = models.CharField(max_length=100, default='')
    contact_number = models.CharField(max_length=10, blank=True, null=True)
    email = models.EmailField(unique=True)
    manager_id = models.CharField(max_length=100, blank=True, null=True)  # You may want to use a ForeignKey to Headquarters or User if needed
    status = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='branches_created')

    def __str__(self):
        return self.branch_name

    class Meta:
        verbose_name = 'Branch'
        verbose_name_plural = 'Branches'
