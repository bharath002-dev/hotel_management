from django.urls import path
from . import views

urlpatterns = [
    # Placeholder URLs
    path('', views.payment_status, name='payment_status'),
]
