from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from agent.models import Agent
from loan.models import CustomerDetail, CustomerAddress, CustomerLoanDetail, CustomerDocument
from agent.decorators import AgentSessionRequiredMixin
from django.views.generic import TemplateView
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.parsers import MultiPartParser, FormParser

# Loan Application Views
class NewLoanApplication(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/new-application.html'

class LoanApplication(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/loan-application.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Show all loan applications with related customer
        context['applications'] = CustomerLoanDetail.objects.select_related('customer').order_by('-submitted_at')
        return context

class NewLoanApplicationAPI(APIView):
    parser_classes = (MultiPartParser, FormParser)

    @method_decorator(csrf_exempt)
    def post(self, request, *args, **kwargs):
        data = request.data
        files = request.FILES
        # Debug: Print received data
        print("Received data:", data)
        print("Received files:", files.keys())
        # Check if same address checkbox is checked
        same_address = data.get('same_address') == 'on'
        print("Same address checked:", same_address)
        # Define required fields based on same address checkbox
        required_fields = [
            'full_name', 'date_of_birth', 'gender', 'contact', 'adhar_number', 'pan_number',
            'address_line_1', 'state', 'post_code',
            'loan_category', 'loan_amount', 'tenure_months', 'loan_purpose', 'interest_rate', 'emi_amount',
            'id_proof', 'income_proof', 'photo', 'signature', 'collaterol',
        ]
        # Add current address fields only if same address is not checked
        if not same_address:
            required_fields.extend(['current_address_line_1', 'current_state', 'current_post_code'])
        print("Required fields:", required_fields)
        errors = {}
        # Check for missing fields
        for f in required_fields:
            if f in ['id_proof', 'income_proof', 'photo', 'signature', 'collaterol']:
                if not files.get(f):
                    errors[f] = 'This file is required.'
                    print(f"Missing file: {f}")
            else:
                if not data.get(f):
                    errors[f] = 'This field is required.'
                    print(f"Missing field: {f}")
        # Unique constraint checks
        adhar_number = data.get('adhar_number')
        pan_number = data.get('pan_number')
        if adhar_number and CustomerDetail.objects.filter(adhar_number=adhar_number).exists():
            errors['adhar_number'] = 'A customer with this Adhar Number already exists.'
        if pan_number and CustomerDetail.objects.filter(pan_number=pan_number).exists():
            errors['pan_number'] = 'A customer with this PAN Number already exists.'
        # Type/format checks
        try:
            float(data.get('loan_amount', ''))
        except (TypeError, ValueError):
            errors['loan_amount'] = 'Loan amount must be a number.'
        try:
            int(data.get('tenure_months', ''))
        except (TypeError, ValueError):
            errors['tenure_months'] = 'Tenure months must be an integer.'
        try:
            float(data.get('interest_rate', ''))
        except (TypeError, ValueError):
            errors['interest_rate'] = 'Interest rate must be a number.'
        try:
            float(data.get('emi_amount', ''))
        except (TypeError, ValueError):
            errors['emi_amount'] = 'EMI amount must be a number.'
        print("Validation errors:", errors)
        if errors:
            return Response({'success': False, 'errors': errors}, status=400)
        agent_id = request.session.get('agent_id')
        try:
            agent = Agent.objects.get(agent_id=agent_id)
        except Agent.DoesNotExist:
            return Response({'success': False, 'message': 'Agent not found'}, status=400)
        branch = agent.branch
        # Handle current address based on same address checkbox
        if same_address:
            current_address_line_1 = data['address_line_1']
            current_address_line_2 = data.get('address_line_2')
            current_state = data['state']
            current_post_code = data['post_code']
        else:
            current_address_line_1 = data['current_address_line_1']
            current_address_line_2 = data.get('current_address_line_2')
            current_state = data['current_state']
            current_post_code = data['current_post_code']
        # 1. Create CustomerDetail
        customer = CustomerDetail.objects.create(
            full_name=data['full_name'],
            date_of_birth=data['date_of_birth'],
            gender=data['gender'],
            contact=data['contact'],
            email=data.get('email'),
            adhar_number=data['adhar_number'],
            pan_number=data['pan_number'],
            agent=agent,
            branch=branch,
            status='pending'
        )
        # 2. Create CustomerAddress
        CustomerAddress.objects.create(
            customer=customer,
            address_line_1=data['address_line_1'],
            address_line_2=data.get('address_line_2'),
            state=data['state'],
            post_code=data['post_code'],
            current_address_line_1=current_address_line_1,
            current_address_line_2=current_address_line_2,
            current_state=current_state,
            current_post_code=current_post_code,
            agent=agent,
            branch=branch
        )
        # 3. Create CustomerLoanDetail
        CustomerLoanDetail.objects.create(
            customer=customer,
            loan_category=data['loan_category'],
            loan_amount=data['loan_amount'],
            tenure_months=data['tenure_months'],
            loan_purpose=data['loan_purpose'],
            interest_rate=data['interest_rate'],
            emi_amount=data['emi_amount'],
            agent=agent,
            branch=branch
        )
        # 4. Create CustomerDocument
        CustomerDocument.objects.create(
            customer=customer,
            id_proof=files['id_proof'],
            income_proof=files['income_proof'],
            photo=files['photo'],
            signature=files['signature'],
            collateral=files['collaterol'],
            agent=agent,
            branch=branch
        )
        return Response({'success': True, 'message': 'Loan application submitted successfully', 'customer_id': customer.customer_id})
