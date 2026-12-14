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


class TestEditUncovered:
    """Additional edit scenarios not covered by TestEdit."""

    # --- No options: precedence and no side effects -----------------------

    def test_no_options_does_not_show_table(self, runner, sample_data):
        """Test that no table or success message is shown when nothing is edited."""
        result = runner.invoke(app, ["edit", "1"])

        assert result.exit_code == 2
        assert "Updated" not in result.output
        assert "Priority" not in result.output
        assert "First task" not in result.output

    def test_no_options_on_missing_task_warns_first(self, runner, sample_data):
        """Test that the no-options warning takes precedence over not-found."""
        result = runner.invoke(app, ["edit", "999"])

        assert result.exit_code == 2
        assert "no edits were done, specify title or priority" in result.output
        assert "not found" not in result.output

    def test_no_options_on_empty_storage(self, runner, temp_storage):
        """Test the no-options warning when storage is empty."""
        result = runner.invoke(app, ["edit", "1"])

        assert result.exit_code == 2
        assert "no edits were done, specify title or priority" in result.output
        assert json.loads(temp_storage.read_text())["tasks"] == []

    # --- Short flags / option syntax --------------------------------------

    def test_short_flags_combined(self, runner, sample_data):
        """Test editing both fields using -t and -p together."""
        result = runner.invoke(app, ["edit", "1", "-t", "Short both", "-p", "high"])

        assert result.exit_code == 0
        assert "Updated task 1" in result.output

        from task.storage import load_tasks
        task = load_tasks()[0]
        assert task.title == "Short both"
        assert task.priority.value == "high"

    def test_options_before_task_id(self, runner, sample_data):
        """Test that options may precede the positional task ID."""
        result = runner.invoke(app, ["edit", "--priority", "medium", "2"])

        assert result.exit_code == 0

        from task.storage import load_tasks
        assert load_tasks()[1].priority.value == "medium"

    def test_missing_task_id(self, runner, sample_data):
        """Test that omitting the task ID is a usage error."""
        result = runner.invoke(app, ["edit", "--title", "No id"])

        assert result.exit_code == 2

        from task.storage import load_tasks
        assert [t.title for t in load_tasks()] == ["First task", "Second task"]

    def test_priority_option_without_value(self, runner, sample_data):
        """Test that --priority with no value is a usage error."""
        result = runner.invoke(app, ["edit", "1", "--priority"])

        assert result.exit_code == 2

    # --- Success-path details ---------------------------------------------

    def test_priority_edit_preserves_done_and_dates(self, runner, sample_data):
        """Test that a priority-only edit leaves done/created_at/due_date intact."""
        result = runner.invoke(app, ["edit", "2", "-p", "low"])

        assert result.exit_code == 0

        from task.storage import load_tasks
        task = load_tasks()[1]
        assert task.title == "Second task"
        assert task.done is True
        assert task.created_at.isoformat() == "2025-01-02T10:00:00"
        assert task.due_date.isoformat() == "2025-12-31T00:00:00"

    def test_same_priority_still_succeeds(self, runner, sample_data):
        """Test that setting the current priority again is a successful no-op."""
        result = runner.invoke(app, ["edit", "1", "--priority", "low"])

        assert result.exit_code == 0
        assert "Updated task 1" in result.output

        from task.storage import load_tasks
        assert load_tasks()[0].priority.value == "low"

    def test_title_internal_whitespace_preserved(self, runner, sample_data):
        """Test that only outer whitespace is stripped, inner spacing is kept."""
        result = runner.invoke(app, ["edit", "1", "--title", "  a   b  "])

        assert result.exit_code == 0

        from task.storage import load_tasks
        assert load_tasks()[0].title == "a   b"

    def test_unicode_title(self, runner, sample_data):
        """Test that a non-ASCII title is saved and displayed."""
        result = runner.invoke(app, ["edit", "1", "--title", "Café über naïve"])

        assert result.exit_code == 0
        assert "Café über naïve" in result.output

        from task.storage import load_tasks
        assert load_tasks()[0].title == "Café über naïve"

    def test_table_shows_new_priority(self, runner, sample_data):
        """Test that the displayed table reflects the edited priority."""
        result = runner.invoke(app, ["edit", "1", "--priority", "medium"])

        assert result.exit_code == 0
        assert "medium" in result.output

    def test_successive_edits_accumulate(self, runner, sample_data):
        """Test that a second edit builds on the persisted first edit."""
        runner.invoke(app, ["edit", "1", "--title", "Step one"])
        result = runner.invoke(app, ["edit", "1", "--priority", "high"])

        assert result.exit_code == 0

        from task.storage import load_tasks
        task = load_tasks()[0]
        assert task.title == "Step one"
        assert task.priority.value == "high"

    def test_edit_does_not_change_task_count(self, runner, sample_data):
        """Test that edit neither adds nor removes tasks."""
        result = runner.invoke(app, ["edit", "1", "-t", "X", "-p", "high"])

        assert result.exit_code == 0

        stored = json.loads(_storage_text())
        assert stored["version"] == 1
        assert len(stored["tasks"]) == 2

    # --- Failure paths leave storage untouched / no table -----------------

    def test_not_found_leaves_storage_unchanged(self, runner, sample_data):
        """Test that a not-found error does not rewrite storage or show a table."""
        before = _storage_text()

        result = runner.invoke(app, ["edit", "5", "--title", "Nope"])

        assert result.exit_code == 1
        assert _storage_text() == before
        assert "Updated" not in result.output
        assert "Priority" not in result.output

    def test_whitespace_title_does_not_apply_priority(self, runner, sample_data):
        """Test that a valid priority is not saved when the title is blank."""
        result = runner.invoke(app, ["edit", "1", "--title", "  ", "--priority", "high"])

        assert result.exit_code == 2
        assert "Title cannot be empty" in result.output

        from task.storage import load_tasks
        assert load_tasks()[0].priority.value == "low"

    def test_invalid_priority_message_lists_choices(self, runner, sample_data):
        """Test that the invalid-priority error tells the user valid values."""
        result = runner.invoke(app, ["edit", "1", "-p", "critical"])

        assert result.exit_code == 2
        assert "low, medium, or high" in result.output

    def test_input_validated_before_task_id(self, runner, sample_data):
        """Test that invalid priority is reported before an invalid task ID."""
        result = runner.invoke(app, ["edit", "0", "--priority", "nope"])

        assert result.exit_code == 2
        assert "Invalid priority: nope" in result.output
        assert "Task ID must be positive" not in result.output

    def test_empty_title_on_missing_task_reports_title_error(self, runner, sample_data):
        """Test that empty-title validation happens before task lookup."""
        result = runner.invoke(app, ["edit", "999", "--title", ""])

        assert result.exit_code == 2
        assert "Title cannot be empty" in result.output
        assert "not found" not in result.output
