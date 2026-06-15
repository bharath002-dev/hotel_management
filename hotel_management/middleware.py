from accounts.models import Tenant
from .tenant_utils import set_current_tenant, clear_current_tenant

class TenantMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        tenant = None

        # 1. Resolve from query param (highest priority for simple developer testing)
        tenant_param = request.GET.get('tenant')
        if tenant_param:
            try:
                tenant = Tenant.objects.get(subdomain=tenant_param)
            except Tenant.DoesNotExist:
                pass

        # 2. Resolve from custom header
        if not tenant:
            tenant_header = request.headers.get('X-Tenant')
            if tenant_header:
                try:
                    tenant = Tenant.objects.get(subdomain=tenant_header)
                except Tenant.DoesNotExist:
                    pass

        # 3. Resolve from subdomain (e.g., grand.localhost:8000 -> grand)
        if not tenant:
            host_parts = request.get_host().split(':')
            host = host_parts[0]
            # Split subdomain if host is a subdomain format
            domain_parts = host.split('.')
            if len(domain_parts) > 2:
                # E.g. grand.localhost or grand.hotelmgmt.com
                subdomain = domain_parts[0]
                try:
                    tenant = Tenant.objects.get(subdomain=subdomain)
                except Tenant.DoesNotExist:
                    pass

        # Attach tenant to request and set in thread-local storage
        request.tenant = tenant
        if tenant:
            set_current_tenant(tenant)
        else:
            # Fallback for authenticated users who are bound to a tenant
            if request.user.is_authenticated and getattr(request.user, 'tenant', None):
                tenant = request.user.tenant
                request.tenant = tenant
                set_current_tenant(tenant)

        try:
            response = self.get_response(request)
        finally:
            clear_current_tenant()

        return response
