from django.urls import path
from django.views.generic import RedirectView, TemplateView
from .views import (
    AgentDashboardView,
    AgentProfileView,
    AgentLoginAPI,
    AgentLoginPageView,
    AgentLogoutView,
)
from loan.views import LoanApplication, NewLoanApplication, NewLoanApplicationAPI, AgentApplicationDetailView, DocumentReuploadAPI, LoanRejectApplication, LoanDocumentRequest, LoanApplicationAPI, LoanDocumentRequestAPI, LoanRejectApplicationAPI, AgentApplicationDetailAPI

app_name = 'agent'

# handler403 = permission_denied_view

urlpatterns = [
    # Show login page for GET, API login for POST
    path('', AgentLoginPageView.as_view(), name='home'),
    path('login/', AgentLoginPageView.as_view(), name='login'),
    path('logout/', AgentLogoutView.as_view(), name='agent_logout'),

    # Dashboard (requires authentication)
    path('dashboard/', AgentDashboardView.as_view(), name='dashboard'),
    path('profile/', AgentProfileView.as_view(), name='profile'),

    # REST API login endpoint
    path('api/login/', AgentLoginAPI.as_view(), name='api_login'),

    # customer loan #
    path('new-application/', NewLoanApplication.as_view(), name='new_application'),

    path('application/', LoanApplication.as_view(), name='loan_applications'),
    path('document-request/', LoanDocumentRequest.as_view(), name='loan_document_request'),
    path('reject-application/', LoanRejectApplication.as_view(), name='loan_reject_application'),
    path('application-detail/<str:customer_id>/', AgentApplicationDetailView.as_view(), name='application_detail'),

    
    path('api/application/', NewLoanApplicationAPI.as_view(), name='api_loan_application'),
    path('api/loan-applications/', LoanApplicationAPI.as_view(), name='api_loan_applications'),
    path('api/document-requests/', LoanDocumentRequestAPI.as_view(), name='api_document_requests'),
    path('api/document-reupload/', DocumentReuploadAPI.as_view(), name='api_document_reupload'),
    path('api/rejected-applications/', LoanRejectApplicationAPI.as_view(), name='api_rejected_applications'),
    path('api/application-detail/<str:customer_id>/', AgentApplicationDetailAPI.as_view(), name='api_application_detail'),
]