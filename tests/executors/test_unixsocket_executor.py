"""UnixSocketExecutor tests."""

import socket
import sys

import pytest

from mirakuru import TimeoutExpired
from mirakuru.unixsocket import UnixSocketExecutor
from tests import TEST_SOCKET_SERVER_PATH

needs_unix_sockets = pytest.mark.skipif(
    not hasattr(socket, "AF_UNIX"), reason="Python does not support Unix domain sockets."
)


def test_requires_unix_sockets(monkeypatch: pytest.MonkeyPatch) -> None:
    """Reject construction when Python lacks Unix domain socket support."""
    monkeypatch.delattr(socket, "AF_UNIX", raising=False)
    with pytest.raises(RuntimeError, match=r"Unix domain sockets.*TCPExecutor"):
        UnixSocketExecutor("server", socket_name="server.sock")


@needs_unix_sockets
def test_start_and_wait(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """Test if executor await for process to accept connections."""
    socker_path = tmp_path_factory.getbasetemp() / "mirakuru.sock"
    socket_server_cmd = f"{sys.executable} {TEST_SOCKET_SERVER_PATH} {socker_path}"
    executor = UnixSocketExecutor(socket_server_cmd + " 2", socket_name=str(socker_path), timeout=5)
    with executor:
        assert executor.running() is True


@needs_unix_sockets
def test_start_and_timeout(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """Test if executor will properly time out."""
    socker_path = tmp_path_factory.getbasetemp() / "mirakuru.sock"
    socket_server_cmd = f"{sys.executable} {TEST_SOCKET_SERVER_PATH} {socker_path}"
    executor = UnixSocketExecutor(
        socket_server_cmd + " 10", socket_name=str(socker_path), timeout=5
    )

    with pytest.raises(TimeoutExpired):
        executor.start()

    assert executor.running() is False
