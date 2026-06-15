from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from customer.views import handler404

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('customer.urls')),
    path('accounts/', include('accounts.urls')),
    path('rooms/', include('rooms.urls')),
    path('bookings/', include('bookings.urls')),
    path('payments/', include('payments.urls')),
    path('dashboard/', include('dashboard.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Catch-all to render the custom 404 page even when DEBUG is True
urlpatterns += [
    re_path(r'^.*$', handler404),
]

handler403 = 'customer.views.handler403'
handler404 = 'customer.views.handler404'

