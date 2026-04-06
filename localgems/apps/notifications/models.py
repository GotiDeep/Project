from django.db import models
from django.conf import settings


class Notification(models.Model):
    TYPE_CHOICES = [
        ('Booking',   'Booking'),
        ('Message',   'Message'),
        ('Review',    'Review'),
        ('Payment',   'Payment'),
        ('System',    'System'),
        ('Spotlight', 'Spotlight'),
    ]

    user           = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                       related_name='notifications')
    type           = models.CharField(max_length=15, choices=TYPE_CHOICES)
    title          = models.CharField(max_length=150)
    body           = models.TextField(blank=True)
    reference_id   = models.IntegerField(null=True, blank=True)
    reference_type = models.CharField(max_length=50, blank=True)
    is_read        = models.BooleanField(default=False)
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.name} — {self.title}'


def send_notification(user, notif_type, title, body='', reference_id=None, reference_type=''):
    """Helper to create a notification record from anywhere in the codebase."""
    Notification.objects.create(
        user=user,
        type=notif_type,
        title=title,
        body=body,
        reference_id=reference_id,
        reference_type=reference_type,
    )
