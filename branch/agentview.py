from django.shortcuts import render, redirect
from django.views.generic import TemplateView
# from .decorators import branch_manager_required
from agent.models import Agent
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import AgentSerializer
from loan.models import LoanApplication, EmiCollectionDetail
from branch.models import BranchEmployee
from rest_framework.parsers import MultiPartParser, FormParser
from .decorators import branch_permission_required
from django.utils.decorators import method_decorator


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
            context['agent'] = None
            context['performance'] = None
            return context

        try:
            branch_manager = BranchEmployee.objects.get(id=logged_user_id)
        except BranchEmployee.DoesNotExist:
            context['agent'] = None
            context['performance'] = None
            return context

        # Fetch agent scoped to manager's branch
        try:
            agent = Agent.objects.get(agent_id=agent_id, branch=branch_manager.branch)
        except Agent.DoesNotExist:
            agent = None
        context['agent'] = agent

        # Simple performance stats (customize later as needed)
        if agent:
            total_loans = LoanApplication.objects.filter(agent=agent).count()
            total_collections = EmiCollectionDetail.objects.filter(collected_by_agent=agent).count()
            context['performance'] = {
                'total_loans': total_loans,
                'total_collections': total_collections,
            }
        else:
            context['performance'] = None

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
