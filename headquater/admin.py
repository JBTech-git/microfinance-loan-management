from django.contrib import admin
from .models import Role, HeadquarterEmployee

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

@admin.register(HeadquarterEmployee)
class HeadquarterEmployeesAdmin(admin.ModelAdmin):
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
    
    class Meta:
        verbose_name = 'Headquarter Employee'
        verbose_name_plural = 'Headquarter Employees'
