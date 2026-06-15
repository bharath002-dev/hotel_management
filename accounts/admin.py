from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Tenant

@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ['name', 'subdomain', 'created_at']
    search_fields = ['name', 'subdomain']

class CustomUserAdmin(UserAdmin):
    model = User
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Role & Tenant Settings', {'fields': ('role', 'tenant')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Custom Role & Tenant Settings', {'fields': ('role', 'tenant')}),
    )
    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'tenant', 'is_staff']
    list_filter = ['role', 'tenant', 'is_staff', 'is_superuser', 'is_active']

admin.site.register(User, CustomUserAdmin)
