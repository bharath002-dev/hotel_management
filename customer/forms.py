from django import forms
from django.contrib.auth import get_user_model
User = get_user_model()
import re

class SignupForm(forms.Form):
    name = forms.CharField(max_length=50)
    email = forms.EmailField()
    phone = forms.CharField(max_length=10)
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get('name')
        email = cleaned_data.get('email')
        phone = cleaned_data.get('phone')
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match!")

        if name:
            if not re.match(r"^[A-Za-z\s]+$", name):
                self.add_error('name', "Full Name must only contain letters.")

        if phone:
            if len(phone) != 10 or not phone.isdigit() or phone[0] not in ['6', '7', '8', '9']:
                self.add_error('phone', "Invalid Phone Number. Must be 10 digits and start with 6, 7, 8, or 9.")

        if email:
            if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
                self.add_error('email', "Invalid Email Format. Must contain '@' and '.'")
            elif User.objects.filter(email=email).exists():
                self.add_error('email', "User with this email already exists.")

        return cleaned_data

class LoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)
from customer.models import Booking, Room

class WalkinBookingForm(forms.Form):
    room_id = forms.IntegerField()
    customer_name = forms.CharField(max_length=50)
    customer_phone = forms.CharField(max_length=15)
    customer_email = forms.EmailField()
    checkin_date = forms.DateTimeField()
    checkout_date = forms.DateTimeField()
    advance_paid = forms.IntegerField(min_value=0, required=False, initial=500)

    def __init__(self, *args, **kwargs):
        self.tenant = kwargs.pop('tenant', None)
        super().__init__(*args, **kwargs)

    def clean_room_id(self):
        room_id = self.cleaned_data.get('room_id')
        try:
            if self.tenant:
                return Room.unscoped_objects.get(id=room_id, tenant=self.tenant)
            return Room.objects.get(id=room_id)
        except Room.DoesNotExist:
            raise forms.ValidationError("Please select a valid room.")

    def clean_customer_name(self):
        name = self.cleaned_data.get('customer_name')
        if name:
            if not re.match(r"^[A-Za-z\s]+$", name.strip()):
                raise forms.ValidationError("Customer name must only contain letters and spaces.")
        return name.strip()

    def clean_customer_phone(self):
        phone = self.cleaned_data.get('customer_phone')
        cleaned_phone = re.sub(r'\D', '', str(phone or ''))
        if not re.match(r"^[6-9]\d{9}$", cleaned_phone):
            raise forms.ValidationError("Invalid Phone Number. Must be exactly 10 digits and start with 6, 7, 8, or 9.")
        return int(cleaned_phone)

    def clean_customer_email(self):
        email = self.cleaned_data.get('customer_email')
        if email:
            if not re.match(r"[^@]+@[^@]+\.[^@]+", email.strip()):
                raise forms.ValidationError("Invalid Email Format. Must contain '@' and '.'")
        return email.strip()

    def clean(self):
        cleaned_data = super().clean()
        checkin_date = cleaned_data.get('checkin_date')
        checkout_date = cleaned_data.get('checkout_date')
        room = cleaned_data.get('room_id')  # Resolved Room object

        if checkin_date and checkout_date:
            from django.utils import timezone
            now = timezone.now()
            if checkin_date.date() < now.date():
                self.add_error('checkin_date', "Check-in date cannot be in the past.")

            if checkin_date >= checkout_date:
                self.add_error('checkout_date', "Check-out date must be after the check-in date.")

            if (checkout_date - checkin_date).days > 30:
                self.add_error('checkout_date', "Maximum stay duration is 30 days.")

            if room:
                overlapping = Booking.unscoped_objects.filter(
                    room=room,
                    status__in=['Reserved', 'Allocated']
                ).filter(
                    check_in_date__lt=checkout_date,
                    check_out_date__gt=checkin_date
                )
                if overlapping.exists():
                    self.add_error('room_id', "This room is already booked for the selected dates.")

        return cleaned_data


class CustomerBookingForm(forms.Form):
    room_id = forms.IntegerField()
    checkin_date = forms.DateTimeField()
    checkout_date = forms.DateTimeField()

    def clean_room_id(self):
        room_id = self.cleaned_data.get('room_id')
        try:
            return Room.objects.get(id=room_id)
        except Room.DoesNotExist:
            raise forms.ValidationError("Please select a valid room.")

    def clean(self):
        cleaned_data = super().clean()
        checkin_date = cleaned_data.get('checkin_date')
        checkout_date = cleaned_data.get('checkout_date')
        room = cleaned_data.get('room_id')

        if checkin_date and checkout_date:
            from django.utils import timezone
            from datetime import timedelta
            now = timezone.now()

            if checkin_date.date() < now.date():
                self.add_error('checkin_date', "Check-in date cannot be in the past.")

            if checkout_date <= checkin_date:
                self.add_error('checkout_date', "Check-out date must be after the check-in date.")

            if (checkout_date - checkin_date).days > 30:
                self.add_error('checkout_date', "Maximum stay duration is 30 days.")

            one_year_limit = now + timedelta(days=365)
            if checkin_date > one_year_limit:
                self.add_error('checkin_date', "Check-in date cannot be more than 1 year in the future.")

            if checkout_date > one_year_limit + timedelta(days=30):
                self.add_error('checkout_date', "Check-out date cannot be more than 1 year in the future.")

            if room:
                overlapping = Booking.unscoped_objects.filter(
                    room=room,
                    status__in=['Reserved', 'Allocated']
                ).filter(
                    check_in_date__lt=checkout_date,
                    check_out_date__gt=checkin_date
                )
                if overlapping.exists():
                    self.add_error('room_id', "This room is already booked for the selected dates.")

        return cleaned_data



