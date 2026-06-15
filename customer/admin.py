from django.contrib import admin
from .models import Room, Booking, Feature, Review, UserProfile
from hotel_management.tenant_utils import TenantAdmin

@admin.register(Room)
class RoomAdmin(TenantAdmin):
    list_display = ['room_number', 'room_price', 'room_description']
    search_fields = ['room_number']

@admin.register(Booking)
class BookingAdmin(TenantAdmin):
    list_display = ['customer_name', 'room', 'check_in_date', 'check_out_date', 'status', 'paid_amount']
    list_filter = ['status', 'check_in_date']
    search_fields = ['customer_name', 'customer_email', 'room__room_number']

@admin.register(Feature)
class FeatureAdmin(TenantAdmin):
    list_display = ['feature_name']

@admin.register(Review)
class ReviewAdmin(TenantAdmin):
    list_display = ['room', 'user', 'rating', 'created_at']
    list_filter = ['rating']

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'phone_number']
    list_filter = ['role']
