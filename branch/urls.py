from django.urls import path
from django.views.generic import RedirectView, TemplateView
from .views import (
    BranchDashboardView,
    branch_home,
    BranchProfileView,
    AgentCreateAPIView,
    AgentListAPIView,
    AgentUpdateAPIView,
    AgentListView,
    AgentCreateView,
    AgentEditView,
    BranchManagerLoginAPIView,
    branch_login_page,
    branch_logout,
    PendingApplicationView,
    ApplicationDetailView,
    DocumentRequestAPIView,
    DocumentReviewAPIView,
    ApproveApplicationAPIView,
    RejectApplicationAPIView,
)

app_name = 'branch'

# handler403 = permission_denied_view

urlpatterns = [
    # Home route - redirects based on authentication status
    path('', branch_home, name='home'),

    # Login page (frontend)
    path('login/', branch_login_page, name='branch_login_page'),

    # Branch manager logout
    path('logout/', branch_logout, name='branch_logout'),

    # Branch manager login API
    path('api/branch_manager/login/', BranchManagerLoginAPIView.as_view(), name='api_branch_manager_login'),
    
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

    # loan application #

    path('loan-pending/', PendingApplicationView.as_view(), name='loan_pending_application'),
    path('application-detail/<str:customer_id>/', ApplicationDetailView.as_view(), name='application_detail'),
    path('api/document-request/', DocumentRequestAPIView.as_view(), name='api_document_request'),
    path('api/document-review/', DocumentReviewAPIView.as_view(), name='api_document_review'),
    path('api/approve-application/', ApproveApplicationAPIView.as_view(), name='api_approve_application'),
    path('api/reject-application/', RejectApplicationAPIView.as_view(), name='api_reject_application'),
]