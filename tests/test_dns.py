import socket
import unittest
from unittest.mock import patch
from src.dns_checker import check_dns
from src.safety import UnsafeTargetError, parse_target_url, resolve_target

class DNSTests(unittest.TestCase):

    @patch('src.dns_checker.resolve_target', return_value=[(socket.AF_INET, '8.8.8.8')])
    def test_dns_success(self, _resolve):
        result = check_dns('example.com', 443)
        self.assertEqual(result.status, 'OK')
        self.assertEqual(result.addresses[0][1], '8.8.8.8')
        self.assertIsNotNone(result.elapsed_ms)

    @patch('src.dns_checker.resolve_target', side_effect=socket.gaierror('not found'))
    def test_dns_failure(self, _resolve):
        result = check_dns('does-not-exist.invalid', 443)
        self.assertEqual(result.status, 'FAILED')
        self.assertIn('DNS resolution failed', result.error)

    @patch('src.dns_checker.resolve_target', side_effect=socket.gaierror(socket.EAI_AGAIN, 'temporary failure'))
    def test_temporary_dns_failure_is_reported_as_timeout(self, _resolve):
        result = check_dns('temporary.invalid', 443)
        self.assertEqual(result.status, 'TIMEOUT')
        self.assertIn('temporarily failed', result.error)

    @patch('src.dns_checker.resolve_target', side_effect=UnsafeTargetError('private address'))
    def test_private_target_is_blocked(self, _resolve):
        result = check_dns('localhost', 443)
        self.assertEqual(result.status, 'BLOCKED')

    def test_rejects_non_http_schemes_userinfo_and_auth_query_params(self):
        with self.assertRaises(UnsafeTargetError):
            parse_target_url('ftp://example.com/file')
        with self.assertRaises(UnsafeTargetError):
            parse_target_url('https://user:pass@example.com/')
        with self.assertRaises(UnsafeTargetError):
            parse_target_url('https://example.com/check?access_token=secret')
        with self.assertRaises(UnsafeTargetError):
            parse_target_url('https://example.com/check?key=secret')
        for query in ('X-Amz-Credential=abc', 'X-Amz-Security-Token=abc', 'X-Goog-Credential=abc', 'X-Goog-Signature=abc'):
            with self.subTest(query=query):
                with self.assertRaises(UnsafeTargetError):
                    parse_target_url(f'https://example.com/check?{query}')
        self.assertEqual(parse_target_url('https://dns.google/resolve?name=example.com')[0], 'dns.google')

    @patch('src.safety.socket.getaddrinfo', return_value=[(socket.AF_INET, 1, 6, '', ('127.0.0.1', 443))])
    def test_loopback_resolution_blocked_by_default(self, _getaddrinfo):
        with self.assertRaises(UnsafeTargetError):
            resolve_target('localhost', 443)
        self.assertEqual(resolve_target('localhost', 443, allow_private=True)[0][1], '127.0.0.1')

    def test_private_override_does_not_allow_reserved_or_multicast_addresses(self):
        for address in ('203.0.113.20', '224.0.0.1', '0.0.0.0', '240.0.0.1'):
            with self.subTest(address=address):
                from src.safety import _address_is_allowed
                self.assertFalse(_address_is_allowed(address, allow_private=True))

    def test_port_zero_is_rejected(self):
        with self.assertRaises(UnsafeTargetError):
            parse_target_url('https://example.com:0/')
if __name__ == '__main__':
    unittest.main()
