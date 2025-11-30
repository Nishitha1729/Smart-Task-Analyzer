"""
URL routing for tasks app.
"""
from django.urls import path,include
from . import views

app_name = 'tasks'

urlpatterns = [
    path('api/tasks/', include('tasks.urls')),
    path('analyze/', views.analyze_tasks, name='analyze'),
    path('suggest/', views.suggest_tasks, name='suggest'),
    path('health/', views.health_check, name='health'),
]