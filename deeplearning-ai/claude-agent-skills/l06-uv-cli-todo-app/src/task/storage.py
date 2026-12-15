import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

from task.models import Priority, Task

STORAGE_DIR = Path.home() / ".task"
STORAGE_PATH = STORAGE_DIR / "tasks.json"


def _ensure_storage_exists() -> None:
    """Create storage directory and file if they don't exist."""
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    if not STORAGE_PATH.exists():
        STORAGE_PATH.write_text(json.dumps({"version": 1, "tasks": []}))


def _task_to_dict(task: Task) -> dict:
    """Convert a Task to a JSON-serializable dictionary."""
    return {
        "title": task.title,
        "done": task.done,
        "priority": task.priority.value,
        "created_at": task.created_at.isoformat(),
        "due_date": task.due_date.isoformat() if task.due_date else None,
    }


def _dict_to_task(data: dict) -> Task:
    """Convert a dictionary to a Task object."""
    return Task(
        title=data["title"],
        done=data["done"],
        priority=Priority(data["priority"]),
        created_at=datetime.fromisoformat(data["created_at"]),
        due_date=datetime.fromisoformat(data["due_date"]) if data["due_date"] else None,
    )


def load_tasks() -> list[Task]:
    """Load all tasks from storage."""
    _ensure_storage_exists()
    data = json.loads(STORAGE_PATH.read_text())
    return [_dict_to_task(t) for t in data["tasks"]]


def save_tasks(tasks: list[Task]) -> None:
    """Save all tasks to storage."""
    _ensure_storage_exists()
    data = {"version": 1, "tasks": [_task_to_dict(t) for t in tasks]}
    # Write to a temp file in the same directory, then atomically replace,
    # so a crash or full disk never leaves tasks.json truncated.
    fd, tmp_path = tempfile.mkstemp(dir=STORAGE_PATH.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(json.dumps(data, indent=2))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, STORAGE_PATH)
    except BaseException:
        Path(tmp_path).unlink(missing_ok=True)
        raise


def add_task(task: Task) -> None:
    """Add a task and save to storage."""
    tasks = load_tasks()
    tasks.append(task)
    save_tasks(tasks)


def get_tasks_with_ids(
    done: bool | None = None,
    priority: Priority | None = None,
) -> list[tuple[int, Task]]:
    """Get (storage ID, task) pairs with optional filtering.

    IDs are the 1-indexed positions in the full task list, so they stay valid
    for edit/done/clear even when the result is filtered.
    """
    pairs = list(enumerate(load_tasks(), start=1))

    if done is not None:
        pairs = [(i, t) for i, t in pairs if t.done == done]

    if priority is not None:
        pairs = [(i, t) for i, t in pairs if t.priority == priority]

    return pairs


def get_tasks(
    done: bool | None = None,
    priority: Priority | None = None,
) -> list[Task]:
    """Get tasks with optional filtering."""
    return [t for _, t in get_tasks_with_ids(done=done, priority=priority)]


def delete_task(task_id: int, expected: Task | None = None) -> bool:
    """Delete a task by its 1-indexed ID.

    If ``expected`` is given, the task is only deleted when the task currently
    at that ID still equals it (guards against the file changing between a
    confirmation prompt and the delete). Returns True if a task was deleted.
    """
    tasks = load_tasks()
    if task_id < 1 or task_id > len(tasks):
        return False
    if expected is not None and tasks[task_id - 1] != expected:
        return False
    del tasks[task_id - 1]
    save_tasks(tasks)
    return True
