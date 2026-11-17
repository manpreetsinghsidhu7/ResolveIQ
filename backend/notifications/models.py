from django.db import models
from django.contrib.auth.models import User


class Notification(models.Model):
    TYPE_CHOICES = [
        ('status_change', 'Status Change'),
        ('assignment', 'Staff Assignment'),
        ('sla_warning', 'SLA Deadline Warning'),
        ('verification', 'Resolution Verification'),
        ('feedback', 'User Feedback'),
        ('general', 'General Notification'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    complaint = models.ForeignKey(
        'complaints.Complaint', null=True, blank=True, on_delete=models.CASCADE, related_name='notifications'
    )
    incident = models.ForeignKey(
        'incidents.Incident', null=True, blank=True, on_delete=models.CASCADE, related_name='notifications'
    )
    notification_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='general')
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.user.username}: {self.title}"
