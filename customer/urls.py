from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('room/<int:room_id>/', views.room_detail, name='room_detail'),
    path('about/', views.about_us, name='about_us'),
    path('signup/', views.signup, name='signup'),
    path('login/', views.login_view, name='customer_login'),  # changed name to avoid conflict if accounts app has login
    path('logout/', views.logout_view, name='customer_logout'),
    path('booking/', views.booking, name='booking_page'),
    path('room-booking/', views.room_booking, name='room_booking'),
    path('profile/', views.profile_view, name='profile_view'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('my-bookings/extend/<int:booking_id>/', views.extend_booking, name='extend_booking'),
    path('my-bookings/cancel/<int:booking_id>/', views.cancel_booking, name='cancel_booking'),
    path('wishlist/toggle/<int:room_id>/', views.toggle_wishlist, name='toggle_wishlist'),
    path('wishlist/', views.wishlist_view, name='wishlist_page'),
    path('settings/', views.settings_view, name='settings_page'),
    path('room/<int:room_id>/availability/', views.room_availability, name='room_availability_check'),
]

