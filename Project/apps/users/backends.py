from django.contrib.auth import get_user_model

User = get_user_model()


class EmailOrPhoneBackend:
    """
    Custom authentication backend.
    Allows users to log in with either their email address or phone number.
    This completely replaces Django's default auth system per project requirements.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or not password:
            return None

        # figure out if they typed an email or a phone number
        if '@' in username:
            try:
                user = User.objects.get(email=username)
            except User.DoesNotExist:
                return None
        else:
            try:
                user = User.objects.get(phone=username)
            except User.DoesNotExist:
                return None

        if user.check_password(password) and user.is_active:
            return user

        return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
