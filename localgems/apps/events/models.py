# events/models.py
from django.db import models
from django.conf import settings


class EventRequest(models.Model):
    STATUS = [
        ('Open',        'Open'),
        ('In Progress', 'In Progress'),
        ('Closed',      'Closed'),
    ]
    EXPERTISE = [
        ('Beginner',     'Beginner'),
        ('Intermediate', 'Intermediate'),
        ('Advanced',     'Advanced'),
        ('Expert',       'Expert'),
    ]

    user               = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                           related_name='event_requests')
    category           = models.ForeignKey('talent.TalentCategory', on_delete=models.SET_NULL,
                                           null=True, blank=True)
    title              = models.CharField(max_length=200)
    description        = models.TextField(blank=True)
    event_date         = models.DateTimeField()
    location           = models.CharField(max_length=255, blank=True)
    budget_min         = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    budget_max         = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    expertise_required = models.CharField(max_length=15, choices=EXPERTISE, default='Beginner')
    status             = models.CharField(max_length=15, choices=STATUS, default='Open')
    created_at         = models.DateTimeField(auto_now_add=True)
    updated_at         = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'event_requests'
        ordering = ['-created_at']

    def __str__(self):
        return self.title
