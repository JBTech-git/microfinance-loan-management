from django.db import models
from agent.models import Agent
from headquater.models import Branch
import uuid

# Create your models here.

class CustomerDetail(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('success', 'Success'),
        ('reject', 'Rejected'),
        ('inactive', 'Inactive'),
    ]
    customer_id = models.CharField(primary_key=True, max_length=50, editable=False, unique=True)
    full_name = models.CharField(max_length=255)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=20)
    contact = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    adhar_number = models.CharField(max_length=20, unique=True)
    pan_number = models.CharField(max_length=20, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    agent = models.ForeignKey(Agent, on_delete=models.SET_NULL, null=True, related_name='customers')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, related_name='customers')
    submitted_at = models.DateTimeField(auto_now_add=True)
    last_update = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.customer_id:
            self.customer_id = f"CUST-{uuid.uuid4()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.customer_id} - {self.full_name}"

class CustomerAddress(models.Model):
    customer = models.OneToOneField(CustomerDetail, on_delete=models.CASCADE, related_name='address')
    address_line_1 = models.CharField(max_length=255)
    address_line_2 = models.CharField(max_length=255, blank=True, null=True)
    state = models.CharField(max_length=100)
    post_code = models.CharField(max_length=20)
    current_address_line_1 = models.CharField(max_length=255)
    current_address_line_2 = models.CharField(max_length=255, blank=True, null=True)
    current_state = models.CharField(max_length=100)
    current_post_code = models.CharField(max_length=20)
    agent = models.ForeignKey(Agent, on_delete=models.SET_NULL, null=True, related_name='customer_addresses')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, related_name='customer_addresses')
    submitted_at = models.DateTimeField(auto_now_add=True)
    last_update = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Address for Customer {self.customer.customer_id}"

class CustomerLoanDetail(models.Model):
    customer = models.ForeignKey(CustomerDetail, on_delete=models.CASCADE, related_name='loans')
    loan_category = models.CharField(max_length=100)
    loan_amount = models.DecimalField(max_digits=12, decimal_places=2)
    tenure_months = models.PositiveIntegerField()
    loan_purpose = models.CharField(max_length=255)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)
    emi_amount = models.DecimalField(max_digits=12, decimal_places=2)
    agent = models.ForeignKey(Agent, on_delete=models.SET_NULL, null=True, related_name='customer_loans')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, related_name='customer_loans')
    submitted_at = models.DateTimeField(auto_now_add=True)
    last_update = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Loan for Customer {self.customer.customer_id} - {self.loan_category}"

class CustomerDocument(models.Model):
    customer = models.OneToOneField(CustomerDetail, on_delete=models.CASCADE, related_name='documents')
    id_proof = models.FileField(upload_to='static/customer/id_proof/')
    income_proof = models.FileField(upload_to='static/customer/income_proof/')
    photo = models.ImageField(upload_to='static/customer/photo/')
    signature = models.FileField(upload_to='static/customer/signature/')
    collateral = models.FileField(upload_to='static/customer/collateral/', blank=True, null=True)
    agent = models.ForeignKey(Agent, on_delete=models.SET_NULL, null=True, related_name='customer_documents')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, related_name='customer_documents')
    submitted_at = models.DateTimeField(auto_now_add=True)
    last_update = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Documents for Customer {self.customer.customer_id}"
