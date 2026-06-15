from django.db import models
from hotel_management.tenant_utils import TenantModel

class RoomType(TenantModel):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price_per_night = models.DecimalField(max_digits=10, decimal_places=2)
    capacity = models.IntegerField(default=1)

    def __str__(self):
        return self.name

class Room(TenantModel):
    ROOM_STATUS_CHOICES = (
        ('available', 'Available'),
        ('occupied', 'Occupied'),
        ('maintenance', 'Under Maintenance'),
    )
    room_number = models.CharField(max_length=20)
    room_type = models.ForeignKey(RoomType, on_delete=models.CASCADE, related_name='rooms')
    status = models.CharField(max_length=20, choices=ROOM_STATUS_CHOICES, default='available')

    class Meta:
        unique_together = ('tenant', 'room_number')

    def __str__(self):
        return f"{self.room_number} - {self.room_type.name}"
