from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from customer.models import Room, Booking, Feature
from django.db.models import Q
from django.contrib import messages
from accounts.decorators import receptionist_required, admin_required
from accounts.models import User
from django.db.models import Q, Sum, Count
import datetime
import base64
import uuid
import random
import re
from django.core.files.base import ContentFile
from django.core.mail import send_mail
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

@login_required(login_url='/accounts/login/')
def dashboard_redirect(request):
    if request.user.is_admin():
        return redirect('admin_dashboard')
    elif request.user.is_receptionist():
        return redirect('receptionist_dashboard')
    else:
        return redirect('customer_dashboard')

@login_required(login_url='/accounts/login/')
@receptionist_required
def receptionist_dashboard(request):
    now = timezone.now()
    today = now.date()
    
    # Get search queries
    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    date_filter = request.GET.get('date', '').strip()
    
    # Filter bookings based on query, status dropdown, and date
    bookings = Booking.objects.all().order_by('-check_in_date').select_related('room')
    if q:
        bookings = bookings.filter(
            Q(customer_name__icontains=q) | 
            Q(customer_phone__icontains=q) | 
            Q(customer_email__icontains=q)
        )
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    if date_filter:
        bookings = bookings.filter(check_in_date__date=date_filter)
        
    # Pagination
    page = request.GET.get('page', 1)
    paginator = Paginator(bookings, 10) # 10 bookings per page
    try:
        bookings_page = paginator.page(page)
    except PageNotAnInteger:
        bookings_page = paginator.page(1)
    except EmptyPage:
        bookings_page = paginator.page(paginator.num_pages)
    
    # Statistics
    total_rooms = Room.objects.count()
    occupied_rooms_count = Booking.objects.filter(status='Allocated').count()
    available_rooms_count = total_rooms - occupied_rooms_count
    
    today_checkins = Booking.objects.filter(
        Q(check_in_date__date=today) & Q(status='Reserved')
    )

    context = {
        'bookings': bookings_page,
        'total_rooms': total_rooms,
        'occupied_rooms_count': occupied_rooms_count,
        'available_rooms_count': available_rooms_count,
        'today_checkins': today_checkins,
        'query': q,
        'status_filter': status_filter,
        'date_filter': date_filter,
    }
    return render(request, 'receptionist/dashboard.html', context)

@login_required(login_url='/accounts/login/')
@receptionist_required
def receptionist_booking_detail(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    total_cost = booking.calculate_amout()
    amount_paid = booking.paid_amount
    outstanding_amount = max(0, total_cost - amount_paid)
    
    context = {
        'booking': booking,
        'total_cost': total_cost,
        'amount_paid': amount_paid,
        'outstanding_amount': outstanding_amount,
    }
    return render(request, 'receptionist/booking_detail.html', context)

@login_required(login_url='/accounts/login/')
@receptionist_required
def receptionist_verify_id(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if request.method == 'POST':
        # Handle file upload or webcam base64 capture
        id_file = request.FILES.get('id_proof_file')
        id_base64 = request.POST.get('id_proof_base64')
        
        # Check if ID proof is provided
        is_base64_valid = id_base64 and id_base64.startswith('data:image')
        if not id_file and not is_base64_valid:
            messages.error(request, "Please upload an ID proof file or capture a photo using the camera.")
            return redirect('receptionist_booking_detail', booking_id=booking.id)
        
        if is_base64_valid:
            # Save base64 image
            format, imgstr = id_base64.split(';base64,') 
            ext = format.split('/')[-1] 
            file_name = f"id_proof_{booking.id}_{uuid.uuid4().hex[:6]}.{ext}"
            data = ContentFile(base64.b64decode(imgstr), name=file_name)
            booking.id_proof.save(file_name, data, save=True)
        elif id_file:
            booking.id_proof = id_file
            booking.save()
            
        # Generate 6-digit OTP
        otp_code = f"{random.randint(100000, 999999)}"
        booking.otp = otp_code
        booking.save()
        
        # Send OTP email
        subject = 'Verification OTP for your Hotel Access Key'
        message = f'Dear {booking.customer_name},\n\nYour OTP to verify your identity and receive your hotel room access key is: {otp_code}\n\nThank you!'
        from_email = 'no-reply@hotelmgmt.com'
        recipient_list = [booking.customer_email]
        
        try:
            send_mail(subject, message, from_email, recipient_list)
            messages.success(request, f"ID saved. OTP sent to registered email address ({booking.customer_email}). OTP for testing: {otp_code}")
        except Exception as e:
            messages.warning(request, f"ID saved, but failed to send email: {e}. OTP for testing: {otp_code}")
            
    return redirect('receptionist_booking_detail', booking_id=booking.id)

@login_required(login_url='/accounts/login/')
@receptionist_required
def receptionist_verify_otp(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if request.method == 'POST':
        user_otp = request.POST.get('otp_code', '').strip()
        if booking.otp and user_otp == booking.otp:
            # OTP verified successfully
            booking.status = 'Allocated'
            # Generate random hotel room access key
            key = f"KEY-RM{booking.room.room_number}-{uuid.uuid4().hex[:8].upper()}"
            booking.access_key = key
            booking.otp = None # Clear OTP after verification
            booking.save()
            messages.success(request, f"OTP verified successfully! Check-in processed. Access Key Assigned: {key}")
        else:
            messages.error(request, "Invalid OTP code. Please try again.")
            
    return redirect('receptionist_booking_detail', booking_id=booking.id)

@login_required(login_url='/accounts/login/')
@receptionist_required
def receptionist_checkin(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if request.user.is_admin():
        booking.status = 'Allocated'
        key = f"KEY-RM{booking.room.room_number}-{uuid.uuid4().hex[:8].upper()}"
        booking.access_key = key
        booking.save()
        messages.success(request, f"Admin Direct Check-In processed successfully! Access Key Assigned: {key}")
    return redirect('receptionist_booking_detail', booking_id=booking.id)

@login_required(login_url='/accounts/login/')
@receptionist_required
def receptionist_checkout(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.status == 'Allocated':
        booking.status = 'Completed'
        booking.save()
        messages.success(request, f"Checked out {booking.customer_name} from Room {booking.room.room_number}.")
    return redirect('receptionist_dashboard')

@login_required(login_url='/accounts/login/')
@receptionist_required
def receptionist_cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.status in ['Reserved', 'Allocated']:
        booking.status = 'Cancelled'
        booking.save()
        messages.success(request, f"Booking #{booking.id} has been cancelled successfully.")
    else:
        messages.error(request, "This booking cannot be cancelled.")
    
    # Redirect back to referring page or receptionist dashboard
    referer = request.META.get('HTTP_REFERER')
    if referer and 'booking/' in referer:
        return redirect('receptionist_booking_detail', booking_id=booking.id)
    return redirect('receptionist_dashboard')

@login_required(login_url='/accounts/login/')
@receptionist_required
def receptionist_extend_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    
    if booking.status in ['Completed', 'Cancelled']:
        messages.error(request, "You cannot extend a completed or cancelled booking.")
        return redirect('receptionist_booking_detail', booking_id=booking.id)
        
    if request.method == 'POST':
        new_checkout_str = request.POST.get('new_checkout_date', '').strip()
        if not new_checkout_str:
            messages.error(request, "Please select a valid new check-out date.")
            return redirect('receptionist_booking_detail', booking_id=booking.id)
            
        from datetime import datetime
        try:
            if 'T' in new_checkout_str:
                new_checkout = datetime.fromisoformat(new_checkout_str)
            else:
                new_checkout = datetime.strptime(new_checkout_str, "%Y-%m-%d")
                
            if timezone.is_aware(booking.check_out_date):
                new_checkout = timezone.make_aware(new_checkout, timezone.get_current_timezone())
        except ValueError:
            messages.error(request, "Invalid date format.")
            return redirect('receptionist_booking_detail', booking_id=booking.id)
            
        if new_checkout <= booking.check_out_date:
            messages.error(request, "The new check-out date must be after the current check-out date.")
            return redirect('receptionist_booking_detail', booking_id=booking.id)
            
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
            booking.paid_amount = int(booking.calculate_amout())
            booking.save()
            messages.success(request, f"Stay in Room {booking.room.room_number} has been extended successfully to {booking.check_out_date.strftime('%B %d, %Y, %I:%M %p')}.")
            
    return redirect('receptionist_booking_detail', booking_id=booking.id)


@login_required(login_url='/accounts/login/')
@receptionist_required
def receptionist_walkin(request):
    from customer.forms import WalkinBookingForm
    rooms = Room.objects.all()
    if request.method == 'POST':
        form = WalkinBookingForm(request.POST, tenant=request.tenant)
        if form.is_valid():
            room = form.cleaned_data['room_id']
            name = form.cleaned_data['customer_name']
            phone_num = form.cleaned_data['customer_phone']
            email = form.cleaned_data['customer_email']
            dt_in = form.cleaned_data['checkin_date']
            dt_out = form.cleaned_data['checkout_date']
            advance = form.cleaned_data.get('advance_paid') or 0

            days = (dt_out - dt_in).days
            if days < 1:
                days = 1
                
            total_amount = int(days * room.room_price)
            
            booking = Booking.objects.create(
                customer_name=name,
                customer_phone=phone_num,
                customer_email=email,
                check_in_date=dt_in,
                check_out_date=dt_out,
                room=room,
                advance_paid=advance,
                paid_amount=total_amount,
                status='Reserved',
                tenant=request.tenant
            )
            messages.success(request, f"Walk-in booking for Room {room.room_number} created successfully!")
            return redirect('receptionist_booking_detail', booking_id=booking.id)
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{error}")
            
    return render(request, 'receptionist/walkin_booking.html', {'rooms': rooms})

@login_required(login_url='/accounts/login/')
@admin_required
def admin_dashboard(request):
    total_rooms = Room.objects.count()
    occupied_rooms_count = Booking.objects.filter(status='Allocated').count()
    available_rooms_count = total_rooms - occupied_rooms_count
    reserved_rooms_count = Booking.objects.filter(status='Reserved').count()
    
    total_users = User.objects.count()
    total_revenue = Booking.objects.filter(status__in=['Allocated', 'Completed']).aggregate(total=Sum('paid_amount'))['total'] or 0
    
    # Last 6 months analytics
    labels = []
    booking_counts = []
    monthly_revenues = []
    
    today = timezone.now().date()
    for i in range(5, -1, -1):
        year = today.year
        month = today.month - i
        while month <= 0:
            month += 12
            year -= 1
        month_name = datetime.date(year, month, 1).strftime('%b %Y')
        labels.append(month_name)
        
        month_bookings = Booking.objects.filter(check_in_date__year=year, check_in_date__month=month)
        booking_counts.append(month_bookings.count())
        rev = month_bookings.filter(status__in=['Allocated', 'Completed']).aggregate(total=Sum('paid_amount'))['total'] or 0
        monthly_revenues.append(int(rev))
        
    import json
    recent_bookings = Booking.objects.all().order_by('-id')[:8].select_related('room')
    
    active_guests = occupied_rooms_count
    pending_checkins = Booking.objects.filter(status='Reserved', check_in_date__date=today).count()
    pending_checkouts = Booking.objects.filter(status='Allocated', check_out_date__date=today).count()
    occupancy_rate = round((occupied_rooms_count / total_rooms * 100) if total_rooms > 0 else 0, 1)
    
    context = {
        'total_rooms': total_rooms,
        'occupied_rooms_count': occupied_rooms_count,
        'available_rooms': available_rooms_count,
        'available_rooms_count': available_rooms_count,
        'reserved_rooms_count': reserved_rooms_count,
        'total_users': total_users,
        'total_revenue': total_revenue,
        'active_guests': active_guests,
        'pending_checkins': pending_checkins,
        'pending_checkouts': pending_checkouts,
        'occupancy_rate': occupancy_rate,
        'chart_labels': json.dumps(labels),
        'chart_bookings': json.dumps(booking_counts),
        'chart_revenue': json.dumps(monthly_revenues),
        'recent_bookings': recent_bookings,
    }
    return render(request, 'admin_panel/dashboard.html', context)

@login_required(login_url='/accounts/login/')
@admin_required
def admin_bookings(request):
    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    date_filter = request.GET.get('date', '').strip()

    bookings = Booking.objects.all().order_by('-id').select_related('room')
    if q:
        bookings = bookings.filter(
            Q(customer_name__icontains=q) |
            Q(customer_phone__icontains=q) |
            Q(customer_email__icontains=q) |
            Q(room__room_number__icontains=q)
        )
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    if date_filter:
        bookings = bookings.filter(check_in_date__date=date_filter)

    page = request.GET.get('page', 1)
    paginator = Paginator(bookings, 15)
    try:
        bookings_page = paginator.page(page)
    except PageNotAnInteger:
        bookings_page = paginator.page(1)
    except EmptyPage:
        bookings_page = paginator.page(paginator.num_pages)

    context = {
        'bookings': bookings_page,
        'query': q,
        'status_filter': status_filter,
        'date_filter': date_filter,
    }
    return render(request, 'admin_panel/bookings.html', context)

@login_required(login_url='/accounts/login/')
@admin_required
def admin_rooms(request):
    rooms = Room.objects.all().order_by('room_number')
    features = Feature.objects.all()
    
    if request.method == 'POST':
        room_number = request.POST.get('room_number')
        room_price = request.POST.get('room_price')
        room_description = request.POST.get('room_description', '')
        property_rules = request.POST.get('property_rules', 'Standard hotel rules apply. No smoking. No pets.')
        room_image = request.FILES.get('room_image')
        room_image2 = request.FILES.get('room_image2')
        room_image3 = request.FILES.get('room_image3')
        feature_ids = request.POST.getlist('features')
        
        # Validation
        if not room_number or not room_price:
            messages.error(request, "Room number and price are required.")
        elif Room.objects.filter(room_number=room_number).exists():
            messages.error(request, f"Room {room_number} already exists.")
        else:
            try:
                room = Room.objects.create(
                    room_number=room_number,
                    room_price=room_price,
                    room_description=room_description,
                    property_rules=property_rules,
                    room_image=room_image,
                    room_image2=room_image2,
                    room_image3=room_image3
                )
                if feature_ids:
                    room.room_feature.set(feature_ids)
                messages.success(request, f"Room {room_number} added successfully.")
                return redirect('admin_rooms')
            except Exception as e:
                messages.error(request, f"Error creating room: {e}")
                
    context = {
        'rooms': rooms,
        'features': features,
    }
    return render(request, 'admin_panel/rooms.html', context)

@login_required(login_url='/accounts/login/')
@admin_required
def admin_rooms_delete(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    room_number = room.room_number
    room.delete()
    messages.success(request, f"Room {room_number} deleted successfully.")
    return redirect('admin_rooms')

@login_required(login_url='/accounts/login/')
@admin_required
def admin_users(request):
    q = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '').strip()
    
    users = User.objects.all().order_by('-date_joined')
    if q:
        users = users.filter(
            Q(username__icontains=q) |
            Q(email__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q)
        )
    if role_filter:
        users = users.filter(role=role_filter)
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        role = request.POST.get('role', 'receptionist')
        
        if not username or not email or not password:
            messages.error(request, "Username, email, and password are required.")
        elif User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
        elif User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists.")
        else:
            try:
                User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    role=role,
                    tenant=request.tenant
                )
                messages.success(request, f"Account '{username}' registered successfully as {role.capitalize()}.")
                return redirect('admin_users')
            except Exception as e:
                messages.error(request, f"Error registering user: {e}")
                
    context = {
        'users': users,
        'query': q,
        'role_filter': role_filter,
    }
    return render(request, 'admin_panel/users.html', context)

@login_required(login_url='/accounts/login/')
@admin_required
def admin_user_edit(request, user_id):
    edit_user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        role = request.POST.get('role', 'receptionist')
        
        if not username or not email:
            messages.error(request, "Username and email are required.")
        else:
            if User.objects.exclude(id=user_id).filter(username=username).exists():
                messages.error(request, "Username already exists.")
            elif User.objects.exclude(id=user_id).filter(email=email).exists():
                messages.error(request, "Email already exists.")
            else:
                try:
                    edit_user.username = username
                    edit_user.email = email
                    edit_user.first_name = first_name
                    edit_user.last_name = last_name
                    # Prevent admin from changing their own role to something else to avoid locking themselves out
                    if edit_user != request.user:
                        edit_user.role = role
                    if password:
                        edit_user.set_password(password)
                    edit_user.save()
                    messages.success(request, f"User account '{username}' updated successfully.")
                except Exception as e:
                    messages.error(request, f"Error updating user: {e}")
    return redirect('admin_users')

@login_required(login_url='/accounts/login/')
@admin_required
def admin_users_delete(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if user == request.user:
        messages.error(request, "You cannot delete your own account.")
    else:
        username = user.username
        user.delete()
        messages.success(request, f"User '{username}' deleted successfully.")
    return redirect('admin_users')

@login_required(login_url='/accounts/login/')
@admin_required
def admin_reports(request):
    # Retrieve chart payloads
    labels = []
    booking_counts = []
    monthly_revenues = []
    
    today = timezone.now().date()
    for i in range(11, -1, -1): # Last 12 months for reports
        year = today.year
        month = today.month - i
        while month <= 0:
            month += 12
            year -= 1
        month_name = datetime.date(year, month, 1).strftime('%b %Y')
        labels.append(month_name)
        
        month_bookings = Booking.objects.filter(check_in_date__year=year, check_in_date__month=month)
        booking_counts.append(month_bookings.count())
        rev = month_bookings.filter(status__in=['Allocated', 'Completed']).aggregate(total=Sum('paid_amount'))['total'] or 0
        monthly_revenues.append(int(rev))
        
    top_customers = Booking.objects.values('customer_email', 'customer_name').annotate(booking_count=Count('id'), total_spent=Sum('paid_amount')).order_by('-booking_count')[:5]
    popular_rooms = Room.objects.annotate(booking_count=Count('booking')).order_by('-booking_count')[:5]
    
    # Average booking duration
    bookings = Booking.objects.all()
    total_days = 0
    for b in bookings:
        total_days += b.day()
    avg_duration = round(total_days / bookings.count(), 1) if bookings.exists() else 0
    
    # Occupancy rate
    total_rooms = Room.objects.count()
    occupied_rooms = Booking.objects.filter(status='Allocated').count()
    occupancy_rate = round((occupied_rooms / total_rooms) * 100, 1) if total_rooms > 0 else 0
    
    import json
    context = {
        'chart_labels': json.dumps(labels),
        'chart_bookings': json.dumps(booking_counts),
        'chart_revenue': json.dumps(monthly_revenues),
        'top_customers': top_customers,
        'popular_rooms': popular_rooms,
        'avg_duration': avg_duration,
        'occupancy_rate': occupancy_rate,
    }
    return render(request, 'admin_panel/reports.html', context)

@login_required(login_url='/accounts/login/')
def customer_dashboard(request):
    from customer.models import Booking, Wishlist, Room
    
    # Booking statistics
    total_bookings = Booking.objects.filter(user=request.user).count()
    active_bookings = Booking.objects.filter(user=request.user, status__in=['Reserved', 'Allocated']).count()
    completed_bookings = Booking.objects.filter(user=request.user, status='Completed').count()
    
    # Wishlist count
    wishlist_count = Wishlist.objects.filter(user=request.user).count()
    
    # Recent activity (latest 5 bookings)
    recent_bookings = Booking.objects.filter(user=request.user).order_by('-id')[:5].select_related('room')
    
    # Recommended rooms and reward points
    reward_points = completed_bookings * 150
    recommended_rooms = Room.objects.all()[:3]
    
    context = {
        'total_bookings': total_bookings,
        'active_bookings': active_bookings,
        'completed_bookings': completed_bookings,
        'wishlist_count': wishlist_count,
        'recent_bookings': recent_bookings,
        'reward_points': reward_points,
        'recommended_rooms': recommended_rooms,
    }
    return render(request, 'customer/dashboard.html', context)

