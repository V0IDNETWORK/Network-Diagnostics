import socket
import ssl
import unittest
from unittest.mock import patch
from src.tls_checker import check_tls

class FakeRawSocket:

    def settimeout(self, value):
        pass

    def connect(self, address):
        pass

    def close(self):
        pass

class FakeWrappedSocket:

    def getpeercert(self):
        return {'notBefore': 'Jan  1 00:00:00 2026 GMT', 'notAfter': 'Jan  1 00:00:00 2027 GMT'}

    def close(self):
        pass

class TLSCheckerTests(unittest.TestCase):

    @patch('src.tls_checker.ssl.create_default_context')
    @patch('src.tls_checker.socket.socket', return_value=FakeRawSocket())
    def test_tls_handshake_and_certificate_dates(self, _socket, context_factory):
        context = context_factory.return_value
        context.wrap_socket.return_value = FakeWrappedSocket()
        status, before, after, elapsed, error = check_tls('example.com', [(socket.AF_INET, '8.8.8.8')], 443, 1)
        self.assertEqual(status, 'OK')
        self.assertIn('2026', before)
        self.assertIn('2027', after)
        self.assertIsNotNone(elapsed)
        self.assertEqual(error, '')

    @patch('src.tls_checker.ssl.create_default_context')
    @patch('src.tls_checker.socket.socket', return_value=FakeRawSocket())
    def test_certificate_error_reported_separately(self, _socket, context_factory):
        context = context_factory.return_value
        context.wrap_socket.side_effect = ssl.SSLCertVerificationError('expired')
        status, _, _, elapsed, error = check_tls('example.com', [(socket.AF_INET, '8.8.8.8')], 443, 1)
        self.assertEqual(status, 'CERT_ERROR')
        self.assertIsNotNone(elapsed)
        self.assertIn('expired', error)

    @patch('src.tls_checker.ssl.create_default_context')
    @patch('src.tls_checker.socket.socket', return_value=FakeRawSocket())
    def test_tls_timeout_is_distinguished(self, _socket, context_factory):
        raw_socket = _socket.return_value
        raw_socket.connect = lambda address: (_ for _ in ()).throw(socket.timeout('late'))
        status, _, _, elapsed, error = check_tls('example.com', [(socket.AF_INET, '8.8.8.8')], 443, 0.1)
        self.assertEqual(status, 'TIMEOUT')
        self.assertIsNotNone(elapsed)
        self.assertIn('timed out', error)
if __name__ == '__main__':
    unittest.main()
