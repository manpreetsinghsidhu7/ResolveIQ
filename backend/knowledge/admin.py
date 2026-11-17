from django.contrib import admin
from .models import KnowledgeArticle


@admin.register(KnowledgeArticle)
class KnowledgeArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'author', 'is_published', 'views_count', 'created_at')
    list_filter = ('is_published', 'category')
    search_fields = ('title', 'problem_description', 'root_cause', 'resolution_steps')
