"""Post-course protocol smoke tests; no GUI, external service, or credentials."""

import importlib.util
import socket
import sys
import threading
import types
import unittest
from pathlib import Path
from unittest.mock import patch

import server


class Peer:
    def __init__(self, sock):
        self.sock = sock
        self.sock.settimeout(3)
        self.stream = sock.makefile("rb")

    def send(self, data):
        self.sock.sendall(data)

    def expect(self, expected):
        """Consume lines until the expected line is found."""
        seen = []
        for _ in range(30):
            line = self.stream.readline()
            if not line:
                break
            text = line.decode("utf-8").rstrip("\r\n")
            seen.append(text)
            if text == expected:
                return
        raise AssertionError(f"Expected {expected!r}; received {seen!r}")

    def shutdown_send(self):
        self.sock.shutdown(socket.SHUT_WR)

    def close(self):
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.stream.close()
        self.sock.close()


class ServerProtocolTests(unittest.TestCase):
    def setUp(self):
        self.listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.addCleanup(self.listener.close)
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen()
        self.listener.settimeout(3)
        self.peers = []
        self.threads = []
        self.addCleanup(self.clean_connections)

    def clean_connections(self):
        for peer in self.peers:
            peer.close()
        for thread in self.threads:
            thread.join(timeout=3)
            self.assertFalse(thread.is_alive(), "Server connection thread did not stop")
        with server.lock:
            self.assertFalse(server.clients)
            self.assertFalse(server.client_names)

    def connect(self):
        sock = socket.create_connection(self.listener.getsockname(), timeout=3)
        peer = Peer(sock)
        self.peers.append(peer)
        conn, addr = self.listener.accept()
        thread = threading.Thread(target=server.handle_client, args=(conn, addr), daemon=True)
        self.threads.append(thread)
        thread.start()
        return peer

    def test_two_clients_broadcast_join_and_leave(self):
        alice = self.connect()
        alice.send(b"Alice\n")
        alice.expect("[JOIN] Alice")
        alice.expect("[USERS] Alice")

        bob = self.connect()
        bob.send(b"Bob\n")
        alice.expect("[JOIN] Bob")
        alice.expect("[USERS] Alice,Bob")
        bob.expect("[JOIN] Bob")
        bob.expect("[USERS] Alice,Bob")

        alice.send(b"hello everyone\n")
        alice.expect("Alice: hello everyone")
        bob.expect("Alice: hello everyone")
        bob.send(b"hello Alice\n")
        alice.expect("Bob: hello Alice")
        bob.expect("Bob: hello Alice")

        bob.shutdown_send()
        alice.expect("[LEAVE] Bob")
        alice.expect("[USERS] Alice")

    def test_buffered_username_and_multiple_messages(self):
        peer = self.connect()
        peer.send(b"Al")
        peer.send(b"ice\nfirst\nsec")
        peer.send(b"ond\n")
        peer.expect("[JOIN] Alice")
        peer.expect("[USERS] Alice")
        peer.expect("Alice: first")
        peer.expect("Alice: second")


class ScriptedSocket:
    def __init__(self, incoming=()):
        self.incoming = iter(incoming)
        self.sent = []

    def recv(self, _size):
        return next(self.incoming, b"")

    def sendall(self, data):
        self.sent.append(data)


class ClientProtocolTests(unittest.TestCase):
    def setUp(self):
        # The protocol functions do not need Pygame. Import the original client
        # with a stub rather than claiming to have tested the graphical window.
        spec = importlib.util.spec_from_file_location(
            "client_under_test", Path(__file__).resolve().parents[1] / "client.py"
        )
        self.client = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"pygame": types.ModuleType("pygame")}):
            spec.loader.exec_module(self.client)

    def test_receive_control_lines_and_fragmented_chat(self):
        sock = ScriptedSocket([
            b"[USERS] Alice,B",
            b"ob\n[JOIN] Carol\nAlice: hel",
            b"lo\n[LEAVE] Bob\n",
        ])
        self.client.receive_messages(sock)
        self.assertEqual(self.client.users, ["Alice", "Carol"])
        self.assertEqual(self.client.messages, [
            "---Carol has joined the chat---",
            "Alice: hello",
            "---Bob has left the chat---",
            "Connection closed",
        ])

    def test_send_ignores_blank_and_adds_newline(self):
        sock = ScriptedSocket()
        self.client.send_message(sock, "   ")
        self.client.send_message(sock, "hello  ")
        self.client.send_message(sock, "world")
        self.assertEqual(sock.sent, [b"hello\n", b"world\n"])


if __name__ == "__main__":
    unittest.main()
