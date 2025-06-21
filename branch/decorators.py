from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages
from functools import wraps

def branch_manager_required(view_func):
    """
    Decorator to check if user is authenticated as a branch manager.
    If not authenticated, redirect to login page.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        # Check if branch manager is logged in via session
        branch_manager_id = request.session.get('branch_manager_id')
        
        if not branch_manager_id:
            # Not logged in, redirect to login with next parameter
            messages.warning(request, 'Please log in to access this page.')
            return redirect(f"{reverse('branch:login')}?next={request.path}")
        
        # Check if branch manager still exists and is active
        try:
            from .models import BranchManager
            branch_manager = BranchManager.objects.get(
                id=branch_manager_id, 
                is_active=True
            )
            # Add branch manager to request for easy access
            request.branch_manager = branch_manager
            return view_func(request, *args, **kwargs)
        except BranchManager.DoesNotExist:
            # Branch manager no longer exists or is inactive
            request.session.flush()
            messages.error(request, 'Your account is no longer active. Please contact headquarters.')
            return redirect('branch:login')
    
    return _wrapped_view 