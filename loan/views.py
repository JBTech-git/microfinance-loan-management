from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from headquater.models import Branch
from branch.models import BranchManager
from agent.models import Agent
from loan.models import ( CustomerDetail, CustomerAddress, CustomerLoanDetail, CustomerDocument, DocumentRequest, 
 LoanCategory, LoanInterest, DocumentReupload, LoanApplication, LoanPeriod, LoanTenure, EmiAgentAssign, EmiCollectionDetail, LoanEMISchedule
)
from agent.decorators import AgentSessionRequiredMixin
from django.views.generic import TemplateView
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.parsers import MultiPartParser, FormParser
from .serializers import LoanApplicationSerializer, CustomerDetailSerializer, DocumentRequestSerializer, LoanApplicationDetailSerializer, LoanApplicationListSerializer
from .serializers import ( CustomerLoanDetailSerializer, CustomerAddressSerializer, CustomerDocumentSerializer,
AgentSerializer,LoanRejectedSerializer, LoanApprovedSerializer, EMICollectSerializer
)
import re
from django.db import transaction, IntegrityError
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import time
from django.core.mail import send_mail
from django.conf import settings

# Loan Application Views
class NewLoanApplication(AgentSessionRequiredMixin, TemplateView):
    template_name = 'loan/new-application.html'

    def get(self, request, *args, **kwargs):
        # Initialize context
        context = {
            'is_active': True,
            'error_message': None
        }
        
        # Get agent or branch manager from session
        agent_id = request.session.get('agent_id')
        branch_manager_id = request.session.get('branch_manager_id')
        
        if agent_id:
            try:
                agent = Agent.objects.get(agent_id=agent_id)
                print(agent)
                if  agent.status == 'inactive':
                    context['is_active'] = False
                    context['error_message'] = 'Cannot create loan application. Agent is currently inactive.'
            except Agent.DoesNotExist:
                context['is_active'] = False
                context['error_message'] = 'Agent not found.'
        else:
            context['is_active'] = False
            context['error_message'] = 'Authentication required.'
        
        return render(request, self.template_name, context)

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
        max_retries = 3
        retry_delay = 0.1  # seconds
        
        for attempt in range(max_retries):
            try:
                with transaction.atomic():
                    # Use select_for_update to lock the rows we're about to modify
                    if 'adhar_number' in request.data:
                        CustomerDetail.objects.filter(
                            adhar_number=request.data['adhar_number']
                        ).select_for_update(nowait=True).exists()
                    if 'pan_number' in request.data:
                        CustomerDetail.objects.filter(
                            pan_number=request.data['pan_number']
                        ).select_for_update(nowait=True).exists()
                    if 'voter_number' in request.data:
                        CustomerDetail.objects.filter(
                            voter_number=request.data['voter_number']
                        ).select_for_update(nowait=True).exists()
                        
                    data = request.data
                    files = request.FILES
                same_address = data.get('same_address') == 'on'
                required_fields = [
                    'full_name', 'date_of_birth', 'gender', 'contact', 'adhar_number', 'pan_number', 'voter_number',
                    'address_line_1', 'state', 'post_code',
                    'loan_category', 'loan_amount', 'tenure_months', 'loan_purpose', 'interest_rate', 'emi_amount',
                ]
                required_file_fields = [
                    'id_proof', 'income_proof', 'photo', 'signature', 'collaterol'
                ]
                if not same_address:
                    required_fields.extend(['current_address_line_1', 'current_state', 'current_post_code', 'residential_proof_type'])
                    required_file_fields.append('residential_proof_file')
                errors = {}
                for f in required_fields:
                    if f in required_file_fields:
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
                    loan_amount_decimal = Decimal(str(data.get('loan_amount', '')))
                except (TypeError, ValueError, InvalidOperation):
                    errors['loan_amount'] = 'Loan amount must be a number.'
                try:
                    interest_instance = LoanInterest.objects.get(interest_id=data['interest_rate']) if data.get('interest_rate') else None
                except LoanInterest.DoesNotExist:
                    errors['interest_rate'] = 'Invalid interest rate.'
                try:
                    emi_amount_decimal = Decimal(str(data.get('emi_amount', '')))
                except (TypeError, ValueError, InvalidOperation):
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
                # Validate ForeignKeys
                loan_category_instance = None
                interest_instance = None
                tenure_instance = None
                if not errors:
                    try:
                        loan_category_instance = LoanCategory.objects.get(category_id=data['loan_category'])
                    except LoanCategory.DoesNotExist:
                        errors['loan_category'] = 'Invalid loan category.'
                    try:
                        interest_instance = LoanInterest.objects.get(interest_id=data['interest_rate']) if data.get('interest_rate') else None
                    except LoanInterest.DoesNotExist:
                        errors['interest_rate'] = 'Invalid interest rate.'
                    try:
                        tenure_instance = LoanTenure.objects.get(tenure_id=data['tenure_months'])
                    except (LoanTenure.DoesNotExist, ValueError, TypeError):
                        errors['tenure_months'] = 'Invalid loan tenure.'
                # Set rate_of_interest_decimal from interest_instance
                rate_of_interest_decimal = interest_instance.rate_of_interest if interest_instance else None
                # Check required document files
                required_doc_files = ['id_proof', 'income_proof', 'photo', 'signature']
                missing_files = [f for f in required_doc_files if not files.get(f)]
                if missing_files:
                    errors['documents'] = f'Missing required document files: {", ".join(missing_files)}'
                if errors:
                    return Response({'success': False, 'errors': errors}, status=400)

                # All validation passed, now create objects
                agent_id = request.session.get('agent_id')
                branch_manager_id = request.session.get('branch_manager_id')
                agent = None
                branch = None
                created_by_agent = None
                created_by_branch_manager = None
                if agent_id:
                    agent = Agent.objects.get(agent_id=agent_id)
                    branch = agent.branch
                    created_by_agent = agent
                elif branch_manager_id:
                    branch_manager = BranchManager.objects.get(id=branch_manager_id)
                    branch = branch_manager.branch
                    created_by_branch_manager = branch_manager
                else:
                    return Response({'success': False, 'message': 'Authentication required.'}, status=400)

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
                customer_kwargs = dict(
                    full_name=data['full_name'],
                    date_of_birth=data['date_of_birth'],
                    gender=data['gender'],
                    contact=data['contact'],
                    email=data.get('email'),
                    adhar_number=data['adhar_number'],
                    pan_number=data['pan_number'],
                    voter_number=data['voter_number'],
                    branch=branch,
                )
                if agent:
                    customer_kwargs['agent'] = agent
                customer = CustomerDetail.objects.create(**customer_kwargs)

                loan_application_kwargs = dict(
                    customer=customer,
                    status='pending',
                    branch=branch,
                    rejection_reason='',
                    document_request_reason='',
                )
                if agent_id and agent:
                    loan_application_kwargs['agent'] = agent
                    loan_application_kwargs['created_by_agent'] = created_by_agent
                if branch_manager_id and created_by_branch_manager:
                    loan_application_kwargs['created_by_branch_manager'] = created_by_branch_manager
                loan_application = LoanApplication.objects.create(**loan_application_kwargs)

                # --- Email Notification ---
                try:
                    recipient_list = []
                    # Customer email
                    if customer.email:
                        recipient_list.append(customer.email)
                    # Branch email (from branch object used in loan_application)
                    branch_email = getattr(loan_application.branch, 'email', None)
                    if branch_email:
                        recipient_list.append(branch_email)
                    # HQ email from settings (add to settings if not present)
                    hq_email = getattr(settings, 'HQ_NOTIFICATION_EMAIL', None)
                    if hq_email:
                        recipient_list.append(hq_email)

                    if recipient_list:
                        subject = f"New Loan Application Received - Ref: {loan_application.loan_ref_no}"
                        from django.template.loader import render_to_string
                        from django.core.mail import EmailMultiAlternatives
                        context = {
                            'loan_ref_no': loan_application.loan_ref_no,
                            'customer_name': customer.full_name,
                            'customer_contact': customer.contact,
                            'loan_amount': data.get('loan_amount'),
                            'sub_header': 'New Loan Application Submitted',
                            'purpose_flag': 'loan_application_submitted',
                        }
                        message_text = (
                            "SUNDARAM\n"
                            "=========\n\n"
                            "A new loan application has been submitted.\n\n"
                            f"Reference No: {loan_application.loan_ref_no}\n"
                            f"Customer Name: {customer.full_name}\n"
                            f"Contact Number: {customer.contact}\n"
                            f"Loan Amount Requested: {data.get('loan_amount')}\n"
                        )
                        try:
                            message_html = render_to_string('loan/loan_application_email.html', context)
                        except Exception:
                            message_html = None
                        email = EmailMultiAlternatives(
                            subject,
                            message_text,
                            getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com'),
                            recipient_list,
                        )
                        if message_html:
                            email.attach_alternative(message_html, "text/html")
                        email.send(fail_silently=True)

                except Exception as e:
                    import traceback
                    print("[Email Send Error]", traceback.format_exc())
                # --- End Email Notification ---

                # # --- Email Notification ---
                # try:
                #     recipient_list = []
                #     # Customer email
                #     if customer.email:
                #         recipient_list.append(customer.email)
                #     # Branch email (from branch object used in loan_application)
                #     branch_email = getattr(loan_application.branch, 'email', None)
                #     if branch_email:
                #         recipient_list.append(branch_email)
                #     # HQ email from settings (add to settings if not present)
                #     hq_email = getattr(settings, 'HQ_NOTIFICATION_EMAIL', None)
                #     if hq_email:
                #         recipient_list.append(hq_email)

                #     if recipient_list:
                #         subject = f"New Loan Application Received - Ref: {loan_application.loan_ref_no}"
                #         message = "SUNDARAM\n"
                #         message += "=========\n\n"
                #         message += "A new loan application has been received.\n\n"
                #         message += f"Reference No: {loan_application.loan_ref_no}\n"
                #         message += f"Customer Name: {customer.full_name}\n"
                #         message += f"Contact Number: {customer.contact}\n"
                #         message += f"Loan Amount Requested: {data.get('loan_amount')}\n"
                #         send_mail(
                #             subject,
                #             message,
                #             getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com'),
                #             recipient_list,
                #             fail_silently=True,
                #         )
                # except Exception as e:
                #     import traceback
                #     print("[Email Send Error]", traceback.format_exc())
                # # --- End Email Notification ---

                customer.loan_application = loan_application
                customer.save()
                address_kwargs = dict(
                    loan_application=loan_application,
                    customer=customer,
                    address_line_1=data['address_line_1'],
                    address_line_2=data.get('address_line_2'),
                    landmark=data.get('landmark'),
                    post_office=data.get('post_office'),
                    city_or_town=data.get('city_or_town'),
                    district=data.get('district'),
                    state=data['state'],
                    country=data.get('country', 'India'),
                    post_code=data['post_code'],
                    current_address_line_1=current_address_line_1,
                    current_address_line_2=current_address_line_2,
                    current_landmark=data.get('current_landmark'),
                    current_post_office=data.get('current_post_office'),
                    current_city_or_town=data.get('current_city_or_town'),
                    current_district=data.get('current_district'),
                    current_state=current_state,
                    current_country=data.get('current_country', 'India'),
                    current_post_code=current_post_code,
                    residential_proof_type=data.get('residential_proof_type'),
                    branch=branch
                )
                if agent:
                    address_kwargs['agent'] = agent
                CustomerAddress.objects.create(**address_kwargs)

                loan_detail_kwargs = dict(
                    loan_application=loan_application,
                    loan_category=loan_category_instance,
                    loan_amount=loan_amount_decimal,
                    tenure=tenure_instance,
                    loan_purpose=data['loan_purpose'],
                    interest_rate=interest_instance,
                    emi_amount=emi_amount_decimal,
                    branch=branch
                )
                if agent:
                    loan_detail_kwargs['agent'] = agent
                CustomerLoanDetail.objects.create(**loan_detail_kwargs)

                LoanPeriod.objects.create(
                    loan_application=loan_application,
                    loan_amount=loan_amount_decimal,
                    rate_of_interest=rate_of_interest_decimal,
                    installment_size=emi_amount_decimal,
                    realizable_amount=emi_amount_decimal * Decimal(tenure_instance.value),
                    number_of_installments=tenure_instance.value
                )
                document_kwargs = dict(
                    loan_application=loan_application,
                    id_proof=files.get('id_proof'),
                    income_proof=files.get('income_proof'),
                    photo=files.get('photo'),
                    signature=files.get('signature'),
                    collateral=files.get('collaterol'),
                    residential_proof_file=files.get('residential_proof_file'),
                    branch=branch
                )
                if agent:
                    document_kwargs['agent'] = agent
                CustomerDocument.objects.create(**document_kwargs)
                # If we get here, the transaction was successful
                return Response({
                    'success': True,
                    'message': 'Loan application submitted successfully',
                    'loan_ref_no': loan_application.loan_ref_no,
                    'customer_id': customer.customer_id,
                })
                
            except Exception as e:
                import time
                if 'database is locked' in str(e) and attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                    continue
                    
                # Handle specific database errors
                if isinstance(e, IntegrityError):
                    msg = str(e).lower()
                    if 'adhar_number' in msg:
                        return Response({'success': False, 'message': 'A customer with this Aadhaar number already exists.'}, status=400)
                    if 'pan_number' in msg:
                        return Response({'success': False, 'message': 'A customer with this PAN number already exists.'}, status=400)
                    if 'voter_number' in msg:
                        return Response({'success': False, 'message': 'A customer with this Voter ID already exists.'}, status=400)
                    return Response({'success': False, 'message': 'A database error occurred. Please try again.'}, status=400)
                    
                # Handle operational errors (like database locked)
                if 'database is locked' in str(e):
                    return Response({
                        'success': False, 
                        'message': 'The system is busy processing other requests. Please try again in a moment.'
                    }, status=503)  # 503 Service Unavailable
                    
                # Log other errors
                import traceback
                print(traceback.format_exc())
                return Response({
                    'success': False, 
                    'message': 'An unexpected error occurred. Please try again later.'
                }, status=500)
        
        # This will only be reached if all retries are exhausted without success
        return Response({
            'success': False,
            'message': 'The system is currently busy. Please try again in a few moments.'
        }, status=503)


### --------- after applied form details edit --------- ###    
class LoanApplicationEdit(AgentSessionRequiredMixin, APIView):
    def post(self, request, customer_id, *args, **kwargs):
        agent_id = request.session.get('agent_id')
        if not agent_id:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
        try:
            customer = CustomerDetail.objects.get(customer_id=customer_id)
        except CustomerDetail.DoesNotExist:
            return Response({'detail': 'Customer not found.'}, status=status.HTTP_404_NOT_FOUND)

        # Only allow updating specific fields
        allowed_fields = ['full_name', 'gender', 'date_of_birth', 'contact', 'email', 'adhar_number', 'pan_number', 'voter_number']
        updated = False
        for field in allowed_fields:
            if field in request.data:
                setattr(customer, field, request.data[field])
                updated = True

        if updated:
            customer.save()
            return Response({'success': True, 'message': 'Customer information updated.'}, status=status.HTTP_200_OK)
        else:
            return Response({'detail': 'No valid fields to update.'}, status=status.HTTP_400_BAD_REQUEST)
### --------- after applied form details edit --------- ###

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
            # Special handling for residential proof: check both possible doc_type values
            if doc_type in ['residential_proof', 'residential_proof_file']:
                reupload = DocumentReupload.objects.filter(
                    loan_application=loan_application,
                    document_type__in=['residential_proof', 'residential_proof_file']
                ).order_by('-uploaded_at').first()
            else:
                reupload = DocumentReupload.objects.filter(
                    loan_application=loan_application,
                    document_type=doc_type
                ).order_by('-uploaded_at').first()
            if reupload and reupload.uploaded_file:
                try:
                    return reupload.uploaded_file.url
                except Exception:
                    return None
            return getattr(original_file, 'url', None) if original_file else None

        documents_data = None
        if documents:
            documents_data = {
                'id_proof': get_latest_document(loan_app, 'id_proof', documents.id_proof),
                'income_proof': get_latest_document(loan_app, 'income_proof', documents.income_proof),
                'photo': get_latest_document(loan_app, 'photo', documents.photo),
                'signature': get_latest_document(loan_app, 'signature', documents.signature),
                'collateral': get_latest_document(loan_app, 'collateral', documents.collateral),
                'residential_proof_file': get_latest_document(loan_app, 'residential_proof', documents.residential_proof_file),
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
            'voter_number': customer.voter_number if customer else '',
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


# for category select 
class LoanCategoryListAPI(APIView):
    def get(self, request):
        categories = LoanCategory.objects.filter(is_active=True).order_by('name')
        data = [
            {"id": cat.category_id, "name": cat.name}
            for cat in categories
        ]
        return Response(data)

# for tenure select 
class LoanTenureListAPI(APIView):
    def get(self, request):
        tenures = LoanTenure.objects.filter(is_active=True).order_by('value', 'unit')
        data = [
            {
                "id": tenure.tenure_id,
                "value": tenure.value,
                "unit": tenure.unit,
                "interest_rate": float(tenure.interest_rate.rate_of_interest) if tenure.interest_rate else None,
                "interest_id": tenure.interest_rate.interest_id if tenure.interest_rate else None,
                "display": f"{tenure.value} {tenure.unit} ({tenure.interest_rate.rate_of_interest if tenure.interest_rate else ''}%)"
            }
            for tenure in tenures
        ]
        return Response(data)

# EMI Collect view #

class EmiCollectView(AgentSessionRequiredMixin, TemplateView):
    template_name = 'emi/emi-collection.html'

class EmiCollectionListAPIView(APIView):
    def get(self, request):
        agent_id = request.session.get('agent_id')
       
        emi_collect_qs = (
            EmiAgentAssign.objects
            .select_related(
                'agent',
                'emi',
                'emi__loan_application',
                'emi__loan_application__customer',
                'assigned_by',
                'assigned_by__branch'
            )
            .order_by('installment_date')
        )
        
        if agent_id:
            emi_collect_qs = emi_collect_qs.filter(agent__agent_id=agent_id)

        serializer = EMICollectSerializer(emi_collect_qs, many=True)
        return Response(serializer.data)


# EMI Collect view #

class EmiCollectView(AgentSessionRequiredMixin, TemplateView):
    template_name = 'emi/emi-collection.html'

class EmiCollectionListAPIView(APIView):
    def get(self, request):
        agent_id = request.session.get('agent_id')
       
        emi_collect_qs = (
            EmiAgentAssign.objects
            .select_related(
                'agent',
                'emi',
                'emi__loan_application',
                'emi__loan_application__customer',
                'assigned_by',
                'assigned_by__branch'
            )
            .order_by('installment_date')
        )
        
        if agent_id:
            emi_collect_qs = emi_collect_qs.filter(agent__agent_id=agent_id)

        serializer = EMICollectSerializer(emi_collect_qs, many=True)
        return Response(serializer.data)



class EmiCollectedAPIView(APIView):
    def post(self, request, *args, **kwargs):
        agent_id = request.session.get('agent_id')
        branch_manager_id = request.session.get('branch_manager_id')

        data = request.data
        assignment_id = data.get('assignment_id')
        emi_id = data.get('emi_id')
        loan_ref_no = data.get('loan_ref_no')

        assignment = None
        schedule = None

        # Resolve collector identity
        collected_by_agent = None
        collected_by_branch = None
        # Prioritize branch manager if both IDs exist in session
        if branch_manager_id:
            try:
                manager = BranchManager.objects.select_related('branch').get(id=branch_manager_id)
                collected_by_branch = manager  # store manager, not branch
            except BranchManager.DoesNotExist:
                return Response({'success': False, 'message': 'Branch manager not found in session'}, status=status.HTTP_403_FORBIDDEN)
        elif agent_id:
            try:
                collected_by_agent = Agent.objects.get(agent_id=agent_id)
            except Agent.DoesNotExist:
                return Response({'success': False, 'message': 'Agent not found in session'}, status=status.HTTP_403_FORBIDDEN)
        else:
            return Response({'success': False, 'message': 'Authentication required'}, status=status.HTTP_403_FORBIDDEN)

        # Resolve assignment/schedule depending on who collects
        try:
            if assignment_id:
                assignment = (
                    EmiAgentAssign.objects
                    .select_related('emi', 'emi__loan_application', 'emi__loan_application__branch', 'agent')
                    .get(assignment_id=assignment_id)
                )
                schedule = assignment.emi
            else:
                # Branch flow: allow without assignment_id using emi_id + loan_ref_no
                if not (emi_id and loan_ref_no):
                    return Response({'success': False, 'message': 'emi_id and loan_ref_no are required when assignment_id is not provided'}, status=status.HTTP_400_BAD_REQUEST)
                schedule = (
                    LoanEMISchedule.objects
                    .select_related('loan_application')
                    .get(id=emi_id, loan_application__loan_ref_no=loan_ref_no)
                )
                # Try to find an active assignment for this EMI (optional for branch collections)
                assignment = (
                    EmiAgentAssign.objects
                    .select_related('agent')
                    .filter(emi=schedule, is_active=True)
                    .first()
                )
                if assignment is None:
                    # Fallback to latest assignment if exists (still optional)
                    assignment = (
                        EmiAgentAssign.objects
                        .select_related('agent')
                        .filter(emi=schedule)
                        .order_by('-assigned_at')
                        .first()
                    )
                # Do NOT error if assignment remains None for branch collections
        except EmiAgentAssign.DoesNotExist:
            return Response({'success': False, 'message': 'Assignment not found'}, status=status.HTTP_404_NOT_FOUND)
        except LoanEMISchedule.DoesNotExist:
            return Response({'success': False, 'message': 'EMI schedule not found'}, status=status.HTTP_404_NOT_FOUND)

        # Amounts and payment (default to schedule/assignment values if not provided)
        def d2(val, default):
            # Coerce to Decimal with 2dp rounding; accept strings/numbers, fall back to default
            if val in (None, '', 'null'):
                val = default
            try:
                d = Decimal(str(val))
            except Exception:
                d = Decimal(str(default or 0))
            return d.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        default_amount = getattr(assignment, 'installment_amount', getattr(schedule, 'installment_amount', 0))
        default_principal = getattr(assignment, 'principal_amount', getattr(schedule, 'principal_amount', 0))
        default_interest = getattr(assignment, 'interest_amount', getattr(schedule, 'interest_amount', 0))

        amount_received = d2(data.get('amount_received'), default_amount)
        principal_received = d2(data.get('principal_received'), default_principal)
        interest_received = d2(data.get('interest_received'), default_interest)
        payment_mode = data.get('payment_mode') or 'Cash'
        payment_reference = data.get('payment_reference')
        remarks = data.get('remarks')

        try:
            with transaction.atomic():
                collected = EmiCollectionDetail(
                    assignment=assignment,  # may be None for branch collections
                    emi=schedule,
                    loan_application=schedule.loan_application,
                    amount_received=amount_received,
                    principal_received=principal_received,
                    interest_received=interest_received,
                    payment_mode=payment_mode,
                    payment_reference=payment_reference,
                    remarks=remarks,
                    status='collected'
                )
                if collected_by_agent:
                    collected.collected_by_agent = collected_by_agent
                if collected_by_branch:
                    collected.collected_by_branch = collected_by_branch
                collected.save()
        except Exception as e:
            return Response({'success': False, 'message': f'Failed to save collection: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            'success': True,
            'collected_id': collected.collected_id,
            'emi_id': schedule.id,
            'assignment_id': getattr(assignment, 'assignment_id', None),
            'status': collected.status,
        }, status=status.HTTP_201_CREATED)


class GetEmiCollectionDetailAPI(APIView):
    def get(self, request):
        agent_id = request.session.get('agent_id')
        branch_manager_id = request.session.get('branch_manager_id')

        # Branch manager: return collections for all EMIs under this branch (both agent and branch collections)
        if branch_manager_id:
            try:
                manager = BranchManager.objects.select_related('branch').get(id=branch_manager_id)
            except BranchManager.DoesNotExist:
                return Response({'detail': 'Branch manager not found.'}, status=status.HTTP_403_FORBIDDEN)

            collected_rows = list(
                EmiCollectionDetail.objects
                .filter(
                    loan_application__branch=manager.branch,
                    status__in=['collected', 'verified']
                )
                .values('assignment__assignment_id', 'emi__id', 'status')
                .distinct()
            )
        # Agent: return collections for active assignments for this agent
        elif agent_id:
            assignment_ids = list(
                EmiAgentAssign.objects.filter(agent__agent_id=agent_id, is_active=True)
                .values_list('assignment_id', flat=True)
            )

            if not assignment_ids:
                return Response([])

            collected_rows = list(
                EmiCollectionDetail.objects
                .filter(assignment__assignment_id__in=assignment_ids, status__in=['collected','verified'])
                .values('assignment__assignment_id', 'emi__id', 'status')
                .distinct()
            )
        else:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)

        data = [
            {
                'assignment_id': row['assignment__assignment_id'],
                'emi_id': row['emi__id'],
                'status': row['status']
            }
            for row in collected_rows
        ]
        return Response(data)
