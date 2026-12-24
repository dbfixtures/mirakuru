"""General mirakuru library tests."""

import errno
import os
import subprocess
from collections.abc import Callable
from unittest.mock import patch

import pytest

from mirakuru import *  # noqa: F403
from mirakuru.base import ENV_UUID, cleanup_subprocesses
from mirakuru.base_env import processes_with_env_ps, processes_with_env_psutil
from tests import SLEEP_300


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


@pytest.mark.parametrize("find_processes", (processes_with_env_psutil, processes_with_env_ps))
def test_cleanup_subprocesses_kills_only_own_processes(
    find_processes: Callable[[str, str], set[int]],
) -> None:
    """A process started by another process is left alone, whatever its UUID contains."""
    pid = os.getpid()
    tags = {
        "own": f"{pid}:7d9f1c1e-0000-4000-8000-000000000000",
        "pid in the UUID": f"1:{pid:0>8}-0000-4000-8000-000000000000",
        "longer pid, same start": f"{pid}1:7d9f1c1e-0000-4000-8000-000000000000",
        "longer pid, same end": f"1{pid}:7d9f1c1e-0000-4000-8000-000000000000",
    }
    processes: dict[str, subprocess.Popen[bytes]] = {}
    try:
        for name, tag in tags.items():
            processes[name] = subprocess.Popen(SLEEP_300, env={**os.environ, ENV_UUID: tag})
        ps_output = "\n".join(
            f"{process.pid} python {ENV_UUID}={tags[name]}" for name, process in processes.items()
        )
        with (
            patch("mirakuru.base_env.processes_with_env", new=find_processes),
            patch("mirakuru.base_env.subprocess.check_output", return_value=ps_output.encode()),
            patch("os.kill") as kill,
        ):
            cleanup_subprocesses()
    finally:
        for process in processes.values():
            process.kill()
            process.wait()

    assert [call.args[0] for call in kill.call_args_list] == [processes["own"].pid]
