from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, get_user_model
User = get_user_model()
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from .models import Room, Booking, UserProfile, Review, Wishlist
from .forms import SignupForm, LoginForm
import re
from django.utils import timezone
from datetime import timedelta, date

def home(request):
    if request.user.is_authenticated:
        if hasattr(request.user, 'is_receptionist') and request.user.is_receptionist():
            return redirect('receptionist_dashboard')
        elif hasattr(request.user, 'is_admin') and request.user.is_admin():
            return redirect('admin_dashboard')
    rooms = Room.objects.all()[:6]  # Show only 6 featured rooms on home page
    
    from .models import Wishlist
    wishlist_room_ids = set(
        Wishlist.objects.filter(user=request.user).values_list('room_id', flat=True)
    ) if request.user.is_authenticated else set()
    
    return render(request, 'customer/home.html', {
        'rooms': rooms,
        'wishlist_room_ids': wishlist_room_ids
    })

def room_list(request):
    """
    Fully functional room listing with:
    - Free-text search (room number, description, feature names)
    - Price range filter (min_price, max_price)
    - Feature/amenity filter (multi-select via feature ids)
    - Sort (price_asc, price_desc, room_number)
    - Real availability detection (rooms with no active/reserved bookings)
    """
    from django.db.models import Q, Min, Max
    from .models import Feature

    # ── Retrieve active filter params ──────────────────────────────────────
    q           = request.GET.get('q', '').strip()
    min_price   = request.GET.get('min_price', '')
    max_price   = request.GET.get('max_price', '')
    features    = request.GET.getlist('features')   # list of feature ids
    sort        = request.GET.get('sort', 'default')
    avail_only  = request.GET.get('available', '')  # 'on' to show only available

    rooms = Room.objects.all().prefetch_related('room_feature')

    # ── Search query ────────────────────────────────────────────────────────
    if q:
        rooms = rooms.filter(
            Q(room_number__icontains=q) |
            Q(room_description__icontains=q) |
            Q(room_feature__feature_name__icontains=q)
        ).distinct()

    # ── Price range ─────────────────────────────────────────────────────────
    try:
        if min_price:
            rooms = rooms.filter(room_price__gte=float(min_price))
        if max_price:
            rooms = rooms.filter(room_price__lte=float(max_price))
    except ValueError:
        pass

    # ── Feature / amenity filter ─────────────────────────────────────────────
    if features:
        for fid in features:
            try:
                rooms = rooms.filter(room_feature__id=int(fid))
            except ValueError:
                pass
        rooms = rooms.distinct()

    # ── Sort ─────────────────────────────────────────────────────────────────
    sort_map = {
        'price_asc':    'room_price',
        'price_desc':   '-room_price',
        'room_asc':     'room_number',
    }
    rooms = rooms.order_by(sort_map.get(sort, 'room_number'))

    # ── Annotate real availability ────────────────────────────────────────────
    from .models import Booking
    from django.utils import timezone as tz
    now = tz.now()
    occupied_room_ids = set(
        Booking.objects.filter(
            status__in=['Reserved', 'Allocated'],
            check_in_date__lte=now,
            check_out_date__gt=now,
        ).values_list('room_id', flat=True)
    )

    # Attach is_available flag to each room
    rooms_with_status = []
    for room in rooms:
        room.is_available = room.id not in occupied_room_ids
        rooms_with_status.append(room)

    # ── Filter available only ─────────────────────────────────────────────────
    if avail_only == 'on':
        rooms_with_status = [r for r in rooms_with_status if r.is_available]

    # ── Get all features for sidebar filter ──────────────────────────────────
    all_features = Feature.objects.all().order_by('feature_name')

    # ── Price bounds for range slider ─────────────────────────────────────────
    price_bounds = Room.objects.aggregate(min=Min('room_price'), max=Max('room_price'))
    price_min_bound = int(price_bounds['min'] or 0)
    price_max_bound = int(price_bounds['max'] or 10000)

    wishlist_room_ids = set(
        Wishlist.objects.filter(user=request.user).values_list('room_id', flat=True)
    ) if request.user.is_authenticated else set()

    context = {
        'rooms': rooms_with_status,
        'all_features': all_features,
        'total_count': len(rooms_with_status),
        # Preserve filter state for template
        'q': q,
        'min_price': min_price,
        'max_price': max_price,
        'selected_features': [int(f) for f in features if f.isdigit()],
        'sort': sort,
        'avail_only': avail_only,
        'price_min_bound': price_min_bound,
        'price_max_bound': price_max_bound,
        'wishlist_room_ids': wishlist_room_ids,
    }
    return render(request, 'customer/room_list.html', context)




def room_detail(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    reviews = room.reviews.all().order_by('-created_at')
    
    if request.method == 'POST' and 'submit_review' in request.POST:
        if request.user.is_authenticated:
            rating = request.POST.get('rating', 5)
            comment = request.POST.get('comment', '')
            Review.objects.create(room=room, user=request.user, rating=rating, comment=comment)
            return redirect('room_detail', room_id=room_id)
    
    # Calculate smart date defaults (last vacate next day)
    latest_booking = Booking.objects.filter(room=room, status__in=['Reserved', 'Allocated']).order_by('-check_out_date').first()
    if latest_booking:
        default_checkin_dt = latest_booking.check_out_date + timedelta(days=1)
    else:
        default_checkin_dt = timezone.now()
        
    default_checkout_dt = default_checkin_dt + timedelta(days=1)
    default_checkin = default_checkin_dt.strftime('%Y-%m-%dT12:00')
    default_checkout = default_checkout_dt.strftime('%Y-%m-%dT12:00')
    
    is_wishlisted = False
    if request.user.is_authenticated:
        from .models import Wishlist
        is_wishlisted = Wishlist.objects.filter(user=request.user, room=room).exists()

    context = {
        'room': room,
        'reviews': reviews,
        'default_checkin': default_checkin,
        'default_checkout': default_checkout,
        'is_wishlisted': is_wishlisted
    }
    return render(request, 'customer/room_detail.html', context)


def about_us(request):
    return render(request, 'customer/about.html')

def signup(request):
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name']
            email = form.cleaned_data['email']
            phone = form.cleaned_data['phone']
            password = form.cleaned_data['password']

            user = User.objects.create_user(username=email, email=email, password=password, first_name=name, tenant=request.tenant)
            UserProfile.objects.create(user=user, phone_number=phone, role='Customer')
            login(request, user, backend='accounts.backends.EmailBackend')
            
            next_url = request.GET.get('next') or request.POST.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('home')
    else:
        form = SignupForm()

    return render(request, 'customer/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            user = authenticate(request, username=email, password=password)
            if user is not None:
                login(request, user)
                if user.is_admin() or user.is_receptionist():
                    return redirect('dashboard_redirect')
                next_url = request.GET.get('next') or request.POST.get('next')
                if next_url:
                    return redirect(next_url)
                return redirect('home')
            else:
                form.add_error(None, "Invalid credentials.")
    else:
        form = LoginForm()
    return render(request, 'customer/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('home')

@login_required
def booking(request):
    rooms = Room.objects.all()
    return render(request, 'customer/bookin_page.html', {'rooms': rooms})

@login_required
def room_booking(request):
    if request.method == 'POST':
        from customer.forms import CustomerBookingForm
        form = CustomerBookingForm(request.POST)
        room_id = request.POST.get('room_id')
        room = get_object_or_404(Room, id=room_id) if room_id else None

        if form.is_valid():
            room = form.cleaned_data['room_id']
            dt_in = form.cleaned_data['checkin_date']
            dt_out = form.cleaned_data['checkout_date']

            profile = UserProfile.objects.filter(user=request.user).first()
            phone = profile.phone_number if profile else ""
            
            try:
                phone_num = int(re.sub(r'\D', '', str(phone)))
            except ValueError:
                phone_num = 0

            days = (dt_out - dt_in).days
            if days < 1:
                days = 1
                
            total_amount = int(days * room.room_price)

            try:
                Booking.objects.create(
                    user=request.user,
                    customer_name=request.user.first_name or request.user.username,
                    customer_phone=phone_num,
                    customer_email=request.user.email or "guest@example.com",
                    check_in_date=dt_in,
                    check_out_date=dt_out,
                    paid_amount=total_amount,
                    advance_paid=0,
                    room=room,
                    status='Reserved',
                    tenant=request.tenant
                )
                messages.success(request, f"Room {room.room_number} booked successfully!")
                return redirect('my_bookings')
            except Exception as e:
                messages.error(request, f"Booking failed: {e}")
                return redirect('room_detail', room_id=room.id if room else 1)
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{error}")
            return redirect('room_detail', room_id=room.id if room else 1)
            
    return redirect('home')

from django.contrib import messages

@login_required
def my_bookings(request):
    active_bookings = Booking.objects.filter(user=request.user, status__in=['Reserved', 'Allocated']).order_by('-check_in_date')
    past_bookings = Booking.objects.filter(user=request.user, status__in=['Completed', 'Cancelled']).order_by('-check_in_date')
    return render(request, 'customer/my_bookings.html', {
        'active_bookings': active_bookings,
        'past_bookings': past_bookings
    })

@login_required
def profile_view(request):
    if hasattr(request.user, 'is_receptionist') and request.user.is_receptionist():
        return redirect('receptionist_dashboard')
    elif hasattr(request.user, 'is_admin') and request.user.is_admin():
        return redirect('admin_dashboard')

    from django.contrib.auth import update_session_auth_hash
    from .models import Wishlist, Booking
    from django.utils import timezone as tz
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'update_profile':
            name = request.POST.get('name', '').strip()
            if name:
                request.user.first_name = name
                request.user.save()
                messages.success(request, "Your name has been updated successfully!")
            else:
                messages.error(request, "Name cannot be empty.")
        elif action == 'change_password':
            password = request.POST.get('password', '')
            confirm_password = request.POST.get('confirm_password', '')
            if password and password == confirm_password:
                request.user.set_password(password)
                request.user.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, "Your password has been changed successfully!")
            else:
                messages.error(request, "Passwords do not match or are empty.")
        return redirect('profile_view')

    # Fetch wishlisted rooms and count
    wishlist_items = Wishlist.objects.filter(user=request.user).select_related('room')
    wishlist_rooms = [item.room for item in wishlist_items]
    wishlist_count = len(wishlist_rooms)

    # Booking Statistics
    total_bookings = Booking.objects.filter(user=request.user).count()
    active_bookings_count = Booking.objects.filter(user=request.user, status__in=['Reserved', 'Allocated']).count()
    completed_bookings_count = Booking.objects.filter(user=request.user, status='Completed').count()

    # Booking History
    booking_history = Booking.objects.filter(user=request.user).order_by('-check_in_date')

    # Current Booking Status
    current_booking = Booking.objects.filter(user=request.user, status__in=['Reserved', 'Allocated']).order_by('check_in_date').first()

    # Annotate real availability status for wishlist rooms
    now = tz.now()
    occupied_room_ids = set(
        Booking.objects.filter(
            status__in=['Reserved', 'Allocated'],
            check_in_date__lte=now,
            check_out_date__gt=now,
        ).values_list('room_id', flat=True)
    )
    for room in wishlist_rooms:
        room.is_available = room.id not in occupied_room_ids

    return render(request, 'customer/profile.html', {
        'wishlist_rooms': wishlist_rooms,
        'wishlist_count': wishlist_count,
        'total_bookings': total_bookings,
        'active_bookings_count': active_bookings_count,
        'completed_bookings_count': completed_bookings_count,
        'booking_history': booking_history,
        'current_booking': current_booking
    })


@login_required
def wishlist_view(request):
    from .models import Wishlist, Booking
    from django.utils import timezone as tz
    
    wishlist_items = Wishlist.objects.filter(user=request.user).select_related('room')
    wishlist_rooms = [item.room for item in wishlist_items]
    
    now = tz.now()
    occupied_room_ids = set(
        Booking.objects.filter(
            status__in=['Reserved', 'Allocated'],
            check_in_date__lte=now,
            check_out_date__gt=now,
        ).values_list('room_id', flat=True)
    )
    for room in wishlist_rooms:
        room.is_available = room.id not in occupied_room_ids
        
    return render(request, 'customer/wishlist.html', {
        'wishlist_rooms': wishlist_rooms
    })



@login_required
def toggle_wishlist(request, room_id):
    from django.http import JsonResponse
    from .models import Wishlist
    room = get_object_or_404(Room, id=room_id)
    wishlist_item = Wishlist.objects.filter(user=request.user, room=room)
    if wishlist_item.exists():
        wishlist_item.delete()
        action = 'removed'
    else:
        Wishlist.objects.create(user=request.user, room=room)
        action = 'added'
    return JsonResponse({'status': 'success', 'action': action})


from django.shortcuts import get_object_or_404
from datetime import datetime

@login_required
def extend_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    
    if booking.status in ['Completed', 'Cancelled']:
        messages.error(request, "You cannot extend a completed or cancelled booking.")
        return redirect('my_bookings')
        
    if request.method == 'POST':
        new_checkout_str = request.POST.get('new_checkout_date', '').strip()
        if not new_checkout_str:
            messages.error(request, "Please select a valid new check-out date.")
            return redirect('my_bookings')
            
        try:
            if 'T' in new_checkout_str:
                new_checkout = datetime.fromisoformat(new_checkout_str)
            else:
                new_checkout = datetime.strptime(new_checkout_str, "%Y-%m-%d")
                
            if timezone.is_aware(booking.check_out_date):
                new_checkout = timezone.make_aware(new_checkout, timezone.get_current_timezone())
        except ValueError:
            messages.error(request, "Invalid date format.")
            return redirect('my_bookings')
            
        if new_checkout <= booking.check_out_date:
            messages.error(request, "The new check-out date must be after your current check-out date.")
            return redirect('my_bookings')
            
        # Check if any other customer has booked the same room in the extension interval
        overlapping_bookings = Booking.objects.filter(
            room=booking.room,
            status__in=['Reserved', 'Allocated']
        ).exclude(id=booking.id).filter(
            check_in_date__lt=new_checkout,
            check_out_date__gt=booking.check_out_date
        )
        
        if overlapping_bookings.exists():
            messages.error(request, f"Sorry, Room {booking.room.room_number} cannot be extended to the selected date/time because it has already been booked by another guest for that period.")
        else:
            booking.check_out_date = new_checkout
            booking.paid_amount = booking.calculate_amout()
            booking.save()
            messages.success(request, f"Your stay in Room {booking.room.room_number} has been extended successfully to {booking.check_out_date.strftime('%B %d, %Y, %I:%M %p')}.")
            
    return redirect('my_bookings')


def handler403(request, exception=None):
    return render(request, '403.html', status=403)


def handler404(request, exception=None):
    return render(request, '404.html', status=404)


@login_required
def settings_view(request):
    if hasattr(request.user, 'is_receptionist') and request.user.is_receptionist():
        return redirect('receptionist_dashboard')
    elif hasattr(request.user, 'is_admin') and request.user.is_admin():
        return redirect('admin_dashboard')
    return render(request, 'customer/settings.html')


@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.status == 'Reserved':
        booking.status = 'Cancelled'
        booking.save()
        messages.success(request, f"Booking #{booking.id} has been cancelled successfully.")
    else:
        messages.error(request, "This booking cannot be cancelled.")
    return redirect('my_bookings')


from django.http import JsonResponse
from datetime import datetime

def room_availability(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    checkin_str = request.GET.get('checkin')
    checkout_str = request.GET.get('checkout')

    if not checkin_str or not checkout_str:
        return JsonResponse({"status": "Invalid parameters"}, status=400)

    try:
        if 'T' in checkin_str:
            dt_in = datetime.fromisoformat(checkin_str)
        else:
            dt_in = datetime.strptime(checkin_str, "%Y-%m-%d")

        if 'T' in checkout_str:
            dt_out = datetime.fromisoformat(checkout_str)
        else:
            dt_out = datetime.strptime(checkout_str, "%Y-%m-%d")

        if timezone.is_aware(timezone.now()):
            dt_in = timezone.make_aware(dt_in, timezone.get_current_timezone())
            dt_out = timezone.make_aware(dt_out, timezone.get_current_timezone())
    except Exception:
        return JsonResponse({"status": "Invalid date format"}, status=400)

    # Check for overlapping bookings
    overlapping = Booking.unscoped_objects.filter(
        room=room,
        status__in=['Reserved', 'Allocated']
    ).filter(
        check_in_date__lt=dt_out,
        check_out_date__gt=dt_in
    ).order_by('check_out_date')

    if overlapping.exists():
        first_overlap = overlapping.first()
        if first_overlap.status == 'Allocated':
            return JsonResponse({"status": "Already Booked"})
        else:
            return JsonResponse({
                "status": "Reserved Until",
                "until_date": first_overlap.check_out_date.strftime("%d-%m-%Y %I:%M %p")
            })

    return JsonResponse({"status": "Available"})
