"""Tests for the edit command."""

import json

from task.commands import app


class TestEdit:
    """Test suite for edit command."""

    # --- Successful edits -------------------------------------------------

    def test_edits_title(self, runner, sample_data):
        """Test editing the title of a task."""
        result = runner.invoke(app, ["edit", "1", "--title", "Renamed task"])

        assert result.exit_code == 0
        assert "Updated task 1" in result.output

        from task.storage import load_tasks
        tasks = load_tasks()
        assert tasks[0].title == "Renamed task"
        assert tasks[0].priority.value == "low"

    def test_edits_title_short_flag(self, runner, sample_data):
        """Test editing the title with the -t short flag."""
        result = runner.invoke(app, ["edit", "1", "-t", "Short flag title"])

        assert result.exit_code == 0

        from task.storage import load_tasks
        tasks = load_tasks()
        assert tasks[0].title == "Short flag title"

    def test_edits_priority(self, runner, sample_data):
        """Test editing the priority of a task."""
        result = runner.invoke(app, ["edit", "1", "--priority", "high"])

        assert result.exit_code == 0
        assert "Updated task 1" in result.output

        from task.storage import load_tasks
        tasks = load_tasks()
        assert tasks[0].priority.value == "high"
        assert tasks[0].title == "First task"

    def test_edits_priority_case_insensitive(self, runner, sample_data):
        """Test that priority is accepted regardless of case."""
        result = runner.invoke(app, ["edit", "1", "-p", "MeDiUm"])

        assert result.exit_code == 0

        from task.storage import load_tasks
        tasks = load_tasks()
        assert tasks[0].priority.value == "medium"

    def test_edits_priority_uppercase(self, runner, sample_data):
        """Test that an all-uppercase priority is accepted."""
        result = runner.invoke(app, ["edit", "2", "--priority", "LOW"])

        assert result.exit_code == 0

        from task.storage import load_tasks
        tasks = load_tasks()
        assert tasks[1].priority.value == "low"

    def test_edits_title_and_priority(self, runner, sample_data):
        """Test editing both title and priority at once."""
        result = runner.invoke(
            app, ["edit", "2", "--title", "Both changed", "--priority", "medium"]
        )

        assert result.exit_code == 0
        assert "Updated task 2" in result.output

        from task.storage import load_tasks
        tasks = load_tasks()
        assert tasks[1].title == "Both changed"
        assert tasks[1].priority.value == "medium"

    def test_title_is_stripped(self, runner, sample_data):
        """Test that surrounding whitespace is stripped from the new title."""
        result = runner.invoke(app, ["edit", "1", "--title", "   Padded title  "])

        assert result.exit_code == 0

        from task.storage import load_tasks
        tasks = load_tasks()
        assert tasks[0].title == "Padded title"

    def test_preserves_other_fields(self, runner, sample_data):
        """Test that done, created_at, and due_date are not changed by edit."""
        result = runner.invoke(app, ["edit", "2", "--title", "Still done"])

        assert result.exit_code == 0

        from task.storage import load_tasks
        tasks = load_tasks()
        assert tasks[1].done is True
        assert tasks[1].created_at.isoformat() == "2025-01-02T10:00:00"
        assert tasks[1].due_date.isoformat() == "2025-12-31T00:00:00"

    def test_displays_table_after_edit(self, runner, sample_data):
        """Test that the task table is displayed after a successful edit."""
        result = runner.invoke(app, ["edit", "1", "--title", "Shown in table"])

        assert result.exit_code == 0
        assert "Shown in table" in result.output
        assert "Second task" in result.output
        assert "Priority" in result.output
        assert "2 tasks (1 pending, 1 done)" in result.output

    def test_other_tasks_unchanged(self, runner, sample_data):
        """Test that only the specified task is edited."""
        runner.invoke(app, ["add", "Third task", "-p", "medium"])

        result = runner.invoke(
            app, ["edit", "2", "--title", "Edited", "--priority", "low"]
        )

        assert result.exit_code == 0

        from task.storage import load_tasks
        tasks = load_tasks()
        assert len(tasks) == 3
        assert tasks[0].title == "First task"
        assert tasks[0].priority.value == "low"
        assert tasks[0].done is False
        assert tasks[1].title == "Edited"
        assert tasks[1].priority.value == "low"
        assert tasks[2].title == "Third task"
        assert tasks[2].priority.value == "medium"
        assert tasks[2].done is False

    def test_edits_last_task(self, runner, sample_data):
        """Test editing the last task (boundary case)."""
        result = runner.invoke(app, ["edit", "2", "--title", "Last edited"])

        assert result.exit_code == 0

        from task.storage import load_tasks
        tasks = load_tasks()
        assert tasks[1].title == "Last edited"

    # --- No options -------------------------------------------------------

    def test_no_options_shows_message(self, runner, sample_data):
        """Test that calling edit without options warns and changes nothing."""
        before = sample_data["tasks"]

        result = runner.invoke(app, ["edit", "1"])

        assert result.exit_code == 2
        assert "no edits were done, specify title or priority" in result.output

        stored = json.loads(_storage_text())
        assert stored["tasks"] == before

    # --- Invalid input ----------------------------------------------------

    def test_empty_title_shows_error(self, runner, sample_data):
        """Test that an empty title is rejected."""
        result = runner.invoke(app, ["edit", "1", "--title", ""])

        assert result.exit_code == 2
        assert "Title cannot be empty" in result.output

        from task.storage import load_tasks
        assert load_tasks()[0].title == "First task"

    def test_whitespace_title_shows_error(self, runner, sample_data):
        """Test that a whitespace-only title is rejected."""
        result = runner.invoke(app, ["edit", "1", "--title", "   "])

        assert result.exit_code == 2
        assert "Title cannot be empty" in result.output

        from task.storage import load_tasks
        assert load_tasks()[0].title == "First task"

    def test_invalid_priority_shows_error(self, runner, sample_data):
        """Test that an unknown priority is rejected."""
        result = runner.invoke(app, ["edit", "1", "--priority", "urgent"])

        assert result.exit_code == 2
        assert "Invalid priority: urgent" in result.output

        from task.storage import load_tasks
        assert load_tasks()[0].priority.value == "low"

    def test_invalid_priority_does_not_apply_title(self, runner, sample_data):
        """Test that a valid title is not saved when priority is invalid."""
        result = runner.invoke(
            app, ["edit", "1", "--title", "Should not save", "--priority", "bogus"]
        )

        assert result.exit_code == 2

        from task.storage import load_tasks
        assert load_tasks()[0].title == "First task"

    # --- Task ID validation -----------------------------------------------

    def test_invalid_task_id_zero(self, runner, sample_data):
        """Test that task ID of 0 shows error."""
        result = runner.invoke(app, ["edit", "0", "--title", "Nope"])

        assert result.exit_code == 2
        assert "Task ID must be positive" in result.output

    def test_invalid_task_id_negative(self, runner, sample_data):
        """Test that a negative task ID shows error ("--" stops option parsing)."""
        result = runner.invoke(app, ["edit", "--title", "Nope", "--", "-1"])

        assert result.exit_code == 2
        assert "Task ID must be positive" in result.output

        from task.storage import load_tasks
        tasks = load_tasks()
        assert [t.title for t in tasks] == ["First task", "Second task"]

    def test_invalid_task_id_too_high(self, runner, sample_data):
        """Test that task ID beyond range shows error."""
        result = runner.invoke(app, ["edit", "999", "--title", "Nope"])

        assert result.exit_code == 1
        assert "Task 999 not found" in result.output

    def test_task_id_one_past_last(self, runner, sample_data):
        """Test that ID just past the last task is not found (boundary)."""
        result = runner.invoke(app, ["edit", "3", "--priority", "high"])

        assert result.exit_code == 1
        assert "Task 3 not found" in result.output

    def test_edit_on_empty_storage_fails(self, runner, temp_storage):
        """Test that editing when there are no tasks shows error."""
        result = runner.invoke(app, ["edit", "1", "--title", "Nope"])

        assert result.exit_code == 1
        assert "Task 1 not found" in result.output

    def test_non_integer_task_id(self, runner, sample_data):
        """Test that a non-integer task ID is rejected by Typer."""
        result = runner.invoke(app, ["edit", "abc", "--title", "Nope"])

        assert result.exit_code == 2


def _storage_text():
    """Read raw storage contents from the patched storage path."""
    from task import storage
    return storage.STORAGE_PATH.read_text()
