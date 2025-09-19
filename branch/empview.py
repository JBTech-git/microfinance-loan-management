from django.shortcuts import render, redirect, get_object_or_404
from .models import BranchRole, BranchPermission, BranchEmployee
from django.contrib.auth.decorators import login_required
from branch.decorators import branch_permission_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q
from django.contrib import messages
from .forms import BranchEmployeeForm, BranchRoleForm

# Create your views here.
@branch_permission_required('branch.view_employee')
def employee_list(request):
    loggedin_branch = request.session.get('logged_user_branch_id')
    employees = BranchEmployee.objects.filter(branch=loggedin_branch)
    return render(request, 'rbac/employee_list.html', {'employees': employees})

@branch_permission_required('branch.add_employee')
def employee_create(request):
    # Get the logged-in user's branch
    loggedin_branch_id = request.session.get('logged_user_branch_id')
    loggedin_user_id = request.session.get('logged_user_id')
    
    if not loggedin_branch_id or not loggedin_user_id:
        messages.error(request, 'User session information is missing. Please log in again.')
        return redirect('login')  # Replace with your login URL

    if request.method == 'POST':
        form = BranchEmployeeForm(request.POST)
        if form.is_valid():
            try:
                employee = form.save(commit=False)
                employee.branch_id = loggedin_branch_id
                employee.is_manager = False
                employee.created_by = loggedin_user_id
                employee.save()
                messages.success(request, 'Employee created successfully!')
                return redirect('branch:employee_list')
            except Exception as e:
                messages.error(request, f'Error creating employee: {str(e)}')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = BranchEmployeeForm(initial={'branch': loggedin_branch_id})
    
    # Filter roles to only show roles from the current branch
    form.fields['role'].queryset = BranchRole.objects.filter(branch_id=loggedin_branch_id)
    
    context = {
        'form': form,
        'title': 'Create New Employee'
    }
    return render(request, 'rbac/employee_form.html', context)

@branch_permission_required('branch.change_employee')
def employee_edit(request):
    return render(request, 'rbac/employee_form.html')

@branch_permission_required('branch.view_employee')
def employee_detail(request):
    return render(request, 'rbac/employee_detail.html')