"""Tests for the clear command."""

import json

import pytest

from task.commands import app
from task.storage import load_tasks


class TestClearConfirmation:
    """Interactive confirmation behaviour."""

    def test_prompts_with_task_title(self, runner, sample_data):
        """Test that the prompt names the task being deleted."""
        result = runner.invoke(app, ["clear", "1"], input="n\n")

        assert "Delete 'First task'? [y/N]" in result.output

    def test_confirmed_deletes_task(self, runner, sample_data):
        """Test that answering 'y' deletes the task."""
        result = runner.invoke(app, ["clear", "1"], input="y\n")

        assert result.exit_code == 0
        assert "Deleted 'First task'" in result.output

        tasks = load_tasks()
        assert len(tasks) == 1
        assert tasks[0].title == "Second task"

    def test_declined_cancels(self, runner, sample_data, temp_storage):
        """Test that answering 'n' cancels and leaves storage unchanged."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["clear", "1"], input="n\n")

        assert result.exit_code == 1
        assert "Cancelled" in result.output
        assert "Deleted" not in result.output
        assert temp_storage.read_text() == before

    def test_default_answer_is_no(self, runner, sample_data, temp_storage):
        """Test that pressing Enter uses the default (No) and cancels."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["clear", "1"], input="\n")

        assert result.exit_code == 1
        assert "Cancelled" in result.output
        assert temp_storage.read_text() == before


class TestClearForce:
    """Skipping confirmation with --force / -f."""

    @pytest.mark.parametrize("flag", ["--force", "-f"])
    def test_force_deletes_without_prompt(self, runner, sample_data, flag):
        """Test that --force/-f deletes without asking."""
        result = runner.invoke(app, ["clear", "2", flag])

        assert result.exit_code == 0
        assert "Deleted 'Second task'" in result.output
        assert "[y/N]" not in result.output

        tasks = load_tasks()
        assert [t.title for t in tasks] == ["First task"]


class TestClearValidation:
    """Invalid and missing task IDs."""

    def test_zero_id_is_invalid(self, runner, sample_data, temp_storage):
        """Test that ID 0 is rejected with exit code 2."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["clear", "0"])

        assert result.exit_code == 2
        assert "Task ID must be positive" in result.output
        assert temp_storage.read_text() == before

    def test_negative_id_is_invalid(self, runner, sample_data, temp_storage):
        """Test that a negative ID is rejected with exit code 2."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["clear", "--", "-1"])

        assert result.exit_code == 2
        assert "Task ID must be positive" in result.output
        assert temp_storage.read_text() == before

    def test_not_found(self, runner, sample_data, temp_storage):
        """Test that a nonexistent ID errors and leaves storage unchanged."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["clear", "999"])

        assert result.exit_code == 1
        assert "Task 999 not found" in result.output
        assert "[y/N]" not in result.output
        assert temp_storage.read_text() == before

    def test_not_found_with_force(self, runner, sample_data, temp_storage):
        """Test that --force does not bypass the not-found check."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["clear", "3", "--force"])

        assert result.exit_code == 1
        assert "Task 3 not found" in result.output
        assert temp_storage.read_text() == before

    def test_empty_storage(self, runner, temp_storage):
        """Test that clearing from empty storage errors."""
        before = temp_storage.read_text()

        result = runner.invoke(app, ["clear", "1", "--force"])

        assert result.exit_code == 1
        assert "Task 1 not found" in result.output
        assert temp_storage.read_text() == before


class TestClearStorageEffects:
    """Effects of a delete on the remaining tasks."""

    def test_other_tasks_untouched(self, runner, temp_storage):
        """Test that only the specified task is removed."""
        runner.invoke(app, ["add", "Task A", "-p", "high"])
        runner.invoke(app, ["add", "Task B"])
        runner.invoke(app, ["add", "Task C", "-d", "2025-12-31"])
        before = json.loads(temp_storage.read_text())["tasks"]

        result = runner.invoke(app, ["clear", "2", "--force"])

        assert result.exit_code == 0
        after = json.loads(temp_storage.read_text())["tasks"]
        assert after == [before[0], before[2]]

    def test_remaining_tasks_renumber(self, runner, sample_data):
        """Test that deleting task 1 makes the old task 2 the new task 1."""
        runner.invoke(app, ["clear", "1", "--force"])

        result = runner.invoke(app, ["clear", "1"], input="y\n")

        assert result.exit_code == 0
        assert "Delete 'Second task'?" in result.output
        assert "Deleted 'Second task'" in result.output
        assert load_tasks() == []

    def test_old_last_id_no_longer_exists(self, runner, sample_data):
        """Test that the previous last ID is gone after a delete."""
        runner.invoke(app, ["clear", "1", "--force"])

        result = runner.invoke(app, ["clear", "2", "--force"])

        assert result.exit_code == 1
        assert "Task 2 not found" in result.output

    def test_delete_last_task(self, runner, sample_data):
        """Test deleting the last task (boundary case)."""
        result = runner.invoke(app, ["clear", "2"], input="y\n")

        assert result.exit_code == 0
        tasks = load_tasks()
        assert len(tasks) == 1
        assert tasks[0].title == "First task"
        assert tasks[0].done is False


class TestClearRobustness:
    """Concurrent changes and unusual titles."""

    def test_task_changed_after_confirmation_is_not_deleted(
        self, runner, sample_data, temp_storage, monkeypatch
    ):
        """Test that a task replaced while the prompt is open is not deleted."""
        import typer

        from task import storage

        def confirm_after_concurrent_delete(*args, **kwargs):
            # Another process removes task 1 while we wait for the answer
            storage.delete_task(1)
            return True

        monkeypatch.setattr(typer, "confirm", confirm_after_concurrent_delete)

        result = runner.invoke(app, ["clear", "1"])

        assert result.exit_code == 1
        assert "nothing deleted" in result.output
        assert [t.title for t in load_tasks()] == ["Second task"]

    def test_title_with_markup_deletes_cleanly(self, runner, temp_storage):
        """Test that Rich markup in a title does not crash after deleting."""
        runner.invoke(app, ["add", "oops[/]"])

        result = runner.invoke(app, ["clear", "1", "--force"])

        assert result.exit_code == 0
        assert "Deleted 'oops[/]'" in result.output
        assert load_tasks() == []
