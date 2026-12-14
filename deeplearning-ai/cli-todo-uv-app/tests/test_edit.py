"""Tests for the edit command."""

import json

from task.commands import app


class TestEdit:
    """Test suite for edit command."""

    # --- Successful edits ---

    def test_edits_title_only(self, runner, sample_data, temp_storage):
        """Test editing only the title leaves the priority unchanged."""
        result = runner.invoke(app, ["edit", "1", "--title", "Renamed task"])

        assert result.exit_code == 0
        assert "Updated task 1" in result.output

        data = json.loads(temp_storage.read_text())
        assert data["tasks"][0]["title"] == "Renamed task"
        assert data["tasks"][0]["priority"] == "low"

    def test_edits_priority_only(self, runner, sample_data, temp_storage):
        """Test editing only the priority leaves the title unchanged."""
        result = runner.invoke(app, ["edit", "1", "--priority", "high"])

        assert result.exit_code == 0
        assert "Updated task 1" in result.output

        data = json.loads(temp_storage.read_text())
        assert data["tasks"][0]["title"] == "First task"
        assert data["tasks"][0]["priority"] == "high"

    def test_edits_title_and_priority(self, runner, sample_data, temp_storage):
        """Test editing both title and priority at once."""
        result = runner.invoke(
            app, ["edit", "1", "--title", "Both changed", "--priority", "medium"]
        )

        assert result.exit_code == 0
        data = json.loads(temp_storage.read_text())
        assert data["tasks"][0]["title"] == "Both changed"
        assert data["tasks"][0]["priority"] == "medium"

    def test_priority_is_case_insensitive(self, runner, sample_data, temp_storage):
        """Test that priority values are accepted regardless of case."""
        result = runner.invoke(app, ["edit", "1", "--priority", "HiGh"])

        assert result.exit_code == 0
        data = json.loads(temp_storage.read_text())
        assert data["tasks"][0]["priority"] == "high"

    def test_short_flags(self, runner, sample_data, temp_storage):
        """Test editing with -t and -p short flags."""
        result = runner.invoke(app, ["edit", "2", "-t", "Short flags", "-p", "low"])

        assert result.exit_code == 0
        data = json.loads(temp_storage.read_text())
        assert data["tasks"][1]["title"] == "Short flags"
        assert data["tasks"][1]["priority"] == "low"

    def test_title_whitespace_is_stripped(self, runner, sample_data, temp_storage):
        """Test that surrounding whitespace in the title is stripped."""
        result = runner.invoke(app, ["edit", "1", "-t", "   Padded title   "])

        assert result.exit_code == 0
        data = json.loads(temp_storage.read_text())
        assert data["tasks"][0]["title"] == "Padded title"

    def test_displays_table_after_edit(self, runner, sample_data):
        """Test that the task table is shown after a successful edit."""
        result = runner.invoke(app, ["edit", "1", "-t", "Shown in table"])

        assert result.exit_code == 0
        assert "Priority" in result.output
        assert "Status" in result.output
        assert "Shown in table" in result.output
        assert "Second task" in result.output

    def test_other_tasks_untouched(self, runner, sample_data, temp_storage):
        """Test that editing one task does not modify the others."""
        original_second = sample_data["tasks"][1]

        result = runner.invoke(app, ["edit", "1", "-t", "Changed", "-p", "medium"])

        assert result.exit_code == 0
        data = json.loads(temp_storage.read_text())
        assert len(data["tasks"]) == 2
        assert data["tasks"][1] == original_second

    def test_edit_preserves_other_fields(self, runner, sample_data, temp_storage):
        """Test that done, created_at and due_date are preserved on edit."""
        result = runner.invoke(app, ["edit", "2", "-t", "Still done"])

        assert result.exit_code == 0
        task = json.loads(temp_storage.read_text())["tasks"][1]
        original = sample_data["tasks"][1]
        assert task["done"] is True
        assert task["created_at"] == original["created_at"]
        assert task["due_date"] == original["due_date"]

    # --- Invalid input (exit 2) ---

    def test_no_options_shows_warning(self, runner, sample_data, temp_storage):
        """Test that no options shows a warning, exits 2, and changes nothing."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["edit", "1"])

        assert result.exit_code == 2
        assert "no edits were done, specify title or priority" in result.output
        assert temp_storage.read_text() == before

    def test_empty_title_rejected(self, runner, sample_data, temp_storage):
        """Test that an empty title is rejected."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["edit", "1", "-t", ""])

        assert result.exit_code == 2
        assert "Title cannot be empty" in result.output
        assert temp_storage.read_text() == before

    def test_whitespace_title_rejected(self, runner, sample_data, temp_storage):
        """Test that a whitespace-only title is rejected."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["edit", "1", "-t", "   "])

        assert result.exit_code == 2
        assert "Title cannot be empty" in result.output
        assert temp_storage.read_text() == before

    def test_invalid_priority_rejected(self, runner, sample_data, temp_storage):
        """Test that an invalid priority value is rejected."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["edit", "1", "-p", "urgent"])

        assert result.exit_code == 2
        assert "Invalid priority: urgent" in result.output
        assert temp_storage.read_text() == before

    def test_task_id_zero_rejected(self, runner, sample_data, temp_storage):
        """Test that task ID 0 is rejected."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["edit", "0", "-t", "Nope"])

        assert result.exit_code == 2
        assert "Task ID must be positive" in result.output
        assert temp_storage.read_text() == before

    def test_task_id_negative_rejected(self, runner, sample_data, temp_storage):
        """Test that a negative task ID is rejected.

        '--' stops option parsing so '-1' is treated as the positional ID.
        """
        before = temp_storage.read_text()

        result = runner.invoke(app, ["edit", "-t", "Nope", "--", "-1"])

        assert result.exit_code == 2
        assert "Task ID must be positive" in result.output
        assert temp_storage.read_text() == before

    # --- Not found (exit 1) ---

    def test_task_not_found(self, runner, sample_data, temp_storage):
        """Test that a nonexistent task ID exits with code 1."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["edit", "999", "-t", "Ghost"])

        assert result.exit_code == 1
        assert "Task 999 not found" in result.output
        assert temp_storage.read_text() == before

    def test_task_not_found_in_empty_storage(self, runner, temp_storage):
        """Test editing when there are no tasks exits with code 1."""
        result = runner.invoke(app, ["edit", "1", "-t", "Ghost"])

        assert result.exit_code == 1
        assert "Task 1 not found" in result.output
