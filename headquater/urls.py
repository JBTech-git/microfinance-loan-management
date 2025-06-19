from django.urls import path
from .views import (
    HQDashboardView, HQHomeView, HQLogin, HQLogoutView, ProfileView, RoleManagementView,
    register_role_user, user_list, create_role, edit_role, role_list, edit_user,
    permission_denied_view, get_user_data, delete_user
)

app_name = 'hq'

handler403 = permission_denied_view

urlpatterns = [
    path('dashboard/', HQDashboardView.as_view(), name='dashboard'),
    path('', HQLogin.as_view(), name='login'),
    path('login/', HQLogin.as_view(), name='login'),
    path('logout/', HQLogoutView.as_view(), name='logout'),
    path('profile/', ProfileView.as_view(), name='profile'),
    
    path('role-management/', RoleManagementView.as_view(), name='role_management'),
    path('roles/', role_list, name='role_list'),
    path('roles/create/', create_role, name='create_role'),
    path('roles/<int:role_id>/edit/', edit_role, name='edit_role'),
    
    path('users/', user_list, name='user_management'),
    path('users/register/', register_role_user, name='register_role_user'),
    path('users/<int:user_id>/edit/', edit_user, name='edit_user'),
    path('users/<int:user_id>/data/', get_user_data, name='get_user_data'),
    path('users/<int:user_id>/delete/', delete_user, name='delete_user'),
]