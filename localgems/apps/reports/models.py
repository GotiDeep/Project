from django.db import models
from django.conf import settings


class Report(models.Model):
    REASON = [
        ('Fake Profile',           'Fake Profile'),
        ('Inappropriate Content',  'Inappropriate Content'),
        ('Spam',                   'Spam'),
        ('Harassment',             'Harassment'),
        ('Other',                  'Other'),
    ]
    STATUS = [
        ('Pending',      'Pending'),
        ('Under Review', 'Under Review'),
        ('Resolved',     'Resolved'),
        ('Dismissed',    'Dismissed'),
    ]

    reported_by        = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                           related_name='filed_reports')
    reported_user      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                           null=True, blank=True, related_name='reports_against')
    reported_talent    = models.ForeignKey('talent.TalentProfile', on_delete=models.SET_NULL,
                                           null=True, blank=True, related_name='reports')
    reason             = models.CharField(max_length=30, choices=REASON)
    description        = models.TextField(blank=True)
    status             = models.CharField(max_length=15, choices=STATUS, default='Pending')
    admin_notes        = models.TextField(blank=True)
    created_at         = models.DateTimeField(auto_now_add=True)
    resolved_at        = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'reports_flags'
        ordering = ['-created_at']

    def __str__(self):
        return f'Report #{self.pk} — {self.reason}'
