"""
Django admin configuration for tasks app.
"""
from django.contrib import admin
from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """Admin interface for Task model."""
    
    list_display = ('title', 'due_date', 'importance', 'estimated_hours', 'created_at')
    list_filter = ('importance', 'due_date', 'created_at')
    search_fields = ('title',)
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Task Information', {
            'fields': ('title', 'due_date')
        }),
        ('Priority Details', {
            'fields': ('importance', 'estimated_hours', 'dependencies')
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at')