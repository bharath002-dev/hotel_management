from django.urls import path
from . import views

urlpatterns = [
    # Placeholder URLs
    path('', views.room_list, name='room_list'),
]
