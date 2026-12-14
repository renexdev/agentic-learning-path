"""Tests for the clear command."""

import json

from task.commands import app


class TestClear:
    """Test suite for clear command."""

    # --- Confirmation flow ------------------------------------------------

    def test_confirmed_deletes_task(self, runner, sample_data):
        """Test that answering 'y' deletes the task."""
        result = runner.invoke(app, ["clear", "1"], input="y\n")

        assert result.exit_code == 0
        assert "Delete 'First task'?" in result.output
        assert "Deleted 'First task'" in result.output

        from task.storage import load_tasks
        tasks = load_tasks()
        assert [t.title for t in tasks] == ["Second task"]

    def test_declined_cancels(self, runner, sample_data):
        """Test that answering 'n' cancels and leaves storage unchanged."""
        before = _storage_text()

        result = runner.invoke(app, ["clear", "1"], input="n\n")

        assert result.exit_code == 1
        assert "Cancelled" in result.output
        assert "Aborted" in result.output  # "Aborted!" or "Aborted." depending on Click version
        assert "Deleted" not in result.output
        assert _storage_text() == before

    def test_empty_input_defaults_to_no(self, runner, sample_data):
        """Test that pressing Enter uses the default (No) and cancels."""
        before = _storage_text()

        result = runner.invoke(app, ["clear", "2"], input="\n")

        assert result.exit_code == 1
        assert "Delete 'Second task'?" in result.output
        assert "[y/N]" in result.output
        assert "Cancelled" in result.output
        assert _storage_text() == before

    # --- Force flag -------------------------------------------------------

    def test_force_skips_confirmation(self, runner, sample_data):
        """Test that --force deletes without prompting."""
        result = runner.invoke(app, ["clear", "1", "--force"])

        assert result.exit_code == 0
        assert "Delete 'First task'?" not in result.output
        assert "Deleted 'First task'" in result.output

        from task.storage import load_tasks
        assert [t.title for t in load_tasks()] == ["Second task"]

    def test_force_short_flag(self, runner, sample_data):
        """Test that -f deletes without prompting."""
        result = runner.invoke(app, ["clear", "2", "-f"])

        assert result.exit_code == 0
        assert "?" not in result.output
        assert "Deleted 'Second task'" in result.output

        from task.storage import load_tasks
        assert [t.title for t in load_tasks()] == ["First task"]

    # --- Reindexing / state -----------------------------------------------

    def test_remaining_tasks_reindex(self, runner, sample_data):
        """Test that after deleting task 1, task 2 becomes task 1 intact."""
        result = runner.invoke(app, ["clear", "1", "--force"])

        assert result.exit_code == 0

        from task.storage import load_tasks
        tasks = load_tasks()
        assert len(tasks) == 1
        assert tasks[0].title == "Second task"
        assert tasks[0].done is True
        assert tasks[0].priority.value == "high"
        assert tasks[0].created_at.isoformat() == "2025-01-02T10:00:00"
        assert tasks[0].due_date.isoformat() == "2025-12-31T00:00:00"

        # Old ID 2 no longer exists
        result = runner.invoke(app, ["clear", "2", "--force"])
        assert result.exit_code == 1
        assert "Task 2 not found" in result.output

    def test_deletes_middle_task(self, runner, sample_data):
        """Test deleting a middle task keeps order of the others."""
        runner.invoke(app, ["add", "Third task", "-p", "medium"])

        result = runner.invoke(app, ["clear", "2", "--force"])

        assert result.exit_code == 0
        assert "Deleted 'Second task'" in result.output

        from task.storage import load_tasks
        tasks = load_tasks()
        assert [t.title for t in tasks] == ["First task", "Third task"]
        assert tasks[0].priority.value == "low"
        assert tasks[1].priority.value == "medium"

    def test_deletes_last_remaining_task(self, runner, sample_data):
        """Test deleting tasks until storage is empty."""
        runner.invoke(app, ["clear", "1", "--force"])

        result = runner.invoke(app, ["clear", "1"], input="y\n")

        assert result.exit_code == 0
        assert "Deleted 'Second task'" in result.output

        from task.storage import load_tasks
        assert load_tasks() == []
        assert json.loads(_storage_text())["tasks"] == []

    # --- Task ID validation -----------------------------------------------

    def test_invalid_task_id_zero(self, runner, sample_data):
        """Test that task ID of 0 shows error and does not prompt."""
        before = _storage_text()

        result = runner.invoke(app, ["clear", "0"])

        assert result.exit_code == 2
        assert "Task ID must be positive" in result.output
        assert "Delete" not in result.output
        assert _storage_text() == before

    def test_invalid_task_id_negative(self, runner, sample_data):
        """Test that a negative task ID shows error ("--" stops option parsing)."""
        before = _storage_text()

        result = runner.invoke(app, ["clear", "--force", "--", "-1"])

        assert result.exit_code == 2
        assert "Task ID must be positive" in result.output
        assert _storage_text() == before

    def test_invalid_task_id_too_high(self, runner, sample_data):
        """Test that task ID beyond range shows error."""
        before = _storage_text()

        result = runner.invoke(app, ["clear", "999", "--force"])

        assert result.exit_code == 1
        assert "Task 999 not found" in result.output
        assert _storage_text() == before

    def test_task_id_one_past_last(self, runner, sample_data):
        """Test that ID just past the last task is not found and not prompted."""
        result = runner.invoke(app, ["clear", "3"])

        assert result.exit_code == 1
        assert "Task 3 not found" in result.output
        assert "Delete" not in result.output

    def test_clear_on_empty_storage_fails(self, runner, temp_storage):
        """Test that clearing when there are no tasks shows error."""
        result = runner.invoke(app, ["clear", "1", "--force"])

        assert result.exit_code == 1
        assert "Task 1 not found" in result.output

    def test_non_integer_task_id(self, runner, sample_data):
        """Test that a non-integer task ID is rejected by Typer."""
        before = _storage_text()

        result = runner.invoke(app, ["clear", "abc", "--force"])

        assert result.exit_code == 2
        assert _storage_text() == before


def _storage_text():
    """Read raw storage contents from the patched storage path."""
    from task import storage
    return storage.STORAGE_PATH.read_text()
