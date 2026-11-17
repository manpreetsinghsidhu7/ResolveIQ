from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta


class Category(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True, default='')
    default_priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    icon = models.CharField(max_length=50, blank=True, default='tag')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Complaint(models.Model):
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('under_review', 'Under Review'),
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
        ('reopened', 'Reopened'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    ]

    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    reference_number = models.CharField(max_length=30, unique=True, db_index=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='complaints')
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='complaints')
    location = models.CharField(max_length=200)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='medium')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium', db_index=True)
    priority_override_reason = models.TextField(blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='submitted', db_index=True)

    assigned_to = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='assigned_complaints'
    )
    supporting_image = models.ImageField(upload_to='complaints/images/%Y/%m/', null=True, blank=True)
    supporting_attachment = models.FileField(upload_to='complaints/attachments/%Y/%m/', null=True, blank=True)

    # Resolution fields
    root_cause = models.TextField(blank=True, default='')
    resolution_notes = models.TextField(blank=True, default='')
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_verified = models.BooleanField(default=False)
    resolution_rejected_reason = models.TextField(blank=True, default='')
    reopened_reason = models.TextField(blank=True, default='')
    cancellation_reason = models.TextField(blank=True, default='')
    rejection_reason = models.TextField(blank=True, default='')

    # SLA tracking
    sla_deadline = models.DateTimeField(null=True, blank=True, db_index=True)

    # Incident grouping
    incident = models.ForeignKey(
        'incidents.Incident', null=True, blank=True, on_delete=models.SET_NULL, related_name='complaints'
    )

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.reference_number}: {self.title}"

    @classmethod
    def calculate_sla_hours(cls, priority):
        sla_hours = {
            'critical': 4,
            'high': 12,
            'medium': 24,
            'low': 72,
        }
        return sla_hours.get(priority, 24)

    @classmethod
    def compute_priority(cls, severity, category):
        """Rule-based explainable priority computation"""
        # Map levels to numeric scores
        level_score = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
        sev_val = level_score.get(severity, 2)
        cat_default = level_score.get(category.default_priority, 2) if category else 2

        # Combined calculation: highest score with weight
        combined = max(sev_val, cat_default)
        if sev_val == 4 or cat_default == 4:
            return 'critical'
        elif combined >= 3:
            return 'high'
        elif combined == 2:
            return 'medium'
        return 'low'

    @property
    def is_overdue(self):
        if not self.sla_deadline:
            return False
        if self.status in ['resolved', 'closed', 'cancelled', 'rejected']:
            return False
        return timezone.now() > self.sla_deadline

    @property
    def time_remaining_seconds(self):
        if not self.sla_deadline:
            return None
        diff = (self.sla_deadline - timezone.now()).total_seconds()
        return diff

    def save(self, *args, **kwargs):
        is_new = self._state.adding or not self.pk
        if not self.reference_number:
            year = timezone.now().year
            last_req = Complaint.objects.filter(reference_number__startswith=f"REQ-{year}-").order_by('-id').first()
            if last_req:
                try:
                    last_num = int(last_req.reference_number.split('-')[-1])
                    next_num = last_num + 1
                except (ValueError, IndexError):
                    next_num = 1
            else:
                next_num = 1
            self.reference_number = f"REQ-{year}-{next_num:05d}"

        if is_new and not self.priority_override_reason:
            self.priority = self.compute_priority(self.severity, self.category)
        elif not self.priority:
            self.priority = self.compute_priority(self.severity, self.category)

        if not self.sla_deadline:
            hours = self.calculate_sla_hours(self.priority)
            base_time = self.created_at if self.created_at else timezone.now()
            self.sla_deadline = base_time + timedelta(hours=hours)

        super().save(*args, **kwargs)


class ComplaintActivity(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='activities')
    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='complaint_activities')
    action = models.CharField(max_length=100)
    description = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['timestamp']
        verbose_name_plural = 'Complaint activities'

    def __str__(self):
        return f"{self.complaint.reference_number} - {self.action} ({self.timestamp:%Y-%m-%d %H:%M})"


class Feedback(models.Model):
    complaint = models.OneToOneField(Complaint, on_delete=models.CASCADE, related_name='feedback')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='feedbacks')
    rating = models.IntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    comments = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback for {self.complaint.reference_number} - {self.rating}/5"
