"""
Task model for the task analyzer application.
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class Task(models.Model):
    """
    Represents a task with properties for priority calculation.
    """
    title = models.CharField(max_length=200, help_text="Task title or description")
    due_date = models.DateField(help_text="When the task is due")
    estimated_hours = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text="Estimated hours to complete the task"
    )
    importance = models.IntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Importance rating from 1 (low) to 10 (high)"
    )
    dependencies = models.JSONField(
        default=list,
        blank=True,
        help_text="List of task IDs that this task depends on"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Task'
        verbose_name_plural = 'Tasks'

    def __str__(self):
        return f"{self.title} (Due: {self.due_date})"

    def to_dict(self):
        """
        Convert task to dictionary for JSON serialization.
        """
        return {
            'id': self.id,
            'title': self.title,
            'due_date': self.due_date.isoformat(),
            'estimated_hours': self.estimated_hours,
            'importance': self.importance,
            'dependencies': self.dependencies,
        }