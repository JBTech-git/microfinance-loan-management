from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from agent.models import Agent
from loan.models import CustomerDetail, CustomerAddress, CustomerLoanDetail, CustomerDocument, DocumentRequest, DocumentReupload, LoanApplication
from agent.decorators import AgentSessionRequiredMixin
from django.views.generic import TemplateView
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.parsers import MultiPartParser, FormParser
from .serializers import LoanApplicationSerializer, CustomerDetailSerializer, DocumentRequestSerializer, LoanApplicationDetailSerializer, LoanApplicationListSerializer
from .serializers import CustomerLoanDetailSerializer, CustomerAddressSerializer, CustomerDocumentSerializer, AgentSerializer,LoanRejectedSerializer, LoanApprovedSerializer
from agent.models import Agent
from loan.models import CustomerDetail, DocumentRequest
import re

# Loan Application Views
class NewLoanApplication(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/new-application.html'

class LoanApplicationView(AgentSessionRequiredMixin, TemplateView):
    template_name ='loan/loan-application.html'
class LoanRejectApplication(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/loan-reject.html'

class LoanApproveApplication(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/loan-approve.html'

class LoanDocumentRequest(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/document_request.html'

class AgentApplicationDetailView(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/agent_application_detail.html'

class NewLoanApplicationAPI(APIView):
    parser_classes = (MultiPartParser, FormParser)

    @method_decorator(csrf_exempt)
    def post(self, request, *args, **kwargs):
        try:
            data = request.data
            files = request.FILES
            same_address = data.get('same_address') == 'on'
            required_fields = [
                'full_name', 'date_of_birth', 'gender', 'contact', 'adhar_number', 'pan_number', 'voter_number',
                'address_line_1', 'state', 'post_code',
                'loan_category', 'loan_amount', 'tenure_months', 'loan_purpose', 'interest_rate', 'emi_amount',
                'id_proof', 'income_proof', 'photo', 'signature', 'collaterol',
            ]
            if not same_address:
                required_fields.extend(['current_address_line_1', 'current_state', 'current_post_code'])
            errors = {}
            for f in required_fields:
                if f in ['id_proof', 'income_proof', 'photo', 'signature', 'collaterol']:
                    if not files.get(f):
                        errors[f] = 'This file is required.'
                else:
                    if not data.get(f):
                        errors[f] = 'This field is required.'
            adhar_number = data.get('adhar_number')
            pan_number = data.get('pan_number')
            voter_number = data.get('voter_number')
            if adhar_number and CustomerDetail.objects.filter(adhar_number=adhar_number).exists():
                errors['adhar_number'] = 'A customer with this Adhar Number already exists.'
            if pan_number and CustomerDetail.objects.filter(pan_number=pan_number).exists():
                errors['pan_number'] = 'A customer with this PAN Number already exists.'
            if voter_number and CustomerDetail.objects.filter(voter_number=voter_number).exists():
                errors['voter_number'] = 'A customer with this Voter ID already exists.'
            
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
            post_code = data.get('post_code')
            current_post_code = data.get('current_post_code')
            # Validate post_code: must be exactly 6 digits
            if post_code and not (post_code.isdigit() and len(post_code) == 6):
                errors['post_code'] = 'Post code must be exactly 6 digits.'
            # Validate current_post_code: must be exactly 6 digits if required
            if not same_address:
                if current_post_code is None or not (current_post_code.isdigit() and len(current_post_code) == 6):
                    errors['current_post_code'] = 'Current post code must be exactly 6 digits.'
            if errors:
                return Response({'success': False, 'errors': errors}, status=400)
            agent_id = request.session.get('agent_id')
            try:
                agent = Agent.objects.get(agent_id=agent_id)
            except Agent.DoesNotExist:
                return Response({'success': False, 'message': 'Agent not found'}, status=400)
            branch = agent.branch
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
            # 1. Create LoanApplication (master)
            loan_application = LoanApplication.objects.create(
                customer=None,  # will set after creating CustomerDetail
                status='pending',
                branch=branch,
                agent=agent,
                rejection_reason='',
                document_request_reason='',
            )
            # 2. Create CustomerDetail
            customer = CustomerDetail.objects.create(
                loan_application=loan_application,
                full_name=data['full_name'],
                date_of_birth=data['date_of_birth'],
                gender=data['gender'],
                contact=data['contact'],
                email=data.get('email'),
                adhar_number=data['adhar_number'],
                pan_number=data['pan_number'],
                voter_number=data['voter_number'],
                agent=agent,
                branch=branch,
            )
            # Set customer in loan_application
            loan_application.customer = customer
            loan_application.save()
            # 3. Create CustomerAddress
            CustomerAddress.objects.create(
                loan_application=loan_application,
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
            # 4. Create CustomerLoanDetail
            CustomerLoanDetail.objects.create(
                loan_application=loan_application,
                loan_category=data['loan_category'],
                loan_amount=data['loan_amount'],
                tenure_months=data['tenure_months'],
                loan_purpose=data['loan_purpose'],
                interest_rate=data['interest_rate'],
                emi_amount=data['emi_amount'],
                agent=agent,
                branch=branch
            )
            # 5. Create CustomerDocument
            CustomerDocument.objects.create(
                loan_application=loan_application,
                id_proof=files.get('id_proof'),
                income_proof=files.get('income_proof'),
                photo=files.get('photo'),
                signature=files.get('signature'),
                collateral=files.get('collaterol'),
                agent=agent,
                branch=branch
            )
            return Response({'success': True, 'message': 'Loan application submitted successfully', 'loan_ref_no': loan_application.loan_ref_no})
        except Exception as e:
            import traceback
            print(traceback.format_exc())
            return Response({'success': False, 'message': f'Internal server error: {str(e)}'}, status=500)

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
                loan_application = customer.loan_application
                document_request = DocumentRequest.objects.get(
                    id=data['document_request_id'],
                    loan_application=loan_application,
                    is_resolved=False
                )
            except (CustomerDetail.DoesNotExist, DocumentRequest.DoesNotExist):
                return Response({'detail': 'Customer or document request not found.'}, status=status.HTTP_404_NOT_FOUND)
            
            # Create document reupload
            reupload = DocumentReupload.objects.create(
                document_request=document_request,
                loan_application=loan_application,
                document_type=data['document_type'],
                uploaded_file=files['uploaded_file'],
                agent_note=data.get('agent_note', ''),
                uploaded_by=agent
            )
            
            # Mark document request as resolved
            document_request.mark_as_resolved()
            
            # Update loan application status to resubmitted
            loan_application = customer.loan_application
            if loan_application:
                loan_application.status = 'resubmitted'
                loan_application.save()
            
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
        loan_applications = LoanApplication.objects.filter(agent__agent_id=agent_id)
        serializer = LoanApplicationListSerializer(loan_applications, many=True)
        return Response(serializer.data)

class LoanDocumentRequestAPI(APIView):
    def get(self, request):
        agent_id = request.session.get('agent_id')
        loan_applications = LoanApplication.objects.filter(agent__agent_id=agent_id)
        requests = DocumentRequest.objects.filter(loan_application__in=loan_applications)
        serializer = DocumentRequestSerializer(requests, many=True)
        return Response(serializer.data)

class LoanRejectApplicationAPI(APIView):
    def get(self, request):
        agent_id = request.session.get('agent_id')
        loan_application = LoanApplication.objects.filter(
            agent__agent_id=agent_id,
            status__in=['rejected_by_branch', 'reject', 'rejected','hq_rejected']
        )
        serializer = LoanRejectedSerializer(loan_application, many=True)
        return Response(serializer.data)

class LoanApproveApplicationAPI(APIView):
    def get(self, request):
        agent_id = request.session.get('agent_id')
        loan_application = LoanApplication.objects.filter(
            agent__agent_id = agent_id,
            status__in=['branch_approved', 'hq_approved']
        )   
        serializer = LoanApprovedSerializer(loan_application, many= True)
        return Response(serializer.data)

class AgentApplicationDetailAPI(APIView):
    def get(self, request, customer_id):
        agent_id = request.session.get('agent_id')
        try:
            # Find the LoanApplication for this customer and agent
            loan_app = LoanApplication.objects.get(agent__agent_id=agent_id, customer__customer_id=customer_id)
        except LoanApplication.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=404)
        # Build the response dict manually for full control
        customer = loan_app.customer
        address = customer.address if hasattr(customer, 'address') else None
        loans = loan_app.loan_details.all()
        documents = getattr(loan_app, 'documents', None)
        agent = loan_app.agent

        # Helper to get latest document reupload or original
        from loan.models import DocumentReupload
        def get_latest_document(loan_application, doc_type, original_file):
            reupload = DocumentReupload.objects.filter(
                loan_application=loan_application,
                document_type=doc_type
            ).order_by('-uploaded_at').first()
            if reupload and reupload.uploaded_file:
                try:
                    return reupload.uploaded_file.url
                except Exception:
                    return None
            return original_file.url if original_file else None

        documents_data = None
        if documents:
            documents_data = {
                'id_proof': get_latest_document(loan_app, 'id_proof', documents.id_proof),
                'income_proof': get_latest_document(loan_app, 'income_proof', documents.income_proof),
                'photo': get_latest_document(loan_app, 'photo', documents.photo),
                'signature': get_latest_document(loan_app, 'signature', documents.signature),
                'collateral': get_latest_document(loan_app, 'collateral', documents.collateral),
            }

        # Get document reuploads and reviews for history
        document_reuploads = loan_app.document_reuploads.all()
        document_reviews = loan_app.document_reviews.all()
        document_requests = loan_app.document_requests.all()

        data = {
            'loan_ref_no': loan_app.loan_ref_no,
            'customer_id': customer.customer_id if customer else '',
            'full_name': customer.full_name if customer else '',
            'date_of_birth': customer.date_of_birth if customer else '',
            'gender': customer.gender if customer else '',
            'contact': customer.contact if customer else '',
            'email': customer.email if customer else '',
            'adhar_number': customer.adhar_number if customer else '',
            'pan_number': customer.pan_number if customer else '',
            'status': loan_app.status,
            'submitted_at': loan_app.submitted_at,
            'agent': AgentSerializer(agent).data if agent else None,
            'loans': CustomerLoanDetailSerializer(loans, many=True).data,
            'address': CustomerAddressSerializer(address).data if address else None,
            'documents': documents_data,
            'document_requests': [
                {
                    'id': request.id,
                    'document_type': request.document_type,
                    'reason': request.reason,
                    'comment': request.comment,
                    'requested_by': (
                        request.requested_by.get_full_name() if request.requested_by and hasattr(request.requested_by, 'get_full_name')
                        else f"{request.requested_by.first_name} {request.requested_by.last_name}" if request.requested_by and hasattr(request.requested_by, 'first_name')
                        else str(request.requested_by) if request.requested_by else None
                    ),
                    'requested_by_hq': getattr(request.requested_by_hq, 'get_full_name', lambda: str(request.requested_by_hq) if request.requested_by_hq else None)() if request.requested_by_hq else None,
                    'requested_at': request.requested_at,
                    'is_resolved': request.is_resolved,
                    'resolved_at': request.resolved_at,
                    'category': 'hq' if request.requested_by_hq else 'branch'
                }
                for request in document_requests
            ],
            'document_reuploads': [
                {
                    'id': reupload.id,
                    'document_type': reupload.document_type,
                    'uploaded_file': reupload.uploaded_file.url if reupload.uploaded_file else None,
                    'agent_note': reupload.agent_note,
                    'uploaded_by': reupload.uploaded_by.full_name if reupload.uploaded_by else None,
                    'uploaded_at': reupload.uploaded_at,
                    'reviews': [
                        {
                            'decision': review.decision,
                            'review_comment': review.review_comment,
                            'reviewed_by': review.reviewed_by.user.get_full_name() if (review.reviewed_by and hasattr(review.reviewed_by, 'user') and hasattr(review.reviewed_by.user, 'get_full_name')) else (str(review.reviewed_by) if review.reviewed_by else None),
                            'reviewed_at': review.reviewed_at,
                        }
                        for review in reupload.reviews.all()
                    ]
                }
                for reupload in document_reuploads
            ],
            'document_reviews': [
                {
                    'decision': review.decision,
                    'review_comment': review.review_comment,
                    'reviewed_by': review.reviewed_by.user.get_full_name() if (review.reviewed_by and hasattr(review.reviewed_by, 'user') and hasattr(review.reviewed_by.user, 'get_full_name')) else (str(review.reviewed_by) if review.reviewed_by else None),
                    'reviewed_at': review.reviewed_at,
                    'document_type': review.document_reupload.document_type if review.document_reupload else None,
                }
                for review in document_reviews
            ]
        }
        return Response(data)

class ApplicationTrackingAPI(APIView):
    def get(self, request, loan_ref_no):
        try:
            application = LoanApplication.objects.select_related('agent', 'branch', 'customer').get(loan_ref_no=loan_ref_no)
        except LoanApplication.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=404)
        serializer = LoanApplicationSerializer(application)
        return Response(serializer.data)
