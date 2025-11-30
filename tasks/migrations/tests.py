"""
Unit tests for the task scoring algorithm.
"""
from django.test import TestCase
from datetime import date, timedelta
from .scoring import TaskScorer, validate_task_data, detect_circular_dependencies


class TaskScorerTests(TestCase):
    """Test cases for TaskScorer class."""

    def setUp(self):
        """Set up test fixtures."""
        self.scorer = TaskScorer(strategy='smart_balance')
        self.today = date.today()

    def test_overdue_task_gets_high_urgency(self):
        """Test that overdue tasks receive maximum urgency score."""
        past_date = (self.today - timedelta(days=5)).isoformat()
        score, msg = self.scorer.calculate_urgency_score(past_date)
        
        self.assertGreater(score, 100, "Overdue tasks should score > 100")
        self.assertIn("OVERDUE", msg, "Message should indicate task is overdue")

    def test_due_today_gets_high_priority(self):
        """Test that tasks due today receive high urgency."""
        today_str = self.today.isoformat()
        score, msg = self.scorer.calculate_urgency_score(today_str)
        
        self.assertGreaterEqual(score, 90, "Tasks due today should score >= 90")
        self.assertIn("TODAY", msg, "Message should indicate task is due today")

    def test_importance_scoring_range(self):
        """Test that importance is correctly normalized to 0-100."""
        # Test minimum importance
        score_min, _ = self.scorer.calculate_importance_score(1)
        self.assertEqual(score_min, 10, "Importance 1 should score 10")
        
        # Test maximum importance
        score_max, _ = self.scorer.calculate_importance_score(10)
        self.assertEqual(score_max, 100, "Importance 10 should score 100")
        
        # Test medium importance
        score_mid, msg = self.scorer.calculate_importance_score(5)
        self.assertEqual(score_mid, 50, "Importance 5 should score 50")
        self.assertIn("Medium", msg, "Should be labeled as Medium importance")

    def test_fastest_wins_strategy_prefers_quick_tasks(self):
        """Test that 'fastest_wins' strategy prioritizes low-effort tasks."""
        scorer_fast = TaskScorer(strategy='fastest_wins')
        
        quick_task = {
            'id': 1,
            'title': 'Quick task',
            'due_date': (self.today + timedelta(days=7)).isoformat(),
            'estimated_hours': 1,
            'importance': 5,
            'dependencies': []
        }
        
        long_task = {
            'id': 2,
            'title': 'Long task',
            'due_date': (self.today + timedelta(days=7)).isoformat(),
            'estimated_hours': 10,
            'importance': 5,
            'dependencies': []
        }
        
        result_quick = scorer_fast.calculate_task_score(quick_task, [quick_task, long_task])
        result_long = scorer_fast.calculate_task_score(long_task, [quick_task, long_task])
        
        self.assertGreater(
            result_quick['score'], 
            result_long['score'],
            "With 'fastest_wins' strategy, quick tasks should score higher"
        )

    def test_deadline_driven_strategy_prioritizes_urgency(self):
        """Test that 'deadline_driven' strategy emphasizes due dates."""
        scorer_deadline = TaskScorer(strategy='deadline_driven')
        
        urgent_task = {
            'id': 1,
            'title': 'Urgent task',
            'due_date': (self.today + timedelta(days=1)).isoformat(),
            'estimated_hours': 5,
            'importance': 5,
            'dependencies': []
        }
        
        future_task = {
            'id': 2,
            'title': 'Future task',
            'due_date': (self.today + timedelta(days=30)).isoformat(),
            'estimated_hours': 5,
            'importance': 5,
            'dependencies': []
        }
        
        result_urgent = scorer_deadline.calculate_task_score(urgent_task, [urgent_task, future_task])
        result_future = scorer_deadline.calculate_task_score(future_task, [urgent_task, future_task])
        
        self.assertGreater(
            result_urgent['score'],
            result_future['score'],
            "With 'deadline_driven' strategy, urgent tasks should score higher"
        )

    def test_dependency_blocking_increases_priority(self):
        """Test that tasks blocking others receive higher dependency scores."""
        blocking_task = {
            'id': 1,
            'title': 'Blocking task',
            'due_date': (self.today + timedelta(days=7)).isoformat(),
            'estimated_hours': 3,
            'importance': 5,
            'dependencies': []
        }
        
        dependent_task = {
            'id': 2,
            'title': 'Dependent task',
            'due_date': (self.today + timedelta(days=7)).isoformat(),
            'estimated_hours': 3,
            'importance': 5,
            'dependencies': [1]
        }
        
        tasks = [blocking_task, dependent_task]
        
        result_blocking = self.scorer.calculate_task_score(blocking_task, tasks)
        result_dependent = self.scorer.calculate_task_score(dependent_task, tasks)
        
        self.assertGreater(
            result_blocking['breakdown']['dependencies']['score'],
            result_dependent['breakdown']['dependencies']['score'],
            "Blocking tasks should have higher dependency scores"
        )

    def test_task_sorting_returns_highest_priority_first(self):
        """Test that score_and_sort_tasks returns tasks in correct order."""
        tasks = [
            {
                'id': 1,
                'title': 'Low priority',
                'due_date': (self.today + timedelta(days=30)).isoformat(),
                'estimated_hours': 10,
                'importance': 3,
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'High priority',
                'due_date': (self.today + timedelta(days=1)).isoformat(),
                'estimated_hours': 2,
                'importance': 9,
                'dependencies': []
            },
            {
                'id': 3,
                'title': 'Medium priority',
                'due_date': (self.today + timedelta(days=7)).isoformat(),
                'estimated_hours': 5,
                'importance': 5,
                'dependencies': []
            }
        ]
        
        sorted_tasks = self.scorer.score_and_sort_tasks(tasks)
        
        # Check that tasks are in descending order by score
        for i in range(len(sorted_tasks) - 1):
            self.assertGreaterEqual(
                sorted_tasks[i]['score'],
                sorted_tasks[i + 1]['score'],
                "Tasks should be sorted by score (highest first)"
            )
        
        # The high priority task should be first
        self.assertEqual(
            sorted_tasks[0]['task']['id'],
            2,
            "High priority task should be ranked first"
        )

    def test_invalid_date_format_handled_gracefully(self):
        """Test that invalid date formats are handled without crashing."""
        score, msg = self.scorer.calculate_urgency_score("invalid-date")
        
        self.assertEqual(score, 0, "Invalid dates should score 0")
        self.assertIn("Invalid", msg, "Error message should indicate invalid date")

    def test_missing_importance_uses_default(self):
        """Test that missing importance field uses default value."""
        task = {
            'id': 1,
            'title': 'Task without importance',
            'due_date': self.today.isoformat(),
            'estimated_hours': 3,
            'dependencies': []
        }
        
        result = self.scorer.calculate_task_score(task, [task])
        
        # Should not crash and should have a valid score
        self.assertIsNotNone(result['score'])
        self.assertGreater(result['score'], 0)


class ValidationTests(TestCase):
    """Test cases for task validation functions."""

    def test_validate_task_data_requires_title(self):
        """Test that validation fails when title is missing."""
        task = {
            'due_date': '2025-12-01',
            'estimated_hours': 3,
            'importance': 5
        }
        
        is_valid, error = validate_task_data(task)
        
        self.assertFalse(is_valid, "Validation should fail without title")
        self.assertIn("title", error.lower(), "Error should mention missing title")

    def test_validate_task_data_requires_due_date(self):
        """Test that validation fails when due_date is missing."""
        task = {
            'title': 'Test task',
            'estimated_hours': 3,
            'importance': 5
        }
        
        is_valid, error = validate_task_data(task)
        
        self.assertFalse(is_valid, "Validation should fail without due_date")
        self.assertIn("due_date", error.lower(), "Error should mention missing due_date")

    def test_validate_task_data_checks_date_format(self):
        """Test that validation checks for correct date format."""
        task = {
            'title': 'Test task',
            'due_date': '12/01/2025',  # Wrong format
            'estimated_hours': 3,
            'importance': 5
        }
        
        is_valid, error = validate_task_data(task)
        
        self.assertFalse(is_valid, "Validation should fail with wrong date format")
        self.assertIn("date", error.lower(), "Error should mention date format")

    def test_validate_task_data_checks_importance_range(self):
        """Test that importance must be between 1 and 10."""
        task = {
            'title': 'Test task',
            'due_date': '2025-12-01',
            'estimated_hours': 3,
            'importance': 15  # Out of range
        }
        
        is_valid, error = validate_task_data(task)
        
        self.assertFalse(is_valid, "Validation should fail with importance > 10")
        self.assertIn("importance", error.lower(), "Error should mention importance")

    def test_valid_task_passes_validation(self):
        """Test that a properly formatted task passes validation."""
        task = {
            'title': 'Valid task',
            'due_date': '2025-12-01',
            'estimated_hours': 3,
            'importance': 7,
            'dependencies': []
        }
        
        is_valid, error = validate_task_data(task)
        
        self.assertTrue(is_valid, "Valid task should pass validation")
        self.assertEqual(error, "", "No error message for valid task")


class CircularDependencyTests(TestCase):
    """Test cases for circular dependency detection."""

    def test_detect_simple_circular_dependency(self):
        """Test detection of simple A->B->A circular dependency."""
        tasks = [
            {
                'id': 1,
                'title': 'Task A',
                'due_date': '2025-12-01',
                'dependencies': [2]
            },
            {
                'id': 2,
                'title': 'Task B',
                'due_date': '2025-12-01',
                'dependencies': [1]
            }
        ]
        
        errors = detect_circular_dependencies(tasks)
        
        self.assertGreater(len(errors), 0, "Should detect circular dependency")

    def test_no_error_for_valid_dependencies(self):
        """Test that valid linear dependencies don't trigger errors."""
        tasks = [
            {
                'id': 1,
                'title': 'Task A',
                'due_date': '2025-12-01',
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'Task B',
                'due_date': '2025-12-01',
                'dependencies': [1]
            },
            {
                'id': 3,
                'title': 'Task C',
                'due_date': '2025-12-01',
                'dependencies': [2]
            }
        ]
        
        errors = detect_circular_dependencies(tasks)
        
        self.assertEqual(len(errors), 0, "Valid dependencies should not trigger errors")