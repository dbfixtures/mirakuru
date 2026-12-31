.. image:: https://raw.githubusercontent.com/dbfixtures/mirakuru/master/logo.png
    :height: 100px

mirakuru
========

Mirakuru is a process orchestration tool designed for functional and integration tests.

When your application or tests rely on external processes (like databases, APIs, or other services),
ensuring these processes are started and ready *before* your main code executes can be challenging.
**Mirakuru** solves this by orchestrating the startup of these processes and waiting until they
are fully operational (e.g., accepting connections, producing specific output) before allowing
your program or tests to continue.


.. image:: https://img.shields.io/pypi/v/mirakuru.svg
    :target: https://pypi.python.org/pypi/mirakuru/
    :alt: Latest PyPI version

.. image:: https://img.shields.io/pypi/wheel/mirakuru.svg
    :target: https://pypi.python.org/pypi/mirakuru/
    :alt: Wheel Status

.. image:: https://img.shields.io/pypi/pyversions/mirakuru.svg
    :target: https://pypi.python.org/pypi/mirakuru/
    :alt: Supported Python Versions

.. image:: https://img.shields.io/pypi/l/mirakuru.svg
    :target: https://pypi.python.org/pypi/mirakuru/
    :alt: License

Installation
------------

Install mirakuru using pip:

.. code-block:: bash

    pip install mirakuru

Quick Start
-----------

Here's a simple example showing how mirakuru ensures a Redis server is ready before your code runs:

.. code-block:: python

    from mirakuru import TCPExecutor

    # Start Redis server and wait until it accepts connections on port 6379
    redis_executor = TCPExecutor('redis-server', host='localhost', port=6379)
    redis_executor.start()

    # Redis is now running and ready to accept connections
    # ... your code that uses Redis here ...

    # Clean up - stop the Redis server
    redis_executor.stop()

The key benefit: ``start()`` blocks until Redis is actually ready, so you never try to connect too early.



Usage
-----

In projects that rely on multiple processes, there might be a need to guard code
with tests that verify interprocess communication. You need to set up all the
required databases, auxiliary and application services to verify their cooperation.
Synchronizing (or orchestrating) test procedures with tested processes can be challenging.

If so, then **mirakuru** is what you need.

``Mirakuru`` starts your process and waits for a clear indication that it's running.
The library provides seven executors to fit different cases:

.. list-table::
   :header-rows: 1
   :widths: 25 60 15

   * - Executor
     - Use When
     - Windows
   * - **SimpleExecutor**
     - You just need to start/stop a process without waiting for readiness. Base class for all other executors.
     - Yes
   * - **Executor**
     - Base class for executors that verify process startup.
     - Yes
   * - **OutputExecutor**
     - Your process prints a specific message when ready (e.g., "Server started on port 8080")
     - Planned
   * - **TCPExecutor**
     - Your process opens a TCP port when ready (e.g., Redis, PostgreSQL, Memcached)
     - Planned
   * - **UnixSocketExecutor**
     - Your process opens a Unix socket when ready (e.g., Docker daemon, some databases)
     - No
   * - **HTTPExecutor**
     - Your process serves HTTP requests when ready (e.g., web servers, REST APIs)
     - Planned
   * - **PidExecutor**
     - Your process creates a .pid file when ready (e.g., traditional Unix daemons)
     - Planned

SimpleExecutor
++++++++++++++

The simplest executor implementation.
It simply starts the process passed to constructor, and reports it as running.

.. code-block:: python

    from mirakuru import SimpleExecutor

    process = SimpleExecutor('my_special_process')
    process.start()

    # Here you can do your stuff, e.g. communicate with the started process

    process.stop()

OutputExecutor
++++++++++++++

OutputExecutor starts a process and monitors its output for a specific text marker
(banner). The process is not reported as started until this marker appears in the output.

.. code-block:: python

    from mirakuru import OutputExecutor

    process = OutputExecutor('my_special_process', banner='processed!')
    process.start()

    # Here you can do your stuff, e.g. communicate with the started process

    process.stop()

What happens during start here, is that the executor constantly checks output
produced by started process, and looks for the banner part occurring within the
output.
Once the output is identified, as in example `processed!` is found in output.
It is considered as started, and executor releases your script from wait to work.


TCPExecutor
+++++++++++

TCPExecutor should be used to start processes that communicate over TCP connections.
This executor tries to connect to the process on the specified host and port to check
if it started accepting connections. Once it successfully connects, the process is
reported as started and control returns to your code.

.. code-block:: python

    from mirakuru import TCPExecutor

    process = TCPExecutor('my_special_process', host='localhost', port=1234)
    process.start()

    # Here you can do your stuff, e.g. communicate with the started process

    process.stop()

UnixSocketExecutor
++++++++++++++++++

UnixSocketExecutor should be used to start processes that communicate over Unix sockets.
This executor tries to connect to the socket at the path given in ``socket_name`` to check
if the process started accepting stream connections. Once it successfully connects, the
process is reported as started and control returns to your code.

.. code-block:: python

    from mirakuru import UnixSocketExecutor

    process = UnixSocketExecutor('my_special_process', socket_name='/tmp/process.sock')
    process.start()

    # Here you can do your stuff, e.g. communicate with the started process

    process.stop()

HTTPExecutor
++++++++++++

HTTPExecutor is designed for starting web applications and HTTP services.
In addition to the command, you need to pass a URL that will be used to check
if the service is ready. By default, it makes a HEAD request to this URL.
Once the request succeeds, the executor reports the process as started and
control returns to your code.

.. code-block:: python

    from mirakuru import HTTPExecutor

    process = HTTPExecutor('my_special_process', url='http://localhost:6543/status')
    process.start()

    # Here you can do your stuff, e.g. communicate with the started process

    process.stop()

This executor, however, apart from HEAD request, also inherits TCPExecutor,
so it'll try to connect to process over TCP first, to determine,
if it can try to make a HEAD request already.

By default HTTPExecutor waits until its subprocess responds with 2XX HTTP status code.
If you consider other codes as valid you need to specify them in 'status' argument.

.. code-block:: python

    from mirakuru import HTTPExecutor

    process = HTTPExecutor('my_special_process', url='http://localhost:6543/status', status='(200|404)')
    process.start()

The "status" argument can be a single code integer like 200, 404, 500 or a regular expression string -
'^(2|4)00$', '2\d\d', '\d{3}', etc.

There's also a possibility to change the request method used to perform request to the server.
By default it's HEAD, but GET, POST or other are also possible.

.. code-block:: python

    from mirakuru import HTTPExecutor

    process = HTTPExecutor('my_special_process', url='http://localhost:6543/status', status='(200|404)', method='GET')
    process.start()


PidExecutor
+++++++++++

Is an executor that starts the given
process, and then waits for a given file to be found before it gives back control.
An example use for this class is writing integration tests for processes that
notify their running by creating a .pid file.

.. code-block:: python

    from mirakuru import PidExecutor

    process = PidExecutor('my_special_process', filename='/var/msp/my_special_process.pid')
    process.start()

    # Here you can do your stuff, e.g. communicate with the started process

    process.stop()


.. code-block:: python

    from mirakuru import HTTPExecutor
    from http.client import HTTPConnection, OK


    def test_it_works():
        # The ``./http_server`` here launches some HTTP server on the 6543 port,
        # but naturally it is not immediate and takes a non-deterministic time:
        executor = HTTPExecutor("./http_server", url="http://127.0.0.1:6543/")

        # Start the server and wait for it to run (blocking):
        executor.start()
        # Here the server should be running!
        conn = HTTPConnection("127.0.0.1", 6543)
        conn.request("GET", "/")
        assert conn.getresponse().status is OK
        executor.stop()


A command by which executor spawns a process can be defined by either string or list.

.. code-block:: python

    # command as string
    TCPExecutor('python -m smtpd -n -c DebuggingServer localhost:1025', host='localhost', port=1025)
    # command as list
    TCPExecutor(
        ['python', '-m', 'smtpd', '-n', '-c', 'DebuggingServer', 'localhost:1025'],
        host='localhost', port=1025
    )

Use as a Context manager
------------------------

Starting
++++++++

Mirakuru executors can also work as a context managers.

.. code-block:: python

    from mirakuru import HTTPExecutor

    with HTTPExecutor('my_special_process', url='http://localhost:6543/status') as process:

        # Here you can do your stuff, e.g. communicate with the started process
        assert process.running() is True

    assert process.running() is False

Defined process starts upon entering context, and exit upon exiting it.

Stopping
++++++++

Mirakuru also allows to stop process for given context.
To do this, simply use built-in stopped context manager.

.. code-block:: python

    from mirakuru import HTTPExecutor

    process = HTTPExecutor('my_special_process', url='http://localhost:6543/status').start()

    # Here you can do your stuff, e.g. communicate with the started process

    with process.stopped():

        # Here you will not be able to communicate with the process as it is killed here
        assert process.running() is False

    assert process.running() is True

Defined process stops upon entering context, and starts upon exiting it.


Methods chaining
++++++++++++++++

Mirakuru encourages methods chaining so you can inline some operations, e.g.:

.. code-block:: python

    from mirakuru import SimpleExecutor

    command_stdout = SimpleExecutor('my_special_process').start().stop().output

Waiting for both TCP and a Unix socket
++++++++++++++++++++++++++++++++++++++

A service such as MySQL can expose both a TCP port and a Unix socket. If tests
use both, combine the two executors so startup waits for both endpoints:

.. code-block:: python

    from mirakuru import TCPExecutor, UnixSocketExecutor

    class MySQLExecutor(TCPExecutor, UnixSocketExecutor):
        def pre_start_check(self) -> bool:
            return TCPExecutor.pre_start_check(self) or UnixSocketExecutor.pre_start_check(self)

        def after_start_check(self) -> bool:
            return TCPExecutor.pre_start_check(self) and UnixSocketExecutor.pre_start_check(self)

    executor = MySQLExecutor(
        command, host="127.0.0.1", port=3306, socket_name="/tmp/mysql.sock"
    )

Pass the command that starts your service and the endpoints it is configured to
listen on. With the bases in this order, ``TCPExecutor.__init__`` takes
``host`` and ``port`` and forwards ``socket_name`` to
``UnixSocketExecutor.__init__`` through ``super()``.

Before starting, either endpoint accepting connections is enough for
``start()`` to raise ``AlreadyRunning``. Once the process starts, both endpoints
must accept connections before the executor reports it ready. Call each
parent's ``pre_start_check()`` directly in both methods. The parents'
``after_start_check()`` methods call ``self.pre_start_check()``, which would run
the combined ``or`` check during startup.

Contributing and reporting bugs
-------------------------------

Source code is available at: `dbfixtures/mirakuru <https://github.com/dbfixtures/mirakuru>`_.
Issue tracker is located at `GitHub Issues <https://github.com/dbfixtures/mirakuru/issues>`_.
Projects `PyPI page <https://pypi.python.org/pypi/mirakuru>`_.

Windows support
---------------

The Windows column in the executors table under `Usage`_ shows which executors run on Windows.

``UnixSocketExecutor`` requires Unix domain sockets. On Windows builds of Python without
``socket.AF_UNIX``, constructing it raises ``RuntimeError``. If the service also listens on
a TCP port, consider ``TCPExecutor``. Its Windows support is tracked in
`#1215 <https://github.com/dbfixtures/mirakuru/issues/1215>`_.

On Windows, stopping or killing a process with a signal such as the default ``SIGTERM`` ends
it at once with ``TerminateProcess``, so it can't shut down gracefully. Its exit code is then
the signal's number, not the negative number POSIX gives, and ``stop()`` expects that.

To let the process shut down gracefully, stop it with ``signal.CTRL_BREAK_EVENT``:

.. code-block:: python

    import signal

    from mirakuru import SimpleExecutor

    executor = SimpleExecutor(["python", "server.py"], stop_signal=signal.CTRL_BREAK_EVENT)

The event goes to the process's group, which holds its descendants unless they started a group
of their own, and a Python process handles it as ``signal.SIGBREAK``. A process that doesn't
handle it exits with ``STATUS_CONTROL_C_EXIT`` (``0xC000013A``), which ``stop()`` expects, and
a process that does may exit with ``0`` as well. A PyPy process exits on the event only through
a ``signal.SIGBREAK`` handler. A Python handler runs only once the main thread is not blocked,
for example in ``time.sleep()``. Leftover processes found after the stop are
ended with ``TerminateProcess``. The executor's process must share the console of the Python
process running mirakuru, as it does by default.
