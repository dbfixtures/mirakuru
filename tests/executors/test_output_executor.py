# mypy: no-strict-optional
"""Output executor test."""

import subprocess
import time

import pytest

from mirakuru import OutputExecutor
from mirakuru.exceptions import TimeoutExpired
from tests import skip_on_windows

pytestmark = skip_on_windows(issue=1218)


def test_executor_falls_back_when_banner_encode_raises_type_error() -> None:
    """Keep accepting string banners with an incompatible encode method."""

    class Banner(str):
        def encode(self, encoding: str = "utf-8", errors: str = "strict") -> bytes:
            raise TypeError(f"Unsupported encoding options: {encoding=}, {errors=}")

    executor = OutputExecutor("unused", Banner("ready"))

    assert executor._banner_bytes.fullmatch(b"ready") is not None


def test_executor_waits_for_process_output() -> None:
    """Check if executor waits for specified output."""
    command = 'bash -c "sleep 2 && echo foo && echo bar && sleep 100"'
    executor = OutputExecutor(command, "foo", timeout=10).start()

    assert executor.running() is True
    # foo has been used for start as a banner.
    assert executor.output().readline() == "bar\n"
    executor.stop()

    # check proper __str__ and __repr__ rendering:
    assert "OutputExecutor" in repr(executor)
    assert "foo" in str(executor)


def test_executor_waits_for_process_err_output() -> None:
    """Check if executor waits for specified error output."""
    command = 'bash -c "sleep 2 && >&2 echo foo && >&2 echo bar && sleep 100"'
    executor = OutputExecutor(
        command, "foo", timeout=10, stdin=None, stderr=subprocess.PIPE
    ).start()

    assert executor.running() is True
    # foo has been used for start as a banner.
    assert executor.err_output().readline() == "bar\n"
    executor.stop()

    # check proper __str__ and __repr__ rendering:
    assert "OutputExecutor" in repr(executor)
    assert "foo" in str(executor)


def test_executor_waits_for_banner_split_between_reads() -> None:
    """Check if a banner arriving in separate chunks is still detected.

    The banner is printed in two chunks, so it lands in two separate reads.
    Unless the tail of the incomplete line is carried over, the first half gets
    consumed unmatched and the banner is never seen again.
    """
    command = 'bash -c "printf foo; sleep 1; printf bar; echo; sleep 100"'
    executor = OutputExecutor(command, "foobar", timeout=10).start()

    assert executor.running() is True
    executor.stop()


def test_executor_dont_start_when_process_exits() -> None:
    """Executor should time out when the process ends without the banner.

    Once the process is gone its output is at end of file, which descriptors
    keep reporting as readable - that must not keep the executor spinning
    instead of honouring its timeout.
    """
    command = 'bash -c "echo foo"'
    timeout = 2
    executor = OutputExecutor(command, "foobar", timeout=timeout)
    start = time.time()
    with pytest.raises(TimeoutExpired):
        executor.start()

    # Spinning never returned at all, so the configured timeout plus room for
    # scheduling noise is enough of a bound.
    assert time.time() - start < timeout + 3
    assert executor.running() is False


def test_executor_dont_start_when_output_never_stops() -> None:
    """Executor should time out when output never stops without the banner.

    A stream that keeps producing is progress on every read, so draining cannot
    rely on running out of data to hand back control - it has to watch the
    timeout itself.
    """
    command = 'bash -c "while true; do echo foo; done"'
    timeout = 2
    executor = OutputExecutor(command, "foobar", timeout=timeout)
    start = time.time()
    with pytest.raises(TimeoutExpired):
        executor.start()

    # Draining lingers for more data, so without that watch it would never
    # return at all.
    assert time.time() - start < timeout + 3
    assert executor.running() is False


def test_executor_dont_start() -> None:
    """Executor should not start."""
    command = 'bash -c "sleep 2 && echo foo && echo bar && sleep 100"'
    executor = OutputExecutor(command, "foobar", timeout=3)
    with pytest.raises(TimeoutExpired):
        executor.start()

    assert executor.running() is False


def test_executor_waits_for_banner_without_newline() -> None:
    """A banner that is never followed by a newline still starts the executor.

    The banner is the last thing the process writes. Waiting for the end of its
    line would keep the executor going until the timeout kills a process that
    was up.
    """
    command = 'bash -c "printf ready; sleep 100"'
    executor = OutputExecutor(command, "ready", timeout=5).start()

    assert executor.running() is True
    executor.stop()


def test_executor_keeps_output_written_after_a_banner_without_a_newline() -> None:
    """Text after the banner stays readable when its line is never terminated.

    The banner is reported as soon as it matches, so the rest of that line must
    be left in the pipe rather than consumed along with it.
    """
    command = 'bash -c "printf readySUFFIX; sleep 1"'
    executor = OutputExecutor(command, "ready", timeout=5).start()

    assert executor.running() is True
    assert executor.output().read(6) == "SUFFIX"
    executor.stop()
