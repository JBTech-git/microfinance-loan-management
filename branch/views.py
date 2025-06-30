from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import TemplateView
from django.utils.decorators import method_decorator
from django.contrib import messages
from django.urls import reverse
from django.contrib.auth.hashers import check_password
from django.utils import timezone
from .models import BranchManager
from .decorators import branch_manager_required
from agent.models import Agent
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import AgentSerializer

# Create your views here.

def branch_home(request):
    """Home view that redirects based on authentication status"""
    branch_manager_id = request.session.get('branch_manager_id')
    if branch_manager_id:
        try:
            branch_manager = BranchManager.objects.get(
                id=branch_manager_id, 
                is_active=True
            )
            return redirect('branch:dashboard')
        except BranchManager.DoesNotExist:
            request.session.flush()
    # Redirect to a static login page or frontend login route
    return redirect('/branch/login/')

def branch_login_page(request):
    """Render the branch manager login page (for frontend)"""
    return render(request, 'branch/login.html')

class BranchManagerLoginAPIView(APIView):
    """REST API login for branch managers"""
    def post(self, request, *args, **kwargs):
        email = request.data.get('email')
        password = request.data.get('password')
        if not email or not password:
            return Response({'detail': 'Email and password are required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            branch_manager = BranchManager.objects.get(email=email, is_active=True)
            if check_password(password, branch_manager.password):
                request.session['branch_manager_id'] = branch_manager.id
                request.session['branch_manager_email'] = branch_manager.email
                request.session['branch_id'] = branch_manager.branch.branch_id
                dashboard_url = reverse('branch:dashboard')
                return Response({
                    'detail': 'Login successful',
                    'branch_manager_id': branch_manager.id,
                    'branch_id': branch_manager.branch.branch_id,
                    'redirect_url': dashboard_url
                }, status=status.HTTP_200_OK)
            else:
                return Response({'detail': 'Invalid email or password.'}, status=status.HTTP_401_UNAUTHORIZED)
        except BranchManager.DoesNotExist:
            return Response({'detail': 'Invalid email or password.'}, status=status.HTTP_401_UNAUTHORIZED)

def branch_logout(request):
    """Logout view for branch managers"""
    request.session.flush()
    return redirect('/branch/login/')

@method_decorator(branch_manager_required, name='dispatch')
class BranchDashboardView(TemplateView):
    template_name = 'branch/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add branch manager info to context
        branch_manager_id = self.request.session.get('branch_manager_id')
        if branch_manager_id:
            try:
                branch_manager = BranchManager.objects.get(id=branch_manager_id)
                context['branch_manager'] = branch_manager
                context['branch'] = branch_manager.branch
            except BranchManager.DoesNotExist:
                pass
        return context

@method_decorator(branch_manager_required, name='dispatch')
class BranchProfileView(TemplateView):
    template_name = 'branch/profile.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add branch manager info to context
        branch_manager_id = self.request.session.get('branch_manager_id')
        if branch_manager_id:
            try:
                branch_manager = BranchManager.objects.get(id=branch_manager_id)
                context['branch_manager'] = branch_manager
                context['branch'] = branch_manager.branch
            except BranchManager.DoesNotExist:
                pass
        return context

##### for agent ####
@method_decorator(branch_manager_required, name='dispatch')
class AgentListView(TemplateView):
    template_name = 'agent/agent.html'

@method_decorator(branch_manager_required, name='dispatch')
class AgentCreateView(TemplateView):
    template_name = 'agent/agent_create.html'

@method_decorator(branch_manager_required, name='dispatch')
class AgentEditView(TemplateView):
    template_name = 'agent/agent_edit.html'
class AgentCreateAPIView(APIView):
    def post(self, request, *args, **kwargs):
        try:
            branch_manager_id = request.session.get('branch_manager_id')
            if not branch_manager_id:
                return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
            from branch.models import BranchManager
            branch_manager = BranchManager.objects.get(id=branch_manager_id)
            data = request.data.copy()
            # Set branch to current branch manager's branch
            data['branch'] = branch_manager.branch.pk
            serializer = AgentSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            import traceback
            print('AgentCreateAPIView error:', e)
            traceback.print_exc()
            return Response({'detail': f'Internal server error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class AgentListAPIView(APIView):
    def get(self, request, *args, **kwargs):
        branch_manager_id = request.session.get('branch_manager_id')
        if not branch_manager_id:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
        from branch.models import BranchManager
        branch_manager = BranchManager.objects.get(id=branch_manager_id)
        agents = Agent.objects.filter(branch=branch_manager.branch)
        serializer = AgentSerializer(agents, many=True)
        return Response(serializer.data)

class AgentUpdateAPIView(APIView):
    def put(self, request, agent_id, *args, **kwargs):
        return self._update(request, agent_id, partial=True)

    def patch(self, request, agent_id, *args, **kwargs):
        return self._update(request, agent_id, partial=True)

    def _update(self, request, agent_id, partial):
        branch_manager_id = request.session.get('branch_manager_id')
        if not branch_manager_id:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
        try:
            agent = Agent.objects.get(agent_id=agent_id)
        except Agent.DoesNotExist:
            return Response({'detail': 'Agent not found.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = AgentSerializer(agent, data=request.data, partial=partial)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
@method_decorator(branch_manager_required, name='dispatch')
class PendingApplicationView(TemplateView):
    template_name = 'loan/pending_applications.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Get the current branch manager's branch
        branch_manager_id = self.request.session.get('branch_manager_id')
        if branch_manager_id:
            try:
                from branch.models import BranchManager
                branch_manager = BranchManager.objects.get(id=branch_manager_id)
                branch = branch_manager.branch
                
                # Fetch pending applications for this branch
                from loan.models import CustomerDetail
                applications = CustomerDetail.objects.filter(
                    branch=branch,
                    status__in=['pending', 'document_requested', 'resubmitted']
                ).select_related('agent').prefetch_related('loans').order_by('-submitted_at')
                
                context['applications'] = applications
            except BranchManager.DoesNotExist:
                context['applications'] = []
        else:
            context['applications'] = []
        return context

@method_decorator(branch_manager_required, name='dispatch')
class ApplicationDetailView(TemplateView):
    template_name = 'loan/application_detail.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        customer_id = self.kwargs.get('customer_id')
        
        try:
            from loan.models import CustomerDetail
            customer = CustomerDetail.objects.select_related('agent', 'branch').prefetch_related(
                'loans', 'address', 'documents', 'document_requests', 'document_reuploads', 'document_reviews'
            ).get(customer_id=customer_id)
            context['customer'] = customer
        except CustomerDetail.DoesNotExist:
            context['customer'] = None
            
        return context

class DocumentRequestAPIView(APIView):
    def post(self, request, *args, **kwargs):
        try:
            branch_manager_id = request.session.get('branch_manager_id')
            if not branch_manager_id:
                return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
            
            branch_manager = BranchManager.objects.get(id=branch_manager_id)
            data = request.data
            
            # Validate required fields
            required_fields = ['customer_id', 'document_type', 'reason']
            for field in required_fields:
                if field not in data:
                    return Response({'detail': f'{field} is required.'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Get customer
            from loan.models import CustomerDetail, DocumentRequest
            try:
                customer = CustomerDetail.objects.get(customer_id=data['customer_id'])
            except CustomerDetail.DoesNotExist:
                return Response({'detail': 'Customer not found.'}, status=status.HTTP_404_NOT_FOUND)
            
            # Create document request
            document_request = DocumentRequest.objects.create(
                customer=customer,
                document_type=data['document_type'],
                reason=data['reason'],
                comment=data.get('comment', ''),
                requested_by=branch_manager,
                branch=branch_manager.branch
            )
            
            # Update customer status to document_requested
            customer.status = 'document_requested'
            customer.save()
            
            return Response({
                'success': True,
                'message': 'Document request created successfully',
                'request_id': document_request.id
            }, status=status.HTTP_201_CREATED)
            
        except CustomerDetail.DoesNotExist:
            return Response({'detail': 'Customer not found.'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'detail': f'Internal server error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class DocumentReviewAPIView(APIView):
    def post(self, request, *args, **kwargs):
        try:
            branch_manager_id = request.session.get('branch_manager_id')
            if not branch_manager_id:
                return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
            
            branch_manager = BranchManager.objects.get(id=branch_manager_id)
            data = request.data
            
            # Validate required fields
            required_fields = ['reupload_id', 'decision']
            for field in required_fields:
                if field not in data:
                    return Response({'detail': f'{field} is required.'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Get document reupload
            from loan.models import DocumentReupload, DocumentReview
            try:
                reupload = DocumentReupload.objects.get(id=data['reupload_id'])
            except DocumentReupload.DoesNotExist:
                return Response({'detail': 'Document reupload not found.'}, status=status.HTTP_404_NOT_FOUND)
            
            # Create document review
            review = DocumentReview.objects.create(
                document_reupload=reupload,
                customer=reupload.customer,
                decision=data['decision'],
                review_comment=data.get('review_comment', ''),
                reviewed_by=branch_manager,
                branch=branch_manager.branch
            )
            
            # If decision is to request again, create a new document request
            if data['decision'] == 'request_again':
                from loan.models import DocumentRequest
                DocumentRequest.objects.create(
                    customer=reupload.customer,
                    document_type=reupload.document_type,
                    reason='other',
                    comment=f"Re-requested after review. Previous comment: {data.get('review_comment', '')}",
                    requested_by=branch_manager,
                    branch=branch_manager.branch
                )
            
            return Response({
                'success': True,
                'message': 'Document review completed successfully',
                'review_id': review.id,
                'new_status': reupload.customer.status
            }, status=status.HTTP_201_CREATED)
            
        except BranchManager.DoesNotExist:
            return Response({'detail': 'Branch manager not found.'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'detail': f'Internal server error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ApproveApplicationAPIView(APIView):
    def post(self, request, *args, **kwargs):
        try:
            branch_manager_id = request.session.get('branch_manager_id')
            if not branch_manager_id:
                return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
            
            branch_manager = BranchManager.objects.get(id=branch_manager_id)
            data = request.data
            customer_id = data.get('customer_id')
            if not customer_id:
                return Response({'detail': 'customer_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
            from loan.models import CustomerDetail
            try:
                customer = CustomerDetail.objects.get(customer_id=customer_id)
            except CustomerDetail.DoesNotExist:
                return Response({'detail': 'Customer not found.'}, status=status.HTTP_404_NOT_FOUND)
            customer.status = 'branch_approved'
            customer.save()
            return Response({'success': True, 'new_status': customer.status}, status=status.HTTP_200_OK)
        except BranchManager.DoesNotExist:
            return Response({'detail': 'Branch manager not found.'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'detail': f'Internal server error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class RejectApplicationAPIView(APIView):
    def post(self, request, *args, **kwargs):
        try:
            branch_manager_id = request.session.get('branch_manager_id')
            if not branch_manager_id:
                return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
            branch_manager = BranchManager.objects.get(id=branch_manager_id)
            data = request.data
            customer_id = data.get('customer_id')
            reason = data.get('reason', '')
            if not customer_id:
                return Response({'detail': 'customer_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
            from loan.models import CustomerDetail
            try:
                customer = CustomerDetail.objects.get(customer_id=customer_id)
            except CustomerDetail.DoesNotExist:
                return Response({'detail': 'Customer not found.'}, status=status.HTTP_404_NOT_FOUND)
            customer.status = 'rejected_by_branch'
            customer.branch_rejection_reason = reason
            customer.save()
            # Optionally, store the reason somewhere if needed
            return Response({'success': True, 'new_status': customer.status}, status=status.HTTP_200_OK)
        except BranchManager.DoesNotExist:
            return Response({'detail': 'Branch manager not found.'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'detail': f'Internal server error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


