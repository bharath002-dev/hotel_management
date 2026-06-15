import threading
from django.db import models

_thread_locals = threading.local()

def set_current_tenant(tenant):
    _thread_locals.current_tenant = tenant

def get_current_tenant():
    return getattr(_thread_locals, 'current_tenant', None)

def clear_current_tenant():
    if hasattr(_thread_locals, 'current_tenant'):
        del _thread_locals.current_tenant

class TenantManager(models.Manager):
    def get_queryset(self):
        from accounts.models import Tenant
        tenant = get_current_tenant()
        if tenant:
            return super().get_queryset().filter(tenant=tenant)
        return super().get_queryset()

class TenantModel(models.Model):
    # Avoid circular imports by importing inside fields or using string reference
    tenant = models.ForeignKey('accounts.Tenant', on_delete=models.CASCADE, null=True, blank=True, related_name='+')
    objects = TenantManager()
    unscoped_objects = models.Manager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.tenant_id:
            tenant = get_current_tenant()
            if tenant:
                self.tenant = tenant
        super().save(*args, **kwargs)


from django.contrib import admin

class TenantAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        # Admin views should use the unscoped manager so superusers can see everything
        if request.user.is_superuser:
            return self.model.unscoped_objects.all()
        if getattr(request.user, 'tenant', None):
            return self.model.unscoped_objects.filter(tenant=request.user.tenant)
        return self.model.unscoped_objects.all()

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser and getattr(request.user, 'tenant', None):
            obj.tenant = request.user.tenant
        super().save_model(request, obj, form, change)

    def get_fields(self, request, obj=None):
        fields = list(super().get_fields(request, obj))
        if not request.user.is_superuser:
            if 'tenant' in fields:
                fields.remove('tenant')
        return fields

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if not request.user.is_superuser and getattr(request.user, 'tenant', None):
            if hasattr(db_field.remote_field.model, 'tenant') or hasattr(db_field.remote_field.model, 'unscoped_objects'):
                manager = getattr(db_field.remote_field.model, 'unscoped_objects', db_field.remote_field.model.objects)
                kwargs["queryset"] = manager.filter(tenant=request.user.tenant)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if not request.user.is_superuser and getattr(request.user, 'tenant', None):
            if hasattr(db_field.remote_field.model, 'tenant') or hasattr(db_field.remote_field.model, 'unscoped_objects'):
                manager = getattr(db_field.remote_field.model, 'unscoped_objects', db_field.remote_field.model.objects)
                kwargs["queryset"] = manager.filter(tenant=request.user.tenant)
        return super().formfield_for_manytomany(db_field, request, **kwargs)

