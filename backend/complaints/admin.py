from django.contrib import admin
from .models import Category, Complaint, ComplaintActivity, Feedback


class ComplaintActivityInline(admin.TabularInline):
    model = ComplaintActivity
    extra = 0
    readonly_fields = ('actor', 'action', 'description', 'timestamp')
    can_delete = False


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'default_priority', 'is_active', 'created_at')
    prepopulated_fields = {'slug': ('name',)}
    list_filter = ('is_active', 'default_priority')
    search_fields = ('name', 'description')


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('reference_number', 'title', 'user', 'category', 'priority', 'status', 'assigned_to', 'is_overdue_display', 'created_at')
    list_filter = ('status', 'priority', 'severity', 'category')
    search_fields = ('reference_number', 'title', 'description', 'location')
    readonly_fields = ('reference_number', 'created_at', 'updated_at', 'sla_deadline')
    inlines = [ComplaintActivityInline]

    def is_overdue_display(self, obj):
        return obj.is_overdue
    is_overdue_display.boolean = True
    is_overdue_display.short_description = 'Overdue'


@admin.register(ComplaintActivity)
class ComplaintActivityAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'action', 'actor', 'timestamp')
    list_filter = ('action',)
    search_fields = ('complaint__reference_number', 'description')


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'user', 'rating', 'created_at')
    list_filter = ('rating',)
