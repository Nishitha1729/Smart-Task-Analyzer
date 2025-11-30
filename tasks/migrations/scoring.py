"""
Smart Task Analyzer - Priority Scoring Algorithm

This module contains the core algorithm for calculating task priorities.
The algorithm considers multiple factors and supports different strategies.
"""
from datetime import date, datetime
from typing import Dict, List, Any


class TaskScorer:
    """
    Handles task priority scoring with multiple strategies.
    """
    
    # Strategy weights: (urgency, importance, effort, dependencies)
    STRATEGIES = {
        'smart_balance': (0.35, 0.30, 0.20, 0.15),
        'fastest_wins': (0.20, 0.20, 0.50, 0.10),
        'high_impact': (0.15, 0.60, 0.10, 0.15),
        'deadline_driven': (0.60, 0.20, 0.10, 0.10),
    }

    def __init__(self, strategy='smart_balance'):
        """
        Initialize scorer with a specific strategy.
        
        Args:
            strategy: One of 'smart_balance', 'fastest_wins', 'high_impact', 'deadline_driven'
        """
        self.strategy = strategy
        if strategy not in self.STRATEGIES:
            raise ValueError(f"Unknown strategy: {strategy}")
        
        self.weights = self.STRATEGIES[strategy]

    def calculate_urgency_score(self, due_date_str: str) -> tuple[float, str]:
        """
        Calculate urgency score based on days until due date.
        
        Returns:
            Tuple of (score, explanation)
        """
        try:
            if isinstance(due_date_str, date):
                due_date = due_date_str
            else:
                due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            return 0, "Invalid date format"

        today = date.today()
        days_until_due = (due_date - today).days

        if days_until_due < 0:
            # Overdue tasks get maximum urgency
            overdue_days = abs(days_until_due)
            score = 100 + min(overdue_days * 2, 50)
            return score, f"OVERDUE by {overdue_days} day(s)"
        elif days_until_due == 0:
            return 95, "Due TODAY"
        elif days_until_due == 1:
            return 85, "Due tomorrow"
        elif days_until_due <= 3:
            return 75, f"Due in {days_until_due} days (very soon)"
        elif days_until_due <= 7:
            return 60, f"Due in {days_until_due} days (this week)"
        elif days_until_due <= 14:
            return 40, f"Due in {days_until_due} days"
        elif days_until_due <= 30:
            return 25, f"Due in {days_until_due} days"
        else:
            return 10, f"Due in {days_until_due} days (far ahead)"

    def calculate_importance_score(self, importance: int) -> tuple[float, str]:
        """
        Normalize importance (1-10) to 0-100 scale.
        
        Returns:
            Tuple of (score, explanation)
        """
        try:
            importance = int(importance)
            if not 1 <= importance <= 10:
                importance = 5  # Default to medium
        except (ValueError, TypeError):
            importance = 5

        score = importance * 10
        
        if importance >= 9:
            level = "Critical"
        elif importance >= 7:
            level = "High"
        elif importance >= 5:
            level = "Medium"
        else:
            level = "Low"
            
        return score, f"{level} importance ({importance}/10)"

    def calculate_effort_score(self, estimated_hours: int, strategy: str) -> tuple[float, str]:
        """
        Calculate effort score based on strategy.
        For 'fastest_wins', lower effort = higher score.
        For other strategies, balance effort consideration.
        
        Returns:
            Tuple of (score, explanation)
        """
        try:
            hours = int(estimated_hours)
            if hours < 1:
                hours = 1
        except (ValueError, TypeError):
            hours = 1

        if strategy == 'fastest_wins':
            # Reward quick tasks heavily
            if hours <= 1:
                score = 100
                msg = "Quick win (≤1 hour)"
            elif hours <= 2:
                score = 80
                msg = "Fast task (≤2 hours)"
            elif hours <= 4:
                score = 60
                msg = "Moderate effort (≤4 hours)"
            elif hours <= 8:
                score = 40
                msg = "Significant effort (≤8 hours)"
            else:
                score = 20
                msg = f"Long task ({hours} hours)"
        else:
            # Slight bonus for quick tasks, but not dominating
            if hours <= 2:
                score = 70
                msg = f"Quick task ({hours}h)"
            elif hours <= 4:
                score = 60
                msg = f"Moderate task ({hours}h)"
            elif hours <= 8:
                score = 50
                msg = f"Standard task ({hours}h)"
            else:
                score = 40
                msg = f"Large task ({hours}h)"

        return score, msg

    def calculate_dependency_score(self, task_data: Dict, all_tasks: List[Dict]) -> tuple[float, str]:
        """
        Calculate score based on dependencies.
        Tasks that block others get higher priority.
        
        Returns:
            Tuple of (score, explanation)
        """
        task_id = task_data.get('id')
        dependencies = task_data.get('dependencies', [])
        
        # Count how many tasks depend on this one
        blocking_count = 0
        for other_task in all_tasks:
            if task_id in other_task.get('dependencies', []):
                blocking_count += 1
        
        # Check if this task has unmet dependencies
        has_dependencies = len(dependencies) > 0
        
        if has_dependencies:
            score = 30  # Penalize tasks with dependencies
            msg = f"Depends on {len(dependencies)} task(s)"
        elif blocking_count > 0:
            score = 100
            msg = f"Blocks {blocking_count} other task(s)"
        else:
            score = 60
            msg = "No dependencies"
            
        return score, msg

    def calculate_task_score(self, task_data: Dict, all_tasks: List[Dict] = None) -> Dict[str, Any]:
        """
        Calculate comprehensive priority score for a task.
        
        Args:
            task_data: Dictionary containing task information
            all_tasks: List of all tasks (for dependency analysis)
            
        Returns:
            Dictionary with score and detailed breakdown
        """
        if all_tasks is None:
            all_tasks = []

        # Calculate individual component scores
        urgency_score, urgency_msg = self.calculate_urgency_score(
            task_data.get('due_date', '')
        )
        importance_score, importance_msg = self.calculate_importance_score(
            task_data.get('importance', 5)
        )
        effort_score, effort_msg = self.calculate_effort_score(
            task_data.get('estimated_hours', 1),
            self.strategy
        )
        dependency_score, dependency_msg = self.calculate_dependency_score(
            task_data, all_tasks
        )

        # Apply strategy weights
        w_urgency, w_importance, w_effort, w_dependency = self.weights
        
        final_score = (
            urgency_score * w_urgency +
            importance_score * w_importance +
            effort_score * w_effort +
            dependency_score * w_dependency
        )

        return {
            'task': task_data,
            'score': round(final_score, 2),
            'breakdown': {
                'urgency': {'score': urgency_score, 'message': urgency_msg},
                'importance': {'score': importance_score, 'message': importance_msg},
                'effort': {'score': effort_score, 'message': effort_msg},
                'dependencies': {'score': dependency_score, 'message': dependency_msg},
            },
            'strategy': self.strategy,
            'explanation': self._generate_explanation(
                urgency_msg, importance_msg, effort_msg, dependency_msg
            )
        }

    def _generate_explanation(self, urgency: str, importance: str, 
                            effort: str, dependency: str) -> str:
        """
        Generate human-readable explanation for the score.
        """
        return f"{urgency}. {importance}. {effort}. {dependency}."

    def score_and_sort_tasks(self, tasks: List[Dict]) -> List[Dict]:
        """
        Score all tasks and return them sorted by priority (highest first).
        
        Args:
            tasks: List of task dictionaries
            
        Returns:
            List of scored tasks sorted by priority
        """
        scored_tasks = []
        
        for task in tasks:
            scored_task = self.calculate_task_score(task, tasks)
            scored_tasks.append(scored_task)
        
        # Sort by score (descending)
        scored_tasks.sort(key=lambda x: x['score'], reverse=True)
        
        return scored_tasks


def validate_task_data(task_data: Dict) -> tuple[bool, str]:
    """
    Validate task data for required fields and correct formats.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    required_fields = ['title', 'due_date']
    
    for field in required_fields:
        if field not in task_data or not task_data[field]:
            return False, f"Missing required field: {field}"
    
    # Validate date format
    try:
        datetime.strptime(task_data['due_date'], '%Y-%m-%d')
    except (ValueError, TypeError):
        return False, "Invalid date format. Use YYYY-MM-DD"
    
    # Validate importance if provided
    if 'importance' in task_data:
        try:
            importance = int(task_data['importance'])
            if not 1 <= importance <= 10:
                return False, "Importance must be between 1 and 10"
        except (ValueError, TypeError):
            return False, "Importance must be a number"
    
    # Validate estimated_hours if provided
    if 'estimated_hours' in task_data:
        try:
            hours = int(task_data['estimated_hours'])
            if hours < 1:
                return False, "Estimated hours must be at least 1"
        except (ValueError, TypeError):
            return False, "Estimated hours must be a number"
    
    return True, ""


def detect_circular_dependencies(tasks: List[Dict]) -> List[str]:
    """
    Detect circular dependencies in task list.
    
    Returns:
        List of error messages for circular dependencies found
    """
    errors = []
    task_ids = {task.get('id') for task in tasks if 'id' in task}
    
    def has_cycle(task_id, visited, rec_stack):
        visited.add(task_id)
        rec_stack.add(task_id)
        
        # Find the task
        task = next((t for t in tasks if t.get('id') == task_id), None)
        if not task:
            return False
        
        # Check dependencies
        for dep_id in task.get('dependencies', []):
            if dep_id not in task_ids:
                continue
                
            if dep_id not in visited:
                if has_cycle(dep_id, visited, rec_stack):
                    return True
            elif dep_id in rec_stack:
                errors.append(f"Circular dependency detected involving task {task_id}")
                return True
        
        rec_stack.remove(task_id)
        return False
    
    visited = set()
    for task_id in task_ids:
        if task_id not in visited:
            has_cycle(task_id, visited, set())
    
    return errors