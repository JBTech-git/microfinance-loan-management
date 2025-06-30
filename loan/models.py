from django.db import models
from agent.models import Agent
from headquater.models import Branch
import uuid
from django.utils import timezone

# Create your models here.

class CustomerDetail(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('success', 'Success'),
        ('reject', 'Rejected'),
        ('rejected_by_branch', 'Rejected by Branch'),
        ('inactive', 'Inactive'),
        ('document_requested', 'Document Requested by Branch'),
        ('resubmitted', 'Resubmitted - Pending Branch Review'),
        ('branch_document_accepted', 'Branch Accepted Document'),
        ('branch_approved', 'Branch Approved - Pending HQ Approval'),
    ]
    customer_id = models.CharField(primary_key=True, max_length=50, editable=False, unique=True)
    full_name = models.CharField(max_length=255)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=20)
    contact = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    adhar_number = models.CharField(max_length=20, unique=True)
    pan_number = models.CharField(max_length=20, unique=True)
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default='pending')
    branch_rejection_reason = models.TextField(blank=True, null=True)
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

class DocumentRequest(models.Model):
    DOCUMENT_TYPES = [
        ('id_proof', 'ID Proof (Aadhar/PAN)'),
        ('income_proof', 'Income Proof'),
        ('photo', 'Passport Photo'),
        ('signature', 'Digital Signature'),
        ('collateral', 'Collateral Documents'),
    ]
    
    REQUEST_REASONS = [
        ('missing', 'Document Missing'),
        ('blurred', 'Document Blurred/Unclear'),
        ('wrong_file', 'Wrong Document Uploaded'),
        ('expired', 'Document Expired'),
        ('incomplete', 'Document Incomplete'),
        ('other', 'Other'),
    ]
    
    customer = models.ForeignKey(CustomerDetail, on_delete=models.CASCADE, related_name='document_requests')
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES)
    reason = models.CharField(max_length=20, choices=REQUEST_REASONS)
    comment = models.TextField(blank=True, null=True)
    requested_by = models.ForeignKey('branch.BranchManager', on_delete=models.SET_NULL, null=True, related_name='document_requests')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, related_name='document_requests')
    requested_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-requested_at']
    
    def __str__(self):
        return f"Document Request for {self.customer.customer_id} - {self.get_document_type_display()}"
    
    def mark_as_resolved(self):
        """Mark the document request as resolved"""
        self.is_resolved = True
        self.resolved_at = timezone.now()
        self.save()

class DocumentReupload(models.Model):
    document_request = models.ForeignKey(DocumentRequest, on_delete=models.CASCADE, related_name='reuploads')
    customer = models.ForeignKey(CustomerDetail, on_delete=models.CASCADE, related_name='document_reuploads')
    document_type = models.CharField(max_length=20, choices=DocumentRequest.DOCUMENT_TYPES)
    uploaded_file = models.FileField(upload_to='static/customer/reuploads/')
    agent_note = models.TextField(blank=True, null=True)
    uploaded_by = models.ForeignKey(Agent, on_delete=models.SET_NULL, null=True, related_name='document_reuploads')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"Reupload for {self.customer.customer_id} - {self.get_document_type_display()}"

class DocumentReview(models.Model):
    REVIEW_DECISIONS = [
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('request_again', 'Request Again'),
        ('reject_application', 'Reject Application - Document Tampering Suspected'),
    ]
    
    document_reupload = models.ForeignKey(DocumentReupload, on_delete=models.CASCADE, related_name='reviews')
    customer = models.ForeignKey(CustomerDetail, on_delete=models.CASCADE, related_name='document_reviews')
    decision = models.CharField(max_length=20, choices=REVIEW_DECISIONS)
    review_comment = models.TextField(blank=True, null=True)
    reviewed_by = models.ForeignKey('branch.BranchManager', on_delete=models.SET_NULL, null=True, related_name='document_reviews')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, related_name='document_reviews')
    reviewed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-reviewed_at']
    
    def __str__(self):
        return f"Review for {self.customer.customer_id} - {self.get_decision_display()}"
    
    def save(self, *args, **kwargs):
        # Update customer status based on decision
        if self.decision == 'approved':
            self.customer.status = 'branch_document_accepted'
        elif self.decision == 'rejected':
            self.customer.status = 'document_requested'
        elif self.decision == 'request_again':
            self.customer.status = 'document_requested'
        elif self.decision == 'reject_application':
            self.customer.status = 'reject'
        
        self.customer.save()
        super().save(*args, **kwargs)
