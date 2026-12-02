"""Tests for the health_check helper."""

from task.health import health_check


def test_health_check_reports_ok():
    result = health_check()

    assert result["status"] == "ok"
    assert isinstance(result["version"], str)
