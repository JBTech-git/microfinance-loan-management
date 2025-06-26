from django.urls import path
from django.views.generic import RedirectView, TemplateView
from .views import (
    AgentDashboardView,
    AgentProfileView,
    AgentLoginAPI,
    AgentLoginPageView,
    AgentLogoutView,
    NewLoanApplication,
)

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
    path('application/', NewLoanApplication.as_view(), name='loan_application')
]