import socket
import unittest
from unittest.mock import patch
from src.tcp_checker import check_tcp

class FakeSocket:

    def __init__(self, family, sock_type):
        self.family = family
        self.closed = False

    def settimeout(self, timeout):
        self.timeout = timeout

    def connect(self, address):
        raise socket.timeout('timed out')

    def close(self):
        self.closed = True

class TCPTests(unittest.TestCase):

    @patch('src.tcp_checker.socket.socket', side_effect=FakeSocket)
    def test_timeout_is_distinguished(self, _socket):
        status, elapsed, error = check_tcp([(socket.AF_INET, '8.8.8.8')], 443, 1)
        self.assertEqual(status, 'TIMEOUT')
        self.assertIsNotNone(elapsed)
        self.assertIn('timed out', error)

    @patch('src.tcp_checker.socket.socket', side_effect=FakeSocket)
    def test_refused_is_distinguished(self, _socket):

        class Refused(FakeSocket):

            def connect(self, address):
                raise ConnectionRefusedError('refused')
        _socket.side_effect = Refused
        status, _, error = check_tcp([(socket.AF_INET, '8.8.8.8')], 443, 1)
        self.assertEqual(status, 'REFUSED')
        self.assertIn('connection refused', error)
if __name__ == '__main__':
    unittest.main()
