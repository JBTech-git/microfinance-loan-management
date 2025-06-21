from django.db import models
from django.conf import settings
from headquater.models import Branch

# Create your models here.

class BranchManager(models.Model):
    # manager_id is set when headquarter superadmin creates a branch
    manager_id = models.CharField(max_length=100, unique=True)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name='managers')
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=100, default='')
    last_name = models.CharField(max_length=100, default='')
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=10, choices=[
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other')
    ], default='Male')
    password = models.CharField(max_length=128)  # Store hashed password
    is_active = models.BooleanField(default=True, verbose_name='Status')
    gov_id_type = models.CharField(max_length=50, choices=[
        ('aadhar', 'Aadhar Card'),
        ('pan', 'PAN Card'),
        ('passport', 'Passport'),
        ('driving_license', 'Driving License'),
        ('voter_id', 'Voter ID'),
        ('other', 'Other')
    ], default='aadhar')
    gov_id_number = models.CharField(max_length=100, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='branch_managers_created')
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.manager_id} - {self.email}"
