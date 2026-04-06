from django.db import models
from django.conf import settings


class Booking(models.Model):
    STATUS = [
        ('Pending',   'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    user             = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                         related_name='bookings')
    talent           = models.ForeignKey('talent.TalentProfile', on_delete=models.CASCADE,
                                         related_name='bookings')
    skill            = models.ForeignKey('talent.TalentSkill', on_delete=models.SET_NULL,
                                         null=True, blank=True)
    event_date       = models.DateTimeField()
    duration_hours   = models.DecimalField(max_digits=4, decimal_places=2, default=1)
    location_details = models.TextField(blank=True)
    notes            = models.TextField(blank=True)
    status           = models.CharField(max_length=15, choices=STATUS, default='Pending')
    total_amount     = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'bookings'
        ordering = ['-created_at']

    def __str__(self):
        return f'Booking #{self.pk} — {self.user.name} → {self.talent.user.name}'

    def can_review(self):
        return self.status == 'Completed' and not Review.objects.filter(booking=self).exists()


class Review(models.Model):
    booking     = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='review')
    user        = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    talent      = models.ForeignKey('talent.TalentProfile', on_delete=models.CASCADE,
                                    related_name='reviews')
    rating      = models.DecimalField(max_digits=2, decimal_places=1)
    review_text = models.TextField(blank=True)
    is_verified = models.BooleanField(default=True)   # always true since tied to completed booking
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ratings_reviews'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.name} → {self.talent.user.name}: {self.rating}/5'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.talent.recalculate_rating()


class SavedFavorite(models.Model):
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                   related_name='saved_talents')
    talent     = models.ForeignKey('talent.TalentProfile', on_delete=models.CASCADE,
                                   related_name='saved_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'saved_favorites'
        unique_together = ('user', 'talent')

    def __str__(self):
        return f'{self.user.name} saved {self.talent.user.name}'
