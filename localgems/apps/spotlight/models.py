from django.db import models
from django.conf import settings
from django.utils import timezone


class SpotlightRequest(models.Model):
    STATUS = [
        ('Pending',         'Pending'),
        ('Approved',        'Approved'),
        ('Rejected',        'Rejected'),
        ('Payment Pending', 'Payment Pending'),
        ('Active',          'Active'),
    ]

    talent      = models.ForeignKey('talent.TalentProfile', on_delete=models.CASCADE,
                                    related_name='spotlight_requests')
    status      = models.CharField(max_length=20, choices=STATUS, default='Pending')
    admin_note  = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='reviewed_spotlights')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    payment     = models.ForeignKey('payments.Payment', on_delete=models.SET_NULL,
                                    null=True, blank=True)
    week_start  = models.DateField(null=True, blank=True)    # which week this slot is for
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'spotlight_requests'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.talent.user.name} spotlight — {self.status}'


class PromoSpotlight(models.Model):
    PROMO_TYPES = [
        ('Featured',      'Featured'),
        ('Spotlight',     'Spotlight'),
        ('Top of Search', 'Top of Search'),
    ]

    talent      = models.ForeignKey('talent.TalentProfile', on_delete=models.CASCADE,
                                    related_name='promos')
    promo_type  = models.CharField(max_length=20, choices=PROMO_TYPES, default='Spotlight')
    start_date  = models.DateTimeField()
    end_date    = models.DateTimeField()
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2,
                                      default=settings.SPOTLIGHT_FEE_INR)
    payment     = models.ForeignKey('payments.Payment', on_delete=models.SET_NULL,
                                    null=True, blank=True)
    is_active   = models.BooleanField(default=False)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'promo_spotlight'
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.talent.user.name} — {self.promo_type}'

    @classmethod
    def active_this_week(cls):
        now = timezone.now()
        # week start = most recent Monday
        week_start = now - timezone.timedelta(days=now.weekday())
        week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
        week_end   = week_start + timezone.timedelta(days=7)
        return cls.objects.filter(
            is_active=True,
            start_date__gte=week_start,
            start_date__lt=week_end,
        )

    @classmethod
    def slots_remaining_this_week(cls):
        return max(0, settings.SPOTLIGHT_WEEKLY_LIMIT - cls.active_this_week().count())
