from django.contrib.auth.decorators import user_passes_test

def customer_required(view_func):
    actual_decorator = user_passes_test(
        lambda u: u.is_authenticated and u.is_customer(),
        login_url='/login/'
    )
    return actual_decorator(view_func)

def receptionist_required(view_func):
    actual_decorator = user_passes_test(
        lambda u: u.is_authenticated and (u.is_receptionist() or u.is_admin()),
        login_url='/login/'
    )
    return actual_decorator(view_func)

def admin_required(view_func):
    actual_decorator = user_passes_test(
        lambda u: u.is_authenticated and u.is_admin(),
        login_url='/login/'
    )
    return actual_decorator(view_func)
