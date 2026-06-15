from django.db import models
from django.conf import settings
from hotel_management.tenant_utils import TenantModel

# Create your models here.
class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('Customer', 'Customer'),
        ('Receptionist', 'Receptionist'),
        ('Admin', 'Admin'),
    )
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='Customer')
    phone_number = models.CharField(max_length=15, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.role}"

class Feature(TenantModel):
    feature_name=models.CharField(max_length=50)

    def __str__(self):
        return f'{self.feature_name}'

    class Meta:
        unique_together = ('tenant', 'feature_name')

class Room(TenantModel):
    room_number=models.IntegerField()
    # Downlode Pillow package
    room_image=models.ImageField()
    room_image2 = models.ImageField(null=True, blank=True)
    room_image3 = models.ImageField(null=True, blank=True)
    room_feature=models.ManyToManyField(Feature)
    room_description=models.CharField(max_length=200)
    property_rules = models.TextField(default="Standard hotel rules apply. No smoking. No pets.")
    room_price=models.DecimalField(default=0,max_digits=7,decimal_places=2)

    def __str__(self):
        return f'{self.room_number}'

    class Meta:
        unique_together = ('tenant', 'room_number')

class Review(TenantModel):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.IntegerField(default=5)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review by {self.user.username} for Room {self.room.room_number}"

class Booking(TenantModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    customer_name=models.CharField(max_length=50)
    customer_phone=models.IntegerField()
    customer_email=models.EmailField()
    check_in_date=models.DateTimeField()
    check_out_date=models.DateTimeField()
    paid_amount=models.IntegerField()
    room=models.ForeignKey(Room,on_delete=models.CASCADE)
    
    STATUS_CHOICES = (
        ('Reserved', 'Reserved'),
        ('Allocated', 'Allocated'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Reserved')
    advance_paid = models.IntegerField(default=500)
    id_proof = models.ImageField(upload_to='id_proofs/', null=True, blank=True)
    otp = models.CharField(max_length=6, blank=True, null=True)
    access_key = models.CharField(max_length=50, blank=True, null=True)

    def day(self):
        return (self.check_out_date - self.check_in_date).days
    
    def calculate_amout(self):
        room_amount=self.room.room_price
        days = self.day()
        if days < 1:
            days = 1
        return days * room_amount

    def clean(self):
        super().clean()
        from django.core.exceptions import ValidationError
        from django.utils import timezone
        from datetime import timedelta

        if not self.check_in_date or not self.check_out_date:
            return

        now = timezone.now()

        # Only validate date limits for new reservations
        if not self.pk:
            if self.check_in_date.date() < now.date():
                raise ValidationError({'check_in_date': "Check-in date cannot be in the past."})

            one_year_limit = now + timedelta(days=365)
            if self.check_in_date > one_year_limit:
                raise ValidationError({'check_in_date': "Check-in date cannot be more than 1 year in the future."})

            if self.check_out_date > one_year_limit + timedelta(days=30):
                raise ValidationError({'check_out_date': "Check-out date cannot be more than 1 year in the future."})

        if self.check_out_date <= self.check_in_date:
            raise ValidationError({'check_out_date': "Check-out date must be after the check-in date."})

        # Stay duration limit of 30 days
        if (self.check_out_date - self.check_in_date).days > 30:
            raise ValidationError("Maximum stay duration is 30 days.")

        # Hardened model level overlapping check
        overlapping = Booking.unscoped_objects.filter(
            room=self.room,
            status__in=['Reserved', 'Allocated']
        )
        if self.pk:
            overlapping = overlapping.exclude(pk=self.pk)
        overlapping = overlapping.filter(
            check_in_date__lt=self.check_out_date,
            check_out_date__gt=self.check_in_date
        )
        if overlapping.exists():
            raise ValidationError("This room is already booked for the selected dates.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Wishlist(TenantModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='wishlist')
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='wished_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'room', 'tenant')

    def __str__(self):
        return f"{self.user.username} wants Room {self.room.room_number}"