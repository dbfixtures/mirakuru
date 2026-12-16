"""TCPExecutor tests."""

import errno
import logging
import socket
import sys

import pytest
from _pytest.logging import LogCaptureFixture

from mirakuru import AlreadyRunning, TCPExecutor, TimeoutExpired
from tests import HTTP_SERVER_CMD, skip_on_windows

pytestmark = skip_on_windows(issue=1215)


# Allocate a random free port to avoid hardcoding and risking hitting an
# occupied one; then let its number be reused elsewhere (by the listener).
def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("localhost", 0))
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        return int(s.getsockname()[1])


def nc_command(port: int, sleep_seconds: int = 2) -> tuple[str, ...]:
    """Construct a command to start a TCP listener on the specified port."""
    # Use Python's socket module instead of nc to avoid depending on netcat.
    script = (
        f"import time,socket; time.sleep({sleep_seconds}); "
        f"s=socket.socket(); "
        f"s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); "
        f"s.bind(('',{port})); "
        f"s.listen(1); "
        f"time.sleep(300)"
    )
    return (sys.executable, "-c", script)


@pytest.mark.parametrize(
    ("family", "host"),
    [(socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")],
    ids=["ipv4", "ipv6"],
)
def test_tcp_readiness(family: socket.AddressFamily, host: str) -> None:
    """Recognize a listening socket in either address family."""
    try:
        listener = socket.socket(family, socket.SOCK_STREAM)
    except OSError as exc:
        if family == socket.AF_INET6 and exc.errno in {errno.EAFNOSUPPORT, errno.EPROTONOSUPPORT}:
            pytest.skip(f"IPv6 sockets are unavailable: {exc}")
        raise

    with listener:
        try:
            listener.bind((host, 0))
        except OSError as exc:
            if family == socket.AF_INET6 and exc.errno == errno.EADDRNOTAVAIL:
                pytest.skip(f"IPv6 loopback is unavailable: {exc}")
            raise

        executor = TCPExecutor((sys.executable, "-c", "pass"), host, port=listener.getsockname()[1])
        assert executor.pre_start_check() is False

        listener.listen()
        assert executor.pre_start_check() is True
        assert executor.after_start_check() is True


def test_start_and_wait(caplog: LogCaptureFixture) -> None:
    """Test if the executor awaits for a process to accept connections."""
    test_port = _find_free_port()
    caplog.set_level(logging.DEBUG, logger="mirakuru")
    executor = TCPExecutor(nc_command(test_port), "localhost", port=test_port, timeout=5)
    executor.start()
    assert executor.running() is True
    executor.stop()


def test_repr_and_str() -> None:
    """Check the proper str and repr conversion."""
    test_port = _find_free_port()
    nc = nc_command(test_port)
    executor = TCPExecutor(nc, "localhost", port=test_port, timeout=5)
    # check proper __str__ and __repr__ rendering:
    assert "TCPExecutor" in repr(executor)
    assert sys.executable in str(executor)


def test_it_raises_error_on_timeout() -> None:
    """Check if TimeoutExpired gets raised correctly."""
    test_port = _find_free_port()
    executor = TCPExecutor(nc_command(test_port, 10), host="localhost", port=test_port, timeout=2)

    with pytest.raises(TimeoutExpired):
        executor.start()

    assert executor.running() is False


def test_fail_if_other_executor_running() -> None:
    """Test raising AlreadyRunning exception."""
    test_port = _find_free_port()
    http_server = f"{HTTP_SERVER_CMD} {test_port}"
    executor = TCPExecutor(http_server, host="localhost", port=test_port)
    executor2 = TCPExecutor(http_server, host="localhost", port=test_port)

    with executor:
        assert executor.running() is True

        with pytest.raises(AlreadyRunning):
            executor2.start()

        with pytest.raises(AlreadyRunning):
            with executor2:
                pass
