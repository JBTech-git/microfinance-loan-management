import uuid
from django.db import models
from django.conf import settings
# from headquater.models import Branch

# Create your models here.

class BranchManager(models.Model):
    # manager_id is set when headquarter superadmin creates a branch
    manager_id = models.CharField(max_length=100, unique=True)
    branch = models.ForeignKey('headquater.Branch', on_delete=models.CASCADE, related_name='managers')
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=100, default='')
    last_name = models.CharField(max_length=100, default='')
    phone_number = models.CharField(max_length=10, blank=True, null=True, unique=True)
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
    gov_id_number = models.CharField(max_length=100, default='', unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='branch_managers_created')
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.manager_id} - {self.email}"


class BranchTransaction(models.Model):
    transaction_id = models.CharField(primary_key=True, max_length=50, editable=False, unique=True)
    branch = models.ForeignKey('headquater.Branch', on_delete=models.CASCADE, related_name='transactions')
    disbursement_log = models.ForeignKey('loan.DisbursementLog', on_delete=models.SET_NULL, null=True, blank=True, related_name='branch_transactions')
    payment_mode = models.CharField(
        max_length=20,
        choices=[
            ('Cash', 'Cash'),
            ('Bank Transfer', 'Bank Transfer'),
            ('UPI', 'UPI'),
            ('Cheque', 'Cheque'),
            ('Other', 'Other'),
        ],
        null=True,
        blank=True,
    )
    transaction_type = models.CharField(max_length=10, choices=[
        ('CREDIT', 'Credit'),
        ('DEBIT', 'Debit')
    ], null=False)
    purpose = models.CharField(max_length=20, choices=[
        ('LOAN_PAYMENT', 'Loan Payment'),
        ('EMI_PAYMENT', 'Emi Payment'),
        ('BRANCH_RENOVATION', 'Branch Renovation'),
        ('EMPLOYEE_PAYMENT', 'Employee Payment'),
        ('OTHER', 'Other')
    ], null=False)
    amount = models.DecimalField(max_digits=15, decimal_places=2, null=False)
    description = models.CharField(max_length=255, blank=True, null=True)
    transaction_date = models.DateTimeField(auto_now_add=True, null=False)
    created_by = models.ForeignKey('headquater.Branch', on_delete=models.CASCADE, related_name='transactions_created')

    def __str__(self):
        return f"Transaction {self.transaction_id} - {self.branch} - {self.transaction_type} - {self.amount}"

    class Meta:
        db_table = 'branch_transactions'
        ordering = ['-transaction_date']
    
    def save(self, *args, **kwargs):
        if not self.transaction_id:
            short_uuid = str(uuid.uuid4())[:8].upper()
            self.transaction_id = f"BTID-{short_uuid}"
        super().save(*args, **kwargs)
