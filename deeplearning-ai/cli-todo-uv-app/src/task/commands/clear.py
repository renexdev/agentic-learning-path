from typing import Annotated

import typer

from task import display
from task.constants import EXIT_ERROR, EXIT_INVALID_INPUT
from task.storage import load_tasks, save_tasks

app = typer.Typer()


@app.command()
def clear(
    task_id: Annotated[int, typer.Argument(help="task ID to delete")],
    force: Annotated[
        bool, typer.Option("--force", "-f", help="skip confirmation")
    ] = False,
) -> None:
    """Delete a single task permanently."""
    if task_id < 1:
        display.error("Task ID must be positive")
        raise typer.Exit(EXIT_INVALID_INPUT)

    tasks = load_tasks()
    if task_id > len(tasks):
        display.error(f"Task {task_id} not found")
        raise typer.Exit(EXIT_ERROR)

    task = tasks[task_id - 1]
    if not force:
        confirm = typer.confirm(f"Delete '{task.title}'?", default=False)
        if not confirm:
            display.info("Cancelled")
            raise typer.Abort()

    # Delete from the list the user confirmed against, not a fresh reload
    tasks.pop(task_id - 1)
    save_tasks(tasks)
    display.success(f"Deleted '{task.title}'")
