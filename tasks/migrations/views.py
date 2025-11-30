"""
API views for task analysis endpoints.
"""
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .scoring import TaskScorer, validate_task_data, detect_circular_dependencies


@csrf_exempt
@require_http_methods(["POST"])
def analyze_tasks(request):
    """
    POST /api/tasks/analyze/
    
    Accept a list of tasks and return them sorted by priority score.
    Supports different sorting strategies via query parameter.
    
    Request body:
    {
        "tasks": [
            {
                "id": 1,
                "title": "Fix login bug",
                "due_date": "2025-11-30",
                "estimated_hours": 3,
                "importance": 8,
                "dependencies": []
            },
            ...
        ],
        "strategy": "smart_balance"  // optional
    }
    
    Response:
    {
        "success": true,
        "strategy": "smart_balance",
        "tasks": [
            {
                "task": {...},
                "score": 85.5,
                "breakdown": {...},
                "explanation": "..."
            },
            ...
        ]
    }
    """
    try:
        # Parse request body
        data = json.loads(request.body)
        tasks = data.get('tasks', [])
        strategy = data.get('strategy', 'smart_balance')
        
        # Validate input
        if not tasks:
            return JsonResponse({
                'success': False,
                'error': 'No tasks provided'
            }, status=400)
        
        if not isinstance(tasks, list):
            return JsonResponse({
                'success': False,
                'error': 'Tasks must be a list'
            }, status=400)
        
        # Validate each task
        errors = []
        for i, task in enumerate(tasks):
            is_valid, error_msg = validate_task_data(task)
            if not is_valid:
                errors.append(f"Task {i + 1}: {error_msg}")
        
        if errors:
            return JsonResponse({
                'success': False,
                'error': 'Validation errors',
                'details': errors
            }, status=400)
        
        # Check for circular dependencies
        circular_deps = detect_circular_dependencies(tasks)
        if circular_deps:
            return JsonResponse({
                'success': False,
                'error': 'Circular dependencies detected',
                'details': circular_deps
            }, status=400)
        
        # Score and sort tasks
        try:
            scorer = TaskScorer(strategy=strategy)
        except ValueError as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
        
        scored_tasks = scorer.score_and_sort_tasks(tasks)
        
        return JsonResponse({
            'success': True,
            'strategy': strategy,
            'count': len(scored_tasks),
            'tasks': scored_tasks
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON in request body'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Internal server error: {str(e)}'
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def suggest_tasks(request):
    """
    POST /api/tasks/suggest/
    
    Return the top 3 tasks to work on today with explanations.
    
    Request body:
    {
        "tasks": [...],
        "strategy": "smart_balance"  // optional
    }
    
    Response:
    {
        "success": true,
        "date": "2025-11-30",
        "strategy": "smart_balance",
        "suggestions": [
            {
                "rank": 1,
                "task": {...},
                "score": 95.5,
                "reason": "This task should be prioritized because..."
            },
            ...
        ],
        "summary": "You have 3 high-priority tasks today..."
    }
    """
    try:
        # Parse request body
        data = json.loads(request.body)
        tasks = data.get('tasks', [])
        strategy = data.get('strategy', 'smart_balance')
        
        if not tasks:
            return JsonResponse({
                'success': False,
                'error': 'No tasks provided'
            }, status=400)
        
        # Validate tasks
        errors = []
        for i, task in enumerate(tasks):
            is_valid, error_msg = validate_task_data(task)
            if not is_valid:
                errors.append(f"Task {i + 1}: {error_msg}")
        
        if errors:
            return JsonResponse({
                'success': False,
                'error': 'Validation errors',
                'details': errors
            }, status=400)
        
        # Score and sort tasks
        try:
            scorer = TaskScorer(strategy=strategy)
        except ValueError as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
        
        scored_tasks = scorer.score_and_sort_tasks(tasks)
        
        # Get top 3 tasks
        top_tasks = scored_tasks[:3]
        
        # Format suggestions with detailed reasons
        suggestions = []
        for i, scored_task in enumerate(top_tasks, 1):
            task = scored_task['task']
            breakdown = scored_task['breakdown']
            
            # Generate detailed reason
            reason_parts = [
                f"Priority Score: {scored_task['score']:.1f}/100."
            ]
            
            # Highlight key factors
            if breakdown['urgency']['score'] > 80:
                reason_parts.append(f"⚠️ {breakdown['urgency']['message']}.")
            
            if breakdown['importance']['score'] >= 80:
                reason_parts.append(f"⭐ {breakdown['importance']['message']}.")
            
            if breakdown['dependencies']['score'] > 80:
                reason_parts.append(f"🔗 {breakdown['dependencies']['message']}.")
            
            if strategy == 'fastest_wins' and breakdown['effort']['score'] > 80:
                reason_parts.append(f"⚡ {breakdown['effort']['message']}.")
            
            suggestions.append({
                'rank': i,
                'task': task,
                'score': scored_task['score'],
                'breakdown': breakdown,
                'reason': ' '.join(reason_parts)
            })
        
        # Generate summary
        high_priority_count = sum(1 for t in scored_tasks if t['score'] >= 70)
        overdue_count = sum(
            1 for t in scored_tasks 
            if 'OVERDUE' in t['breakdown']['urgency']['message']
        )
        
        summary_parts = []
        if overdue_count > 0:
            summary_parts.append(f"⚠️ You have {overdue_count} overdue task(s)!")
        summary_parts.append(
            f"You have {high_priority_count} high-priority task(s) that need attention."
        )
        if len(top_tasks) > 0:
            summary_parts.append(
                f"Focus on '{top_tasks[0]['task']['title']}' first - "
                f"it has the highest priority score."
            )
        
        from datetime import date
        return JsonResponse({
            'success': True,
            'date': date.today().isoformat(),
            'strategy': strategy,
            'total_tasks': len(scored_tasks),
            'suggestions': suggestions,
            'summary': ' '.join(summary_parts)
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON in request body'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Internal server error: {str(e)}'
        }, status=500)


@require_http_methods(["GET"])
def health_check(request):
    """
    GET /api/tasks/health/
    
    Simple health check endpoint.
    """
    return JsonResponse({
        'status': 'healthy',
        'service': 'Task Analyzer API',
        'version': '1.0.0'
    })