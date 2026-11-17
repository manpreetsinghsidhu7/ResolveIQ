from django.contrib import admin
from .models import Incident


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ('incident_number', 'title', 'category', 'severity', 'status', 'location', 'created_by', 'created_at')
    list_filter = ('status', 'severity', 'category')
    search_fields = ('incident_number', 'title', 'description', 'location', 'root_cause')
    readonly_fields = ('incident_number', 'created_at', 'updated_at')
