from django.core.management.base import BaseCommand
from accounts.models import Tenant, User
from customer.models import Feature, Room as CustomerRoom, Booking as CustomerBooking, Review, Wishlist
from rooms.models import RoomType as RoomsRoomType, Room as RoomsRoom
from bookings.models import Booking as BookingsBooking
from payments.models import Payment as PaymentsPayment

class Command(BaseCommand):
    help = 'Seeds a default tenant and associates existing data with it'

    def handle(self, *args, **options):
        # 1. Create or get default tenant
        tenant, created = Tenant.objects.get_or_create(
            subdomain='grand',
            defaults={'name': 'Grand Luxury Hotel'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"Created tenant: {tenant.name} (subdomain: {tenant.subdomain})"))
        else:
            self.stdout.write(self.style.WARNING(f"Tenant {tenant.name} already exists"))

        # 2. Update existing Users
        updated_users = User.objects.filter(tenant__isnull=True).update(tenant=tenant)
        self.stdout.write(f"Associated {updated_users} users with {tenant.name}")

        # 3. Update existing Features
        updated_features = Feature.unscoped_objects.filter(tenant__isnull=True).update(tenant=tenant)
        self.stdout.write(f"Associated {updated_features} features with {tenant.name}")

        # 4. Update existing Rooms (Customer App)
        updated_rooms = CustomerRoom.unscoped_objects.filter(tenant__isnull=True).update(tenant=tenant)
        self.stdout.write(f"Associated {updated_rooms} customer rooms with {tenant.name}")

        # 5. Update existing Bookings (Customer App)
        updated_bookings = CustomerBooking.unscoped_objects.filter(tenant__isnull=True).update(tenant=tenant)
        self.stdout.write(f"Associated {updated_bookings} customer bookings with {tenant.name}")

        # 6. Update existing Reviews
        updated_reviews = Review.unscoped_objects.filter(tenant__isnull=True).update(tenant=tenant)
        self.stdout.write(f"Associated {updated_reviews} reviews with {tenant.name}")

        # 7. Update existing Wishlists
        updated_wishlists = Wishlist.unscoped_objects.filter(tenant__isnull=True).update(tenant=tenant)
        self.stdout.write(f"Associated {updated_wishlists} wishlists with {tenant.name}")

        # 8. Update Rooms App models
        updated_roomtypes = RoomsRoomType.unscoped_objects.filter(tenant__isnull=True).update(tenant=tenant)
        self.stdout.write(f"Associated {updated_roomtypes} room types with {tenant.name}")
        updated_rooms_app = RoomsRoom.unscoped_objects.filter(tenant__isnull=True).update(tenant=tenant)
        self.stdout.write(f"Associated {updated_rooms_app} rooms (app) with {tenant.name}")

        # 9. Update Bookings App models
        updated_bookings_app = BookingsBooking.unscoped_objects.filter(tenant__isnull=True).update(tenant=tenant)
        self.stdout.write(f"Associated {updated_bookings_app} bookings (app) with {tenant.name}")

        # 10. Update Payments App models
        updated_payments = PaymentsPayment.unscoped_objects.filter(tenant__isnull=True).update(tenant=tenant)
        self.stdout.write(f"Associated {updated_payments} payments with {tenant.name}")

        self.stdout.write(self.style.SUCCESS("Database successfully seeded and migrated to multi-tenancy!"))

