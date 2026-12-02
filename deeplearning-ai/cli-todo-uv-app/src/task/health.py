"""Lightweight health check helper for the task CLI."""

from importlib.metadata import PackageNotFoundError, version


def health_check() -> dict[str, str]:
    """Return a basic status report confirming the package is importable.

    Has no side effects: it does not read or write task storage.
    """
    try:
        pkg_version = version("task-cli")
    except PackageNotFoundError:
        pkg_version = "unknown"
    return {"status": "ok", "version": pkg_version}
