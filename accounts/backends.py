import time
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model

class EmailBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        start_time = time.time()
        UserModel = get_user_model()
        
        user = None
        # O(log N) indexed database lookup (minimum time complexity)
        try:
            user = UserModel.objects.get(email__iexact=username)
        except UserModel.DoesNotExist:
            try:
                user = UserModel.objects.get(username__iexact=username)
            except UserModel.DoesNotExist:
                pass

        if user:
            # Secure password verification
            authenticated = user.check_password(password) and self.user_can_authenticate(user)
        else:
            # Dummy check to equalize response time for non-existent users (prevents timing attacks)
            UserModel().set_password(password)
            authenticated = False

        # Throttles brute force dictionary attacks (minimum 1 second processing time)
        elapsed = time.time() - start_time
        if elapsed < 1.0:
            time.sleep(1.0 - elapsed)

        if authenticated:
            return user
        return None
