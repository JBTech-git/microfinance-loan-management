from django.views.generic import TemplateView
from django.shortcuts import render, redirect
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from agent.models import Agent
from loan.models import LoanApplication
from django.contrib.auth.hashers import check_password
from django.views import View
from agent.decorators import AgentSessionRequiredMixin
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.parsers import MultiPartParser, FormParser
from django.http import JsonResponse

class AgentDashboardView(AgentSessionRequiredMixin, TemplateView):
    template_name = 'agent/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        agent_id = self.request.session.get('agent_id')
        if agent_id:
            # context['agent'] = Agent.objects.get(agent_id=agent_id)
            agent = Agent.objects.get(agent_id=agent_id)
            context['agent'] = agent
            context['submit_loan'] = LoanApplication.objects.filter(agent=agent).count()
            context['reject_loan'] = LoanApplication.objects.filter(agent=agent, status__in=['rejected_by_branch', 'hq_rejected']).count()
        return context

class AgentProfileView(AgentSessionRequiredMixin, TemplateView):
    template_name = 'agent/profile.html'

    # def get_context_data(self, **kwargs):
    #     context = super().get_context_data(**kwargs)
    #     agent_id = self.request.session.get('agent_id')
    #     if agent_id:
    #         context['agent'] = Agent.objects.get(agent_id=agent_id)
    #     return context

# Show login page for GET requests
class AgentLoginPageView(TemplateView):
    template_name = 'agent/login.html'

class AgentLoginAPI(APIView):
    def get(self, request):
        return render(request, 'agent/login.html')

    def post(self, request):
        # Support both JSON and form POST
        email = request.data.get('username') or request.POST.get('username')
        password = request.data.get('password') or request.POST.get('password')
        error_msg = None
        try:
            agent = Agent.objects.get(email=email)
            if check_password(password, agent.password_hash):
                request.session['agent_id'] = agent.agent_id
                # If normal form POST, redirect to dashboard
                if request.content_type.startswith('application/x-www-form-urlencoded') or request.content_type.startswith('multipart/form-data'):
                    return redirect('/agent/dashboard/')
                # If API/AJAX, return JSON
                return Response({'success': True, 'message': 'Login successful', 'redirect': '/agent/dashboard/'})
            else:
                error_msg = 'Invalid credentials'
        except Agent.DoesNotExist:
            error_msg = 'Invalid credentials'
        # If normal form POST, show error on page
        if request.content_type.startswith('application/x-www-form-urlencoded') or request.content_type.startswith('multipart/form-data'):
            return render(request, 'agent/login.html', {'error': error_msg})
        # If API/AJAX, return JSON error
        return Response({'success': False, 'message': error_msg}, status=status.HTTP_401_UNAUTHORIZED)

# Agent logout view
class AgentLogoutView(View):
    def get(self, request):
        request.session.flush()
        return redirect('/agent/login/')

def agent_info_api(request):
    agent_id = request.session.get('agent_id')
    if agent_id:
        try:
            agent = Agent.objects.select_related('branch').get(agent_id=agent_id)
            photo_url = agent.photo.url if agent.photo else None
            id_proof_url = agent.id_proof.url if agent.id_proof else None

            return JsonResponse({
                'success': True,
                'agent': {
                    'agent_id': agent.agent_id,
                    'full_name': agent.full_name,
                    'email': agent.email,
                    'phone': agent.phone,
                    'role': agent.role,
                    'area': agent.area,
                    'status': agent.status,
                    'created_at': agent.created_at,
                    'updated_at': agent.updated_at,
                    'created_by': getattr(agent.created_by, 'id', None),
                    'photo_url': photo_url,
                    'id_proof_url': id_proof_url,
                }
            })
        except Agent.DoesNotExist:
            pass
    return JsonResponse({'success': False, 'error': 'Not logged in'}, status=401)