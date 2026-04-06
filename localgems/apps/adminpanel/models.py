from django.db import models
from django.conf import settings

class AdminLog(models.Model):
    ACTION_TYPES = [
        ('User Banned',        'User Banned'),
        ('Profile Approved',   'Profile Approved'),
        ('Profile Rejected',   'Profile Rejected'),
        ('Report Resolved',    'Report Resolved'),
        ('Category Added',     'Category Added'),
        ('Category Approved',  'Category Approved'),
        ('Category Rejected',  'Category Rejected'),
        ('Spotlight Approved', 'Spotlight Approved'),
        ('Spotlight Rejected', 'Spotlight Rejected'),
        ('Payment Verified',   'Payment Verified'),
        ('Other',              'Other'),
    ]
    admin        = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    action_type  = models.CharField(max_length=30, choices=ACTION_TYPES)
    target_type  = models.CharField(max_length=50, blank=True)
    target_id    = models.IntegerField(null=True, blank=True)
    description  = models.TextField(blank=True)
    ip_address   = models.GenericIPAddressField(null=True, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'admin_logs'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.admin.name} — {self.action_type}'
