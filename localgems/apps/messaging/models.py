from django.db import models
from django.conf import settings


class Message(models.Model):
    sender      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                    related_name='sent_messages')
    receiver    = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                    related_name='received_messages')
    booking     = models.ForeignKey('bookings.Booking', on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='messages')
    message_text = models.TextField()
    is_read      = models.BooleanField(default=False)
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'messages'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.sender.name} → {self.receiver.name}'
