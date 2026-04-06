# payments/models.py
from django.db import models
from django.conf import settings


class Payment(models.Model):
    STATUS = [
        ('Pending',  'Pending'),
        ('Success',  'Success'),
        ('Failed',   'Failed'),
        ('Refunded', 'Refunded'),
    ]

    booking        = models.ForeignKey('bookings.Booking', on_delete=models.SET_NULL,
                                       null=True, blank=True, related_name='payments')
    user           = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    amount         = models.DecimalField(max_digits=10, decimal_places=2)
    currency       = models.CharField(max_length=10, default='INR')
    payment_method = models.CharField(max_length=50, blank=True)
    transaction_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    gateway        = models.CharField(max_length=50, blank=True)    # Razorpay / Stripe
    status         = models.CharField(max_length=10, choices=STATUS, default='Pending')
    paid_at        = models.DateTimeField(null=True, blank=True)
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'payments'
        ordering = ['-created_at']

    def __str__(self):
        return f'Payment #{self.pk} — {self.amount} {self.currency} ({self.status})'
