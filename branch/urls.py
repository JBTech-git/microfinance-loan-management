from django.urls import path
from django.views.generic import RedirectView
from .views import (
    BranchDashboardView,
    branch_login,
    branch_logout,
    branch_home,
    BranchProfileView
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
]