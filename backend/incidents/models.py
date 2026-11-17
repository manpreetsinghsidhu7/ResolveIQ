from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Incident(models.Model):
    STATUS_CHOICES = [
        ('investigating', 'Investigating'),
        ('identified', 'Identified'),
        ('monitoring', 'Monitoring'),
        ('resolved', 'Resolved'),
    ]

    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    incident_number = models.CharField(max_length=30, unique=True, db_index=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=200)
    category = models.ForeignKey('complaints.Category', on_delete=models.PROTECT, related_name='incidents')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='investigating', db_index=True)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='high')
    root_cause = models.TextField(blank=True, default='')
    preventive_action = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='created_incidents')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.incident_number}: {self.title}"

    def save(self, *args, **kwargs):
        if not self.incident_number:
            year = timezone.now().year
            last_inc = Incident.objects.filter(incident_number__startswith=f"INC-{year}-").order_by('-id').first()
            if last_inc:
                try:
                    last_num = int(last_inc.incident_number.split('-')[-1])
                    next_num = last_num + 1
                except (ValueError, IndexError):
                    next_num = 1
            else:
                next_num = 1
            self.incident_number = f"INC-{year}-{next_num:05d}"
        super().save(*args, **kwargs)
