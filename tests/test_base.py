"""General mirakuru library tests."""

import errno
from unittest.mock import patch

from mirakuru import *  # noqa: F403
from mirakuru.base import cleanup_subprocesses


def test_importing_mirakuru() -> None:
    """Test if all most commonly used classes are imported by default."""
    assert "Executor" in globals()
    assert "SimpleExecutor" in globals()
    assert "OutputExecutor" in globals()
    assert "TCPExecutor" in globals()
    assert "HTTPExecutor" in globals()
    assert "PidExecutor" in globals()
    assert "UnixSocketExecutor" in globals()
    assert "ExecutorError" in globals()
    assert "TimeoutExpired" in globals()
    assert "AlreadyRunning" in globals()
    assert "ExecutorNotRunning" in globals()
    assert "ProcessExitedWithError" in globals()


def test_cleanup_subprocesses_logs_unexpected_kill_error() -> None:
    """An unexpected error while killing a leaked process is logged."""
    with (
        patch("mirakuru.base_env.processes_with_env", return_value={1}),
        patch(
            "os.kill",
            side_effect=OSError(errno.EPERM, "Operation not permitted"),
        ),
        patch("mirakuru.base.LOG.error") as log_error,
    ):
        cleanup_subprocesses()

    log_error.assert_called_once()
