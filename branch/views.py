from django.shortcuts import render, redirect
from django.views.generic import TemplateView
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.contrib import messages
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.contrib.auth.hashers import check_password
from .models import BranchManager
from .decorators import branch_manager_required

# Create your views here.

def branch_home(request):
    """Home view that redirects based on authentication status"""
    # Check if branch manager is logged in
    branch_manager_id = request.session.get('branch_manager_id')
    
    if branch_manager_id:
        # Check if branch manager still exists and is active
        try:
            branch_manager = BranchManager.objects.get(
                id=branch_manager_id, 
                is_active=True
            )
            # Redirect to dashboard
            return redirect('branch:dashboard')
        except BranchManager.DoesNotExist:
            # Branch manager no longer exists, clear session
            request.session.flush()
    
    # Not authenticated, redirect to login
    return redirect('branch:login')

def branch_login(request):
    """Login view for branch managers"""
    # If already logged in, redirect to dashboard
    branch_manager_id = request.session.get('branch_manager_id')
    if branch_manager_id:
        try:
            branch_manager = BranchManager.objects.get(
                id=branch_manager_id, 
                is_active=True
            )
            return redirect('branch:dashboard')
        except BranchManager.DoesNotExist:
            request.session.flush()
    
    if request.method == 'POST':
        email = request.POST.get('username')  # Using email as username
        password = request.POST.get('password')
        
        try:
            # Check if branch manager exists with this email
            branch_manager = BranchManager.objects.get(email=email, is_active=True)
            
            # Check password using Django's check_password function
            if check_password(password, branch_manager.password):
                # Create a session for the branch manager
                request.session['branch_manager_id'] = branch_manager.id
                request.session['branch_manager_email'] = branch_manager.email
                request.session['branch_id'] = branch_manager.branch.branch_id
                
                # Redirect to dashboard or next URL
                next_url = request.POST.get('next', reverse('branch:dashboard'))
                return redirect(next_url)
            else:
                messages.error(request, 'Invalid email or password.')
        except BranchManager.DoesNotExist:
            messages.error(request, 'Invalid email or password.')
    
    return render(request, 'branch/login.html')

def branch_logout(request):
    """Logout view for branch managers"""
    # Clear session data
    request.session.flush()
    messages.success(request, 'You have been logged out successfully.')
    return redirect('branch:login')

@method_decorator(branch_manager_required, name='dispatch')
class BranchDashboardView(TemplateView):
    template_name = 'branch/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add branch manager info to context
        branch_manager_id = self.request.session.get('branch_manager_id')
        if branch_manager_id:
            try:
                branch_manager = BranchManager.objects.get(id=branch_manager_id)
                context['branch_manager'] = branch_manager
                context['branch'] = branch_manager.branch
            except BranchManager.DoesNotExist:
                pass
        return context

@method_decorator(branch_manager_required, name='dispatch')
class BranchProfileView(TemplateView):
    template_name = 'branch/profile.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add branch manager info to context
        branch_manager_id = self.request.session.get('branch_manager_id')
        if branch_manager_id:
            try:
                branch_manager = BranchManager.objects.get(id=branch_manager_id)
                context['branch_manager'] = branch_manager
                context['branch'] = branch_manager.branch
            except BranchManager.DoesNotExist:
                pass
        return context