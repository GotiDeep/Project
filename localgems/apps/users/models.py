from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


class UserManager(BaseUserManager):

    def create_user(self, password, email=None, phone=None, **extra_fields):
        if not email and not phone:
            raise ValueError('Either email or phone is required.')
        if email:
            email = self.normalize_email(email)
        user = self.model(email=email, phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault('role', 'Admin')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(password=password, email=email, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):

    ROLE_CHOICES = [
        ('Admin',  'Admin'),
        ('Talent', 'Talent'),
        ('User',   'User'),
    ]

    ACTIVE_ROLE_CHOICES = [
        ('Talentor', 'Talentor'),
        ('Client',   'Client'),
    ]

    AVATAR_CHOICES = [(i, f'Avatar {i}') for i in range(1, 7)]

    name         = models.CharField(max_length=100)
    email        = models.EmailField(max_length=150, unique=True, null=True, blank=True)
    phone        = models.CharField(max_length=20, unique=True, null=True, blank=True)
    role         = models.CharField(max_length=10, choices=ROLE_CHOICES, default='User')

    # Dual role — one account can be both
    is_talentor  = models.BooleanField(default=False)
    is_client    = models.BooleanField(default=True)
    active_role  = models.CharField(max_length=10, choices=ACTIVE_ROLE_CHOICES, default='Client')

    # Location
    city         = models.CharField(max_length=100, blank=True)
    state        = models.CharField(max_length=100, blank=True)
    country      = models.CharField(max_length=100, blank=True)
    latitude     = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude    = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)

    # Avatar (1–6, no file upload)
    avatar_id    = models.SmallIntegerField(default=1, choices=AVATAR_CHOICES)

    is_verified  = models.BooleanField(default=False)
    is_active    = models.BooleanField(default=True)
    is_staff     = models.BooleanField(default=False)

    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD  = 'email'
    REQUIRED_FIELDS = ['name']

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.name or self.email or self.phone

    @property
    def avatar_url(self):
        return f'/static/images/avatars/avatar_{self.avatar_id}.svg'

    def switch_role(self):
        if self.active_role == 'Client' and self.is_talentor:
            self.active_role = 'Talentor'
        elif self.active_role == 'Talentor' and self.is_client:
            self.active_role = 'Client'
        self.save(update_fields=['active_role'])


class OTPToken(models.Model):

    PURPOSE_CHOICES = [
        ('Email Verification', 'Email Verification'),
        ('Phone Verification', 'Phone Verification'),
        ('Password Reset',     'Password Reset'),
        ('Login',              'Login'),
    ]

    user       = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    contact    = models.CharField(max_length=150)   # email or phone
    otp_code   = models.CharField(max_length=10)
    purpose    = models.CharField(max_length=30, choices=PURPOSE_CHOICES)
    is_used    = models.BooleanField(default=False)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'otp_tokens'

    def __str__(self):
        return f'{self.contact} — {self.purpose}'
