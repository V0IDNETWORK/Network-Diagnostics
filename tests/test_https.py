import socket
import unittest
from unittest.mock import patch
from src.https_checker import check_http

class FakeResponse:

    def __init__(self, status):
        self.status = status

    def read(self, amount=-1):
        return b'x' * min(max(amount, 0), 1024)

class FakeConnection:
    statuses = []
    methods = []

    def __init__(self, host, port, address, family, timeout):
        self.host = host

    def request(self, method, path, headers=None):
        self.methods.append(method)

    def getresponse(self):
        return FakeResponse(self.statuses.pop(0))

    def close(self):
        pass

class HTTPTests(unittest.TestCase):

    def setUp(self):
        FakeConnection.statuses = []
        FakeConnection.methods = []

    @patch('src.https_checker._connection', side_effect=lambda *args: FakeConnection(*args))
    def test_http_403_is_still_reachable(self, _connection):
        FakeConnection.statuses = [403]
        status, code, method, _, elapsed, error = check_http('https://example.com/', [(socket.AF_INET, '8.8.8.8')], 2)
        self.assertEqual(status, 'REACHABLE')
        self.assertEqual(code, 403)
        self.assertEqual(method, 'HEAD')
        self.assertIsNotNone(elapsed)
        self.assertEqual(error, '')

    @patch('src.https_checker._connection', side_effect=lambda *args: FakeConnection(*args))
    def test_head_unsupported_falls_back_to_small_get(self, _connection):
        FakeConnection.statuses = [405, 206]
        status, code, method, _, _, _ = check_http('https://example.com/', [(socket.AF_INET, '8.8.8.8')], 2)
        self.assertEqual(status, 'REACHABLE')
        self.assertEqual(code, 206)
        self.assertEqual(method, 'GET')
        self.assertEqual(FakeConnection.methods, ['HEAD', 'GET'])

    @patch('src.https_checker._connection', side_effect=TimeoutError('late'))
    def test_timeout_is_not_http_reachability(self, _connection):
        status, code, method, _, elapsed, error = check_http('https://example.com/', [(socket.AF_INET, '8.8.8.8')], 0.1)
        self.assertEqual(status, 'TIMEOUT')
        self.assertIsNone(code)
        self.assertIsNotNone(elapsed)
        self.assertIn('timed out', error.lower())

    @patch('src.https_checker._connection')
    def test_head_405_remains_reachable_if_get_fallback_fails(self, connection_factory):
        head_connection = FakeConnection('example.com', 443, '8.8.8.8', socket.AF_INET, 1)
        connection_factory.side_effect = [head_connection, TimeoutError('GET timeout')]
        FakeConnection.statuses = [405]
        status, code, method, _, elapsed, warning = check_http('https://example.com/', [(socket.AF_INET, '8.8.8.8')], 1)
        self.assertEqual(status, 'REACHABLE')
        self.assertEqual(code, 405)
        self.assertEqual(method, 'HEAD')
        self.assertIsNotNone(elapsed)
        self.assertIn('fallback timed out', warning)
if __name__ == '__main__':
    unittest.main()
