"""Tests for the TCP server connection, using real loopback sockets."""

import socket
import threading
import unittest

import secsgem.common
import secsgem.hsms


class TestTcpServerConnection(unittest.TestCase):
    def testServerThreadEndsWithoutExceptionAfterAccept(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]

        settings = secsgem.hsms.HsmsSettings(
            connect_mode=secsgem.hsms.HsmsConnectMode.PASSIVE, address="127.0.0.1", port=port)
        connection = secsgem.common.TcpServerConnection(settings)
        connected = threading.Event()
        connection.on_connected.register(lambda _: connected.set())

        thread_exceptions = []
        original_excepthook = threading.excepthook
        threading.excepthook = thread_exceptions.append
        connection.enable()
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=5):
                self.assertTrue(connected.wait(5))
                server_thread = connection._server_thread
                server_thread.join(5)
                self.assertFalse(server_thread.is_alive())
                # disable while the client is still connected, so the disconnect does not restart the server thread
                connection.disable()
        finally:
            connection.disable()
            threading.excepthook = original_excepthook

        self.assertEqual([args.exc_value for args in thread_exceptions], [])
