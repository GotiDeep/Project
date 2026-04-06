from django.db import models
from django.conf import settings


class TalentCategory(models.Model):
    category_name = models.CharField(max_length=100, unique=True)
    description   = models.TextField(blank=True)
    icon_url      = models.CharField(max_length=255, blank=True)
    is_active     = models.BooleanField(default=True)
    created_at    = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table  = 'talent_categories'
        ordering  = ['category_name']
        verbose_name_plural = 'Talent Categories'

    def __str__(self):
        return self.category_name


class TalentProfile(models.Model):
    user               = models.OneToOneField(settings.AUTH_USER_MODEL,
                                              on_delete=models.CASCADE,
                                              related_name='talent_profile')
    bio                = models.TextField(blank=True)
    experience_years   = models.IntegerField(default=0)
    experience_details = models.TextField(blank=True)
    availability       = models.CharField(max_length=255, blank=True)
    hourly_rate        = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_available       = models.BooleanField(default=True)
    avg_rating         = models.FloatField(default=0.0)
    total_bookings     = models.IntegerField(default=0)
    created_at         = models.DateTimeField(auto_now_add=True)
    updated_at         = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'talent_profiles'

    def __str__(self):
        return f'{self.user.name} — Talent Profile'

    def recalculate_rating(self):
        from apps.bookings.models import Review
        agg = Review.objects.filter(talent=self).aggregate(
            avg=models.Avg('rating'), count=models.Count('id')
        )
        self.avg_rating = round(agg['avg'] or 0.0, 1)
        self.save(update_fields=['avg_rating'])


class TalentSkill(models.Model):
    EXPERTISE = [
        ('Beginner',     'Beginner'),
        ('Intermediate', 'Intermediate'),
        ('Advanced',     'Advanced'),
        ('Expert',       'Expert'),
    ]

    talent          = models.ForeignKey(TalentProfile, on_delete=models.CASCADE, related_name='skills')
    category        = models.ForeignKey(TalentCategory, on_delete=models.CASCADE)
    expertise_level = models.CharField(max_length=15, choices=EXPERTISE, default='Beginner')
    description     = models.TextField(blank=True)
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'talent_skills'
        unique_together = ('talent', 'category')

    def __str__(self):
        return f'{self.talent.user.name} — {self.category.category_name}'


class PortfolioMedia(models.Model):
    MEDIA_TYPES = [
        ('Image', 'Image'),
        ('Video', 'Video'),
        ('Audio', 'Audio'),
    ]

    talent        = models.ForeignKey(TalentProfile, on_delete=models.CASCADE, related_name='portfolio')
    media_type    = models.CharField(max_length=10, choices=MEDIA_TYPES)
    media_url     = models.CharField(max_length=255)
    thumbnail_url = models.CharField(max_length=255, blank=True)
    title         = models.CharField(max_length=150, blank=True)
    description   = models.TextField(blank=True)
    is_featured   = models.BooleanField(default=False)
    created_at    = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'portfolio_media'
        ordering = ['-is_featured', '-created_at']

    def __str__(self):
        return f'{self.talent.user.name} — {self.media_type}'


class CategoryRequest(models.Model):
    STATUS = [
        ('Pending',  'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    requested_by  = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                      related_name='category_requests')
    category_name = models.CharField(max_length=100)
    description   = models.TextField(blank=True)
    status        = models.CharField(max_length=10, choices=STATUS, default='Pending')
    admin_note    = models.TextField(blank=True)
    reviewed_by   = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                      null=True, blank=True, related_name='reviewed_cat_requests')
    reviewed_at   = models.DateTimeField(null=True, blank=True)
    created_at    = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'category_requests'

    def __str__(self):
        return f'{self.category_name} ({self.status})'
