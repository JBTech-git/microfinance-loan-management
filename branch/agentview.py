from django.shortcuts import render, redirect
from django.views.generic import TemplateView
# from .decorators import branch_manager_required
from agent.models import Agent
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import AgentSerializer
from loan.models import LoanApplication, EmiCollectionDetail, LoanEMISchedule, EmiAgentAssign
from branch.models import BranchEmployee, BranchAccount
from rest_framework.parsers import MultiPartParser, FormParser
from .decorators import branch_permission_required
from django.utils.decorators import method_decorator
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q, Sum, Count
from django.db.models import F


##### for agent ####
@method_decorator(branch_permission_required('view_agent'), name='dispatch')
class AgentListView(TemplateView):
    template_name = 'agent/agent.html'

@method_decorator(branch_permission_required('add_agent'), name='dispatch')
class AgentCreateView(TemplateView):
    template_name = 'agent/agent_create.html'

@method_decorator(branch_permission_required('change_agent'), name='dispatch')
class AgentEditView(TemplateView):
    template_name = 'agent/agent_edit.html'

@method_decorator(branch_permission_required('view_agent'), name='dispatch')
class AgentOverviewView(TemplateView):
    template_name = 'agent/agent_overview.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        agent_id = kwargs.get('agent_id')

        logged_user_id = self.request.session.get('logged_user_id')
        if not logged_user_id:
            context.update({
                'agent': None,
                'performance': None,
                'portfolio': None,
                'collections': None,
                'delinquency': None,
            })
            return context

        try:
            branch_manager = BranchEmployee.objects.get(id=logged_user_id)
        except BranchEmployee.DoesNotExist:
            context.update({
                'agent': None,
                'performance': None,
                'portfolio': None,
                'collections': None,
                'delinquency': None,
            })
            return context

        # Fetch agent scoped to manager's branch
        try:
            agent = Agent.objects.get(agent_id=agent_id, branch=branch_manager.branch)
        except Agent.DoesNotExist:
            context.update({
                'agent': None,
                'performance': None,
                'portfolio': None,
                'collections': None,
                'delinquency': None,
            })
            return context
        context['agent'] = agent
        # Provide branch bank accounts for online deposit selection
        try:
            context['branch_accounts'] = BranchAccount.objects.filter(branch=branch_manager.branch, type='BANK').only('id','bank_name','account_number')
        except Exception:
            context['branch_accounts'] = []

        # Unverified collected amount (collected, not yet verified)
        unverified_total = EmiCollectionDetail.objects.filter(
            collected_by_agent=agent,
            status__in=['collected']
        ).aggregate(total=Sum('amount_received') + Sum('penalty_received'))['total'] or 0
        context['unverified_collected_amount'] = unverified_total

        now = timezone.now()
        today = timezone.localdate()
        thirty_days_ago = now - timedelta(days=30)

        # Get filter parameter (default to 30 days)
        filter_param = self.request.GET.get('filter', '30d')
        if filter_param == '60d':
            days_ago = now - timedelta(days=60)
        elif filter_param == 'all':
            days_ago = None
        elif filter_param == 'custom':
            # For custom filter, clear previous dates and only use newly provided dates
            days_ago = None
            # Clear previous date selections when custom is selected
            start_date_str = None
            end_date_str = None
        else:
            days_ago = thirty_days_ago

        # Get custom date range (only if custom filter is selected and dates are provided)
        if filter_param == 'custom':
            start_date_str = self.request.GET.get('start_date')
            end_date_str = self.request.GET.get('end_date')
        else:
            # For non-custom filters, don't use custom dates
            start_date_str = None
            end_date_str = None

        start_date = None
        end_date = None
        if start_date_str and end_date_str:
            try:
                start_date = timezone.datetime.strptime(start_date_str, '%Y-%m-%d').replace(tzinfo=timezone.get_current_timezone())
                end_date = timezone.datetime.strptime(end_date_str, '%Y-%m-%d').replace(tzinfo=timezone.get_current_timezone()).replace(hour=23, minute=59, second=59)
            except ValueError:
                pass

        # Recent applied loans for this agent (for Recent Activity table)
        recent_loans = LoanApplication.objects.filter(
            agent=agent,
            branch=branch_manager.branch,
        ).order_by('-submitted_at')[:5].values(
            id=F('loan_ref_no'),
            customer_name=F('customer__full_name'),
            loan_amount=F('loan_details__loan_amount'),
            date=F('submitted_at'),
        )
        context['recent_loans'] = recent_loans

        # Portfolio metrics
        # Total loans within the filter period
        total_loans_query = LoanApplication.objects.filter(agent=agent)
        if filter_param == '60d':
            total_loans_query = total_loans_query.filter(submitted_at__gte=now - timedelta(days=60))
        elif filter_param == 'custom' and start_date and end_date:
            total_loans_query = total_loans_query.filter(submitted_at__gte=start_date, submitted_at__lte=end_date)
        else:
            total_loans_query = total_loans_query.filter(submitted_at__gte=thirty_days_ago)
        
        total_loans = total_loans_query.count()
        
        # Active loans (all time, since active status is current)
        active_loans = LoanApplication.objects.filter(
            agent=agent,
            status__in=['approved', 'disbursed', 'branch_approved', 'hq_approved']
        ).count()
        
        # New applications within filter period (same as total loans for now)
        new_apps_count = total_loans

        portfolio = {
            'total_loans': total_loans,
            'active_loans': active_loans,
            'new_apps_30d': new_apps_count,
        }
        context['portfolio'] = portfolio

        # Collections metrics (filter by days_ago if not all or custom)
        # Total collections (all time)
        all_collections = EmiCollectionDetail.objects.filter(collected_by_agent=agent)
        total_collections_count = all_collections.count()
        total_collections_amount = all_collections.aggregate(
            total_amount=Sum('principal_received') + Sum('interest_received') + Sum('penalty_received')
        )['total_amount'] or 0
        
        # Filtered collections for period metrics
        collections_total = EmiCollectionDetail.objects.filter(collected_by_agent=agent)
        if days_ago:
            collections_total = collections_total.filter(collected_at__gte=days_ago)
        if start_date and end_date:
            collections_total = collections_total.filter(collected_at__gte=start_date, collected_at__lte=end_date)

        # Recent Collections (always last 30 days for the table) - Only successful collections
        recent_collections = all_collections.filter(
            collected_at__gte=thirty_days_ago,
            collected=True  # Only show successful collections
        ).order_by('-collected_at')[:5].values(
            'collected_id', 'principal_received', 'interest_received', 'penalty_received', 'collected_at',
            customer_name=F('loan_application__customer__full_name'),
            loan_ref_no=F('loan_application__loan_ref_no')
        ).annotate(collection_amount=F('principal_received') + F('interest_received') + F('penalty_received'))

        collections = {
            'total_count': total_collections_count,
            'total_amount': total_collections_amount,
            '30d_count': collections_total.count(),
            '30d_amount': collections_total.aggregate(
                total_amount=Sum('principal_received') + Sum('interest_received') + Sum('penalty_received')
            )['total_amount'] or 0,
        }
        context['collections'] = collections
        context['recent_collections'] = recent_collections
        context['filter_param'] = filter_param
        context['start_date'] = start_date_str
        context['end_date'] = end_date_str

        # Delinquency metrics (overdue EMIs assigned to agent)
        # Get EMIs assigned to this agent that are overdue and unpaid
        overdue_emis = LoanEMISchedule.objects.filter(
            Q(agent_assignments__agent=agent) &
            Q(installment_date__lt=today)
        ).exclude(collections__collected=True).distinct()
        overdue_emi_count = overdue_emis.count()
        overdue_total_amount = overdue_emis.aggregate(
            total_overdue=Sum('installment_amount')  # Use installment_amount as the scheduled amount
        )['total_overdue'] or 0

        delinquency = {
            'overdue_emi_count': overdue_emi_count,
            'overdue_total_amount': overdue_total_amount,
        }
        context['delinquency'] = delinquency

        # Assigned Loans (EMIs assigned to this agent)
        assigned_loans = EmiAgentAssign.objects.filter(agent=agent).select_related(
            'emi__loan_application__customer'
        ).order_by('-assigned_at')[:10]  # Show recent 10 assignments
        context['assigned_loans'] = assigned_loans

        return context

class AgentCreateAPIView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    def post(self, request, *args, **kwargs):
        try:
            # print('FILES:', request.FILES)
            # print('DATA:', request.data)
            logged_user_id = request.session.get('logged_user_id')
            if not logged_user_id:
                return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
            from branch.models import BranchEmployee
            branch_manager = BranchEmployee.objects.get(id=logged_user_id)
            data = request.data.copy()
            # Set branch to current branch manager's branch
            data['branch'] = branch_manager.branch.pk
            serializer = AgentSerializer(data=data)
            if serializer.is_valid():
                agent = serializer.save()
                # print('Agent created:', agent)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            # print('Serializer errors:', serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            import traceback
            # print('AgentCreateAPIView error:', e)
            traceback.print_exc()
            return Response({'detail': f'Internal server error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class AgentListAPIView(APIView):
    def get(self, request, *args, **kwargs):
        logged_user_id = request.session.get('logged_user_id')
        if not logged_user_id:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
        from branch.models import BranchEmployee
        branch_manager = BranchEmployee.objects.get(id=logged_user_id)
        agents = Agent.objects.filter(branch=branch_manager.branch)
        serializer = AgentSerializer(agents, many=True)
        return Response(serializer.data)

class AgentUpdateAPIView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    def put(self, request, agent_id, *args, **kwargs):
        return self._update(request, agent_id, partial=True)

    def patch(self, request, agent_id, *args, **kwargs):
        return self._update(request, agent_id, partial=True)

    def _update(self, request, agent_id, partial):
        # print('FILES:', request.FILES)
        # print('DATA:', request.data)
        logged_user_id = request.session.get('logged_user_id')
        if not logged_user_id:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_403_FORBIDDEN)
        try:
            agent = Agent.objects.get(agent_id=agent_id)
        except Agent.DoesNotExist:
            return Response({'detail': 'Agent not found.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = AgentSerializer(agent, data=request.data, partial=partial)
        if serializer.is_valid():
            agent = serializer.save()
            # print('Agent updated:', agent)
            return Response(serializer.data, status=status.HTTP_200_OK)
        # print('Serializer errors:', serializer.errors)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
