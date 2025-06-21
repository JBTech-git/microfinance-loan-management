from django.urls import path
from .views import (
    BranchDashboardView
)

app_name = 'branch'

# handler403 = permission_denied_view

urlpatterns = [
    path('dashboard/', BranchDashboardView.as_view(), name='dashboard'),
]