from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import TemplateView, CreateView, FormView, View
from django.contrib.auth.views import LoginView, PasswordResetView, PasswordResetConfirmView, PasswordChangeView
from django.urls import reverse_lazy
from django.contrib.auth import login, authenticate
from django.urls import reverse_lazy
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.http import JsonResponse
from .models import Headquarters, Role, Branch
from .forms import HeadquartersRegistrationForm, HQPasswordChangeForm, RoleUserRegistrationForm, RoleForm, UserEditForm, BranchForm
from django.contrib.auth.mixins import LoginRequiredMixin
from .decorators import (
    require_super_admin, require_user_management_access, require_role_management_access,
    require_create_user_permission, require_edit_user_permission, require_delete_user_permission,
    require_branch_management_access
)
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseForbidden
from django.views.decorators.http import require_http_methods

@method_decorator(login_required(login_url='hq:login'), name='dispatch')
class HQDashboardView(TemplateView):
    template_name = 'hq/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user'] = self.request.user
        
        # Add permission context for template
        # Django superuser has all permissions
        if self.request.user.is_superuser:
            context['is_super_admin'] = True
            context['can_access_user_management'] = True
            context['can_access_role_management'] = True
            context['can_create_users'] = True
            context['can_edit_users'] = True
            context['can_delete_users'] = True
        elif isinstance(self.request.user, Headquarters):
            context['is_super_admin'] = self.request.user.is_super_admin()
            context['can_access_user_management'] = self.request.user.can_access_user_management()
            context['can_access_role_management'] = self.request.user.can_access_role_management()
            context['can_create_users'] = self.request.user.can_create_users()
            context['can_edit_users'] = self.request.user.can_edit_users()
            context['can_delete_users'] = self.request.user.can_delete_users()
        
        return context

class HQHomeView(TemplateView):
    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('hq:dashboard')
        return redirect('hq:login')

class ProfileView(TemplateView):
    template_name = 'hq/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user'] = self.request.user
        return context

class HQLogin(LoginView):
    template_name = 'hq/login.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        return reverse_lazy('hq:dashboard')
    
    def get(self, request, *args, **kwargs):
        # Ensure CSRF token is available
        return super().get(request, *args, **kwargs)
    
    def form_valid(self, form):
        user = form.get_user()
        # Check if user is a superuser or a headquarters user
        if user.is_superuser or isinstance(user, Headquarters):
            # Django superuser has full access
            if user.is_superuser:
                return super().form_valid(form)
            # For Headquarters users, check if they are admin
            if isinstance(user, Headquarters) and not user.is_headquater_admin:
                messages.error(self.request, "You must be a headquarters admin to access this page.")
                return self.form_invalid(form)
            return super().form_valid(form)
        messages.error(self.request, "You must log in with a headquarters account or be a superuser.")
        return self.form_invalid(form)

    def form_invalid(self, form):
        """If the form is invalid, render the invalid form."""
        messages.error(self.request, 'Invalid username or password. Please try again.')
        return super().form_invalid(form)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def render_to_response(self, context, **response_kwargs):
        # Ensure CSRF token is available in the response
        return super().render_to_response(context, **response_kwargs)

## for role management ##
@method_decorator(require_role_management_access, name='dispatch')
class RoleManagementView(LoginRequiredMixin, View):
    template_name = 'rollmanage/role_management.html'

    def get(self, request):
        form = RoleForm()
        roles = Role.objects.all()
        return render(request, self.template_name, {
            'form': form,
            'roles': roles
        })

    def post(self, request):
        form = RoleForm(request.POST)
        if form.is_valid():
            role = form.save()
            messages.success(request, f'Role {role.name} has been created successfully.')
            return redirect('hq:role_management')
        roles = Role.objects.all()
        return render(request, self.template_name, {
            'form': form,
            'roles': roles
        })

def permission_denied_view(request, exception=None):
    return render(request, 'hq/403.html', {
        'title': 'Access Denied',
        'message': str(exception) if exception else 'You do not have permission to access this page.'
    }, status=403)

def check_headquarters_admin(user):
    if not isinstance(user, Headquarters):
        raise PermissionDenied(
            "You must be a headquarters user to access this page. "
            "Please contact the administrator to convert your account."
        )
    if not user.is_headquater_admin:
        raise PermissionDenied(
            "You must be a headquarters admin to access this page. "
            "Please contact the administrator to grant you admin privileges."
        )

@require_super_admin
def create_role(request):
    if request.method == 'POST':
        form = RoleForm(request.POST)
        if form.is_valid():
            role = form.save()
            messages.success(request, f'Role {role.name} has been created successfully.')
            return redirect('hq:role_list')
    else:
        form = RoleForm()
    
    return render(request, 'headquater/role_form.html', {
        'form': form,
        'title': 'Create New Role'
    })

@require_super_admin
def edit_role(request, role_id):
    role = get_object_or_404(Role, id=role_id)
    if request.method == 'POST':
        form = RoleForm(request.POST, instance=role)
        if form.is_valid():
            form.save()
            messages.success(request, f'Role {role.name} has been updated successfully.')
            return redirect('hq:role_list')
    else:
        form = RoleForm(instance=role)
    
    return render(request, 'headquater/role_form.html', {
        'form': form,
        'title': f'Edit Role: {role.name}'
    })

@require_role_management_access
def role_list(request):
    roles = Role.objects.all()
    return render(request, 'hq/role_list.html', {
        'roles': roles,
        'title': 'Role List'
    })

## for user management ##
@require_user_management_access
def user_list(request):
    users = Headquarters.objects.all().select_related('role')
    roles = Role.objects.all()
    return render(request, 'userAuth/user.html', {
        'users': users,
        'roles': roles,
        'title': 'User List'
    })

@require_create_user_permission
def register_role_user(request):
    if request.method == 'POST':
        form = RoleUserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'User {user.username} has been registered successfully.')
            
            # Check if it's an AJAX request
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'User {user.username} has been registered successfully.',
                    'redirect_url': reverse_lazy('hq:user_management')
                })
            return redirect('hq:user_management')
        else:
            # If form is invalid and it's an AJAX request, return JSON response
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                })
            # For regular form submission, render the form with errors
            return render(request, 'hq/register_role_user.html', {
                'form': form,
                'title': 'Register New User'
            })
    else:
        form = RoleUserRegistrationForm()
    
    return render(request, 'hq/register_role_user.html', {
        'form': form,
        'title': 'Register New User'
    })

@require_edit_user_permission
def edit_user(request, user_id):
    user = get_object_or_404(Headquarters, id=user_id)
    if request.method == 'POST':
        form = UserEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, f'User {user.username} has been updated successfully.')
            
            # Check if it's an AJAX request
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'User {user.username} has been updated successfully.',
                    'redirect_url': reverse_lazy('hq:user_management')
                })
            return redirect('hq:user_management')
        else:
            # If form is invalid and it's an AJAX request, return JSON response
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                })
            # For regular form submission, render the form with errors
            return render(request, 'hq/register_role_user.html', {
                'form': form,
                'title': f'Edit User: {user.username}'
            })
    else:
        form = UserEditForm(instance=user)
    
    return render(request, 'hq/register_role_user.html', {
        'form': form,
        'title': f'Edit User: {user.username}'
    })

@require_edit_user_permission
def get_user_data(request, user_id):
    """Get user data for edit modal via AJAX"""
    user = get_object_or_404(Headquarters, id=user_id)
    roles = Role.objects.all()
    
    user_data = {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'phone_number': user.phone_number or '',
        'address': user.address or '',
        'role_id': user.role.id if user.role else '',
        'is_active': user.is_active,
    }
    
    roles_data = [{'id': role.id, 'name': role.name} for role in roles]
    
    return JsonResponse({
        'success': True,
        'user': user_data,
        'roles': roles_data
    })

@require_delete_user_permission
def delete_user(request, user_id):
    """Delete user via AJAX"""
    user = get_object_or_404(Headquarters, id=user_id)
    
    # Prevent deleting the current user
    if user == request.user:
        return JsonResponse({
            'success': False,
            'message': 'You cannot delete your own account.'
        })
    
    # Prevent deleting superusers (optional security measure)
    if user.is_superuser and not request.user.is_superuser:
        return JsonResponse({
            'success': False,
            'message': 'You cannot delete superuser accounts.'
        })
    
    try:
        username = user.username
        user.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'User {username} has been deleted successfully.',
            'redirect_url': reverse_lazy('hq:user_management')
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error deleting user: {str(e)}'
        })

## for branch management ##
@require_branch_management_access
def branch_list(request):
    branches = Branch.objects.all()
    form = BranchForm()  # Create a new form instance
    return render(request, 'branch/branch.html', {
        'branches': branches,
        'form': form,  # Add form to context
        'title': 'Branch List'
    })
    
@require_branch_management_access
def register_branch(request):
    try:
        if request.method == 'POST':
            form = BranchForm(request.POST)
            
            if not request.user.is_superuser:
                return JsonResponse({
                    'success': False,
                    'message': 'Only superusers can create branches.',
                    'error': 'User not authorized'
                }, status=403)
                
            if form.is_valid():
                try:
                    # Pass the user as created_by to the form's save method
                    branch = form.save(commit=True, created_by=request.user)
                    
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f'Branch {branch.branch_name} has been created successfully.',
                            'redirect_url': reverse_lazy('hq:branch_management')
                        })
                    
                    messages.success(request, f'Branch {branch.branch_name} has been created successfully.')
                    return redirect('hq:branch_management')
                except Exception as e:
                    logger = logging.getLogger(__name__)
                    logger.error(f'Error saving branch: {str(e)}')
                    
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Failed to save branch. Please try again.',
                            'error': str(e)
                        }, status=500)
                    
                    messages.error(request, 'Failed to save branch. Please try again.')
                    return render(request, 'branch/branch.html', {
                        'form': form,
                        'title': 'Create New Branch'
                    })
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                # Return form errors as JSON
                return JsonResponse({
                    'success': False,
                    'message': 'Please correct the errors below:',
                    'errors': form.errors.as_json()
                }, status=400)
            
            messages.error(request, 'Please correct the errors below.')
            return render(request, 'branch/branch.html', {
                'form': form,
                'title': 'Create New Branch'
            })
            
        form = BranchForm()
        return render(request, 'branch/branch.html', {
            'form': form,
            'title': 'Create New Branch'
        })
    except Exception as e:
        # Log the error for debugging
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f'Error in branch registration: {str(e)}')
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': 'An unexpected error occurred. Please try again.',
                'error': str(e)
            }, status=500)
        
        messages.error(request, 'An unexpected error occurred. Please try again.')
        return render(request, 'branch/branch.html', {
            'form': form,
            'title': 'Create New Branch'
        })

@require_branch_management_access
def get_branch_data(request, branch_id):
    """Get branch data for edit modal via AJAX"""
    branch = get_object_or_404(Branch, pk=branch_id)
    branch_data = {
        'branch_id': branch.branch_id,
        'branch_name': branch.branch_name,
        'address_line_1': branch.address_line_1 or '',
        'address_line_2': branch.address_line_2 or '',
        'contact_number': branch.contact_number or '',
        'email': branch.email or '',
        'manager_id': branch.manager_id if branch.manager_id else '',
        'status': branch.status,
    }
    return JsonResponse({'success': True, 'branch': branch_data})

@require_http_methods(["GET", "POST"])
@require_branch_management_access
def edit_branch(request, branch_id):
    branch = get_object_or_404(Branch, pk=branch_id)
    if request.method == 'POST':
        form = BranchForm(request.POST, instance=branch)
        if form.is_valid():
            form.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'Branch {branch.branch_name} has been updated successfully.',
                    'redirect_url': str(reverse_lazy('hq:branch_management'))
                })
            messages.success(request, f'Branch {branch.branch_name} has been updated successfully.')
            return redirect('hq:branch_management')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Please correct the errors below:',
                    'errors': form.errors.as_json()
                }, status=400)
            return render(request, 'branch/branch_edit_form.html', {'form': form, 'branch': branch})
    else:
        form = BranchForm(instance=branch)
        return render(request, 'branch/branch_edit_form.html', {'form': form, 'branch': branch})

@require_branch_management_access
def delete_branch(request, branch_id):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid request method.'}, status=405)
    branch = get_object_or_404(Branch, pk=branch_id)
    try:
        branch_name = branch.branch_name
        branch.delete()
        return JsonResponse({
            'success': True,
            'message': f'Branch {branch_name} has been deleted successfully.',
            'redirect_url': str(reverse_lazy('hq:branch_management'))
        })
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error deleting branch: {str(e)}'})
