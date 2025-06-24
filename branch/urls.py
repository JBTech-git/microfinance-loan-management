from django.urls import path
from django.views.generic import RedirectView, TemplateView
from .views import (
    BranchDashboardView,
    branch_login,
    branch_logout,
    branch_home,
    BranchProfileView,
    AgentCreateAPIView,
    AgentListAPIView,
    AgentUpdateAPIView,
    AgentListView,
    AgentCreateView,
    AgentEditView
)

app_name = 'branch'

# handler403 = permission_denied_view

urlpatterns = [
    # Home route - redirects based on authentication status
    path('', branch_home, name='home'),
    
    # Authentication routes
    path('login/', branch_login, name='login'),
    path('logout/', branch_logout, name='logout'),
    
    # Dashboard (requires authentication)
    path('dashboard/', BranchDashboardView.as_view(), name='dashboard'),
    # Profile (requires authentication)
    path('profile/', BranchProfileView.as_view(), name='profile'),
    
    # Agent pages (protected)
    path('agent/', AgentListView.as_view(), name='agent'),
    path('agent/create/', AgentCreateView.as_view(), name='agent_create'),
    path('agent/edit/<int:agent_id>/', AgentEditView.as_view(), name='agent_edit'),
    
    ## Agent API URLs for data submit or fetch ##
    path('api/agent/create/', AgentCreateAPIView.as_view(), name='api_agent_create'),
    path('api/agent/list/', AgentListAPIView.as_view(), name='api_agent_list'),
    path('api/agent/update/<int:agent_id>/', AgentUpdateAPIView.as_view(), name='api_agent_update'),
]