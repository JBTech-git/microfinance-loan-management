from django.contrib import admin
from .models import Role, Headquarters, Branch

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'created_at', 'updated_at')
    search_fields = ('name', 'description')
    list_filter = ('created_at', 'updated_at')
    filter_horizontal = ('permissions',)
    ordering = ('name',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description')
        }),
        ('Permissions', {
            'fields': ('permissions',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Headquarters)
class HeadquartersAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'role', 'is_active', 'is_headquater_admin')
    search_fields = ('username', 'email', 'phone_number')
    list_filter = ('is_active', 'is_headquater_admin', 'role')
    filter_horizontal = ('groups', 'user_permissions')
    fieldsets = (
        ('Basic Information', {
            'fields': ('username', 'email', 'password')
        }),
        ('Contact Information', {
            'fields': ('phone_number', 'address')
        }),
        ('Role & Permissions', {
            'fields': ('role', 'is_headquater_admin', 'is_active', 'groups', 'user_permissions')
        }),
    )

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('branch_id', 'branch_name', 'address_line_1', 'address_line_2', 'contact_number', 'email', 'manager_id', 'status', 'created_at', 'updated_at', 'created_by')
    search_fields = ('branch_id', 'branch_name', 'address_line_1', 'address_line_2', 'contact_number', 'email', 'manager_id', 'created_by__username')
    list_filter = ('status', 'created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Branch Information', {
            'fields': ('branch_id', 'branch_name', 'address_line_1', 'address_line_2', 'contact_number', 'email', 'manager_id', 'status', 'created_by')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
