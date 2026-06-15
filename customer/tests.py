from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model
from customer.models import Room, Booking, UserProfile, Feature, Wishlist

User = get_user_model()

class HotelManagementTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Create a test feature
        self.feature = Feature.objects.create(feature_name="WiFi")
        
        # Create a test room
        self.room = Room.objects.create(
            room_number=101,
            room_description="Luxury suite",
            room_price=2000.00,
            property_rules="No smoking"
        )
        self.room.room_feature.add(self.feature)
        
        # Create users
        self.customer_user = User.objects.create_user(
            username="customer@example.com",
            email="customer@example.com",
            password="testpassword123",
            first_name="John Doe"
        )
        self.profile = UserProfile.objects.create(
            user=self.customer_user,
            phone_number="1234567890",
            role="Customer"
        )

        self.receptionist_user = User.objects.create_user(
            username="receptionist@example.com",
            email="receptionist@example.com",
            password="testpassword123",
            first_name="Jane Staff",
            role="receptionist"
        )
        self.rep_profile = UserProfile.objects.create(
            user=self.receptionist_user,
            phone_number="9876543210",
            role="Receptionist"
        )

    def test_signup(self):
        response = self.client.post(reverse('signup'), {
            'name': 'New User',
            'email': 'newuser@example.com',
            'phone': '9555555555',
            'password': 'newpassword123',
            'confirm_password': 'newpassword123'
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email='newuser@example.com').exists())

    def test_login(self):
        response = self.client.post(reverse('customer_login'), {
            'email': 'customer@example.com',
            'password': 'testpassword123'
        })
        self.assertEqual(response.status_code, 302)

    def test_room_detail(self):
        response = self.client.get(reverse('room_detail', args=[self.room.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Luxury suite")

    def test_room_booking_flow(self):
        # Login customer
        self.client.login(username='customer@example.com', password='testpassword123')
        
        checkin_date = (timezone.now() + timedelta(days=2)).strftime('%Y-%m-%dT12:00')
        checkout_date = (timezone.now() + timedelta(days=5)).strftime('%Y-%m-%dT12:00')
        
        # Book a room
        response = self.client.post(reverse('room_booking'), {
            'room_id': self.room.id,
            'checkin_date': checkin_date,
            'checkout_date': checkout_date
        })
        
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Booking.objects.filter(user=self.customer_user, room=self.room).exists())
        
        # Try overlapping booking
        response_overlap = self.client.post(reverse('room_booking'), {
            'room_id': self.room.id,
            'checkin_date': checkin_date,
            'checkout_date': checkout_date
        })
        # Should redirect back to detail due to overlapping
        self.assertEqual(response_overlap.status_code, 302)

    def test_booking_extension(self):
        self.client.login(username='customer@example.com', password='testpassword123')
        
        checkin_dt = timezone.now() + timedelta(days=1)
        checkout_dt = timezone.now() + timedelta(days=3)
        
        booking = Booking.objects.create(
            user=self.customer_user,
            customer_name="John Doe",
            customer_phone=1234567890,
            customer_email="customer@example.com",
            check_in_date=checkin_dt,
            check_out_date=checkout_dt,
            paid_amount=4000,
            room=self.room,
            status='Reserved'
        )
        
        new_checkout_str = (checkout_dt + timedelta(days=2)).strftime('%Y-%m-%dT12:00')
        response = self.client.post(reverse('extend_booking', args=[booking.id]), {
            'new_checkout_date': new_checkout_str
        })
        
        self.assertEqual(response.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.check_out_date.day, (checkout_dt + timedelta(days=2)).day)

    def test_booking_cancellation(self):
        self.client.login(username='customer@example.com', password='testpassword123')
        
        booking = Booking.objects.create(
            user=self.customer_user,
            customer_name="John Doe",
            customer_phone=1234567890,
            customer_email="customer@example.com",
            check_in_date=timezone.now() + timedelta(days=1),
            check_out_date=timezone.now() + timedelta(days=2),
            paid_amount=2000,
            room=self.room,
            status='Reserved'
        )
        
        response = self.client.post(reverse('cancel_booking', args=[booking.id]))
        self.assertEqual(response.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'Cancelled')

    def test_wishlist(self):
        self.client.login(username='customer@example.com', password='testpassword123')
        
        # Toggle add to wishlist
        response = self.client.post(reverse('toggle_wishlist', args=[self.room.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Wishlist.objects.filter(user=self.customer_user, room=self.room).exists())
        
        # Toggle remove from wishlist
        response = self.client.post(reverse('toggle_wishlist', args=[self.room.id]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Wishlist.objects.filter(user=self.customer_user, room=self.room).exists())

    def test_settings_page(self):
        self.client.login(username='customer@example.com', password='testpassword123')
        response = self.client.get(reverse('settings_page'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Theme Settings")
        # Ensure removed preferences are no longer present
        self.assertNotContains(response, "Notification Preferences")
        self.assertNotContains(response, "Language & Region")

    def test_receptionist_booking_extension(self):
        # Login receptionist
        self.client.login(username='receptionist@example.com', password='testpassword123')
        
        checkin_dt = timezone.now() + timedelta(days=1)
        checkout_dt = timezone.now() + timedelta(days=3)
        
        # Create a walk-in booking (user=None)
        booking = Booking.objects.create(
            customer_name="Walkin Guest",
            customer_phone=9999999999,
            customer_email="walkin@example.com",
            check_in_date=checkin_dt,
            check_out_date=checkout_dt,
            paid_amount=4000,
            room=self.room,
            status='Reserved'
        )
        
        new_checkout_str = (checkout_dt + timedelta(days=2)).strftime('%Y-%m-%dT12:00')
        response = self.client.post(reverse('receptionist_extend_booking', args=[booking.id]), {
            'new_checkout_date': new_checkout_str
        })
        
        self.assertEqual(response.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.check_out_date.day, (checkout_dt + timedelta(days=2)).day)

    def test_receptionist_booking_extension_collision(self):
        # Login receptionist
        self.client.login(username='receptionist@example.com', password='testpassword123')
        
        checkin_dt = timezone.now() + timedelta(days=1)
        checkout_dt = timezone.now() + timedelta(days=3)
        
        # Create a walk-in booking to extend
        booking1 = Booking.objects.create(
            customer_name="Walkin Guest",
            customer_phone=9999999999,
            customer_email="walkin@example.com",
            check_in_date=checkin_dt,
            check_out_date=checkout_dt,
            paid_amount=4000,
            room=self.room,
            status='Reserved'
        )
        
        # Create a conflicting booking on the same room starting on day 4
        Booking.objects.create(
            customer_name="Conflicting Guest",
            customer_phone=8888888888,
            customer_email="conflict@example.com",
            check_in_date=timezone.now() + timedelta(days=4),
            check_out_date=timezone.now() + timedelta(days=6),
            paid_amount=4000,
            room=self.room,
            status='Reserved'
        )
        
        # Try extending first booking to day 5 (overlaps with day 4 start)
        new_checkout_str = (timezone.now() + timedelta(days=5)).strftime('%Y-%m-%dT12:00')
        response = self.client.post(reverse('receptionist_extend_booking', args=[booking1.id]), {
            'new_checkout_date': new_checkout_str
        })
        
        self.assertEqual(response.status_code, 302)
        booking1.refresh_from_db()
        # Should NOT be extended
        self.assertEqual(booking1.check_out_date.day, checkout_dt.day)


