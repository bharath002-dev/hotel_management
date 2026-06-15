from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_redirect, name='dashboard_redirect'),
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/rooms/', views.admin_rooms, name='admin_rooms'),
    path('admin/rooms/delete/<int:room_id>/', views.admin_rooms_delete, name='admin_rooms_delete'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/users/delete/<int:user_id>/', views.admin_users_delete, name='admin_users_delete'),
    path('admin/users/edit/<int:user_id>/', views.admin_user_edit, name='admin_user_edit'),
    path('admin/reports/', views.admin_reports, name='admin_reports'),
    path('admin/bookings/', views.admin_bookings, name='admin_bookings'),
    path('receptionist/', views.receptionist_dashboard, name='receptionist_dashboard'),
    path('customer/', views.customer_dashboard, name='customer_dashboard'),
    path('receptionist/checkin/<int:booking_id>/', views.receptionist_checkin, name='receptionist_checkin'),
    path('receptionist/checkout/<int:booking_id>/', views.receptionist_checkout, name='receptionist_checkout'),
    path('receptionist/cancel/<int:booking_id>/', views.receptionist_cancel_booking, name='receptionist_cancel_booking'),
    path('receptionist/walkin/', views.receptionist_walkin, name='receptionist_walkin'),
    path('receptionist/booking/<int:booking_id>/', views.receptionist_booking_detail, name='receptionist_booking_detail'),
    path('receptionist/booking/verify_id/<int:booking_id>/', views.receptionist_verify_id, name='receptionist_verify_id'),
    path('receptionist/booking/verify_otp/<int:booking_id>/', views.receptionist_verify_otp, name='receptionist_verify_otp'),
    path('receptionist/booking/extend/<int:booking_id>/', views.receptionist_extend_booking, name='receptionist_extend_booking'),
]
