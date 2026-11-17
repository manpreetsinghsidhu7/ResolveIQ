from django.db import models
from django.contrib.auth.models import User


class KnowledgeArticle(models.Model):
    title = models.CharField(max_length=200)
    category = models.ForeignKey('complaints.Category', on_delete=models.PROTECT, related_name='knowledge_articles')
    problem_description = models.TextField()
    root_cause = models.TextField()
    resolution_steps = models.TextField()
    preventive_recommendations = models.TextField(blank=True, default='')
    author = models.ForeignKey(User, on_delete=models.PROTECT, related_name='authored_articles')
    is_published = models.BooleanField(default=True, db_index=True)
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.category.name})"
