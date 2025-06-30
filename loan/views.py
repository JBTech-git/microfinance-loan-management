from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from agent.models import Agent
from loan.models import CustomerDetail, CustomerAddress, CustomerLoanDetail, CustomerDocument, DocumentRequest, DocumentReupload
from agent.decorators import AgentSessionRequiredMixin
from django.views.generic import TemplateView
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.parsers import MultiPartParser, FormParser
from .serializers import LoanApplicationSerializer, CustomerDetailSerializer, DocumentRequestSerializer, LoanApplicationDetailSerializer
from agent.models import Agent
from loan.models import CustomerDetail, DocumentRequest

# Loan Application Views
class NewLoanApplication(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/new-application.html'

class LoanApplication(AgentSessionRequiredMixin, TemplateView):
    template_name ='loan/loan-application.html'
class LoanRejectApplication(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/loan-reject.html'

class LoanDocumentRequest(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/document_request.html'

class AgentApplicationDetailView(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/agent_application_detail.html'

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

class DocumentReuploadAPI(APIView):
    parser_classes = [MultiPartParser, FormParser]
    
    @method_decorator(csrf_exempt)
    def post(self, request, *args, **kwargs):
        try:
            agent_id = request.session.get('agent_id')
            if not agent_id:
                return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
            
            agent = Agent.objects.get(agent_id=agent_id)
            data = request.data
            files = request.FILES
            
            # Validate required fields
            required_fields = ['customer_id', 'document_request_id', 'document_type']
            for field in required_fields:
                if field not in data:
                    return Response({'detail': f'{field} is required.'}, status=status.HTTP_400_BAD_REQUEST)
            
            if 'uploaded_file' not in files:
                return Response({'detail': 'Document file is required.'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Get customer and document request
            try:
                customer = CustomerDetail.objects.get(customer_id=data['customer_id'], agent=agent)
                document_request = DocumentRequest.objects.get(
                    id=data['document_request_id'],
                    customer=customer,
                    is_resolved=False
                )
            except (CustomerDetail.DoesNotExist, DocumentRequest.DoesNotExist):
                return Response({'detail': 'Customer or document request not found.'}, status=status.HTTP_404_NOT_FOUND)
            
            # Create document reupload
            reupload = DocumentReupload.objects.create(
                document_request=document_request,
                customer=customer,
                document_type=data['document_type'],
                uploaded_file=files['uploaded_file'],
                agent_note=data.get('agent_note', ''),
                uploaded_by=agent
            )
            
            # Mark document request as resolved
            document_request.mark_as_resolved()
            
            # Update customer status to resubmitted
            customer.status = 'resubmitted'
            customer.save()
            
            return Response({
                'success': True,
                'message': 'Document uploaded successfully',
                'reupload_id': reupload.id
            }, status=status.HTTP_201_CREATED)
            
        except Agent.DoesNotExist:
            return Response({'detail': 'Agent not found.'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'detail': f'Internal server error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class LoanApplicationAPI(APIView):
    def get(self, request):
        agent_id = request.session.get('agent_id')
        customers = CustomerDetail.objects.filter(agent__agent_id=agent_id)
        serializer = LoanApplicationSerializer(customers, many=True)
        return Response(serializer.data)

class LoanDocumentRequestAPI(APIView):
    def get(self, request):
        agent_id = request.session.get('agent_id')
        customers = CustomerDetail.objects.filter(agent__agent_id=agent_id)
        requests = DocumentRequest.objects.filter(customer__in=customers)
        serializer = DocumentRequestSerializer(requests, many=True)
        return Response(serializer.data)

class LoanRejectApplicationAPI(APIView):
    def get(self, request):
        agent_id = request.session.get('agent_id')
        customers = CustomerDetail.objects.filter(
            agent__agent_id=agent_id,
            status__in=['rejected_by_branch', 'reject', 'rejected']
        )
        serializer = CustomerDetailSerializer(customers, many=True)
        return Response(serializer.data)

class AgentApplicationDetailAPI(APIView):
    def get(self, request, customer_id):
        agent_id = request.session.get('agent_id')
        try:
            customer = CustomerDetail.objects.get(agent__agent_id=agent_id, customer_id=customer_id)
        except CustomerDetail.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=404)
        serializer = LoanApplicationDetailSerializer(customer)
        return Response(serializer.data)


