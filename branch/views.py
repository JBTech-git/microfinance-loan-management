from django.shortcuts import render
from django.views.generic import TemplateView

# Create your views here.

class BranchDashboardView(TemplateView):
    template_name = 'branch/dashboard.html'
