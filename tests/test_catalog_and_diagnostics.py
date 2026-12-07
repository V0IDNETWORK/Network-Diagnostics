import socket
import unittest
from unittest.mock import patch
from src.catalog import available_categories, load_catalog
from src.diagnostics import diagnose_endpoint
from src.dns_checker import DNSCheck
from src.models import Endpoint

class CatalogAndDiagnosticsTests(unittest.TestCase):

    def test_catalog_is_curated_and_has_expected_shape(self):
        entries = load_catalog()
        self.assertGreater(len(entries), 100)
        self.assertGreaterEqual(len(available_categories(entries)), 17)
        categories = set(available_categories(entries))
        self.assertIn("Flutter, Dart & cross-platform", categories)
        self.assertIn("Android Studio & Android SDK", categories)
        self.assertIn("Gradle, JVM & build infrastructure", categories)
        self.assertIn("IDE platforms & extension marketplaces", categories)
        self.assertTrue(all((entry.url.startswith('https://') for entry in entries)))
        self.assertTrue(all((entry.source == 'catalog' for entry in entries)))

    @patch('src.diagnostics.check_dns', return_value=DNSCheck('BLOCKED', [], 0.1, 'private address'))
    def test_diagnostics_stops_after_private_address_block(self, _dns):
        endpoint = Endpoint('Custom URLs', 'localhost', 'local', 'https://localhost/', source='catalog')
        result = diagnose_endpoint(endpoint)
        self.assertEqual(result.dns_status, 'BLOCKED')
        self.assertEqual(result.final_status, 'BLOCKED')
        self.assertEqual(result.tcp_status, 'NOT_TESTED')
        self.assertEqual(result.https_status, 'NOT_TESTED')

    @patch('src.diagnostics.check_dns', return_value=DNSCheck('FAILED', [], 1.0, 'NXDOMAIN'))
    def test_dns_failure_prevents_tcp_https(self, _dns):
        endpoint = Endpoint('Test', 'Example', 'missing', 'https://missing.invalid/')
        result = diagnose_endpoint(endpoint)
        self.assertEqual(result.final_status, 'DNS_FAILED')
        self.assertEqual(result.tcp_status, 'NOT_TESTED')
        self.assertEqual(result.https_status, 'NOT_TESTED')
if __name__ == '__main__':
    unittest.main()

class LocalHTTPIntegrationTests(unittest.TestCase):

    def test_local_service_requires_explicit_private_target_flag(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import threading
        from src.diagnostics import diagnose_endpoint
        from src.models import Endpoint

        class Handler(BaseHTTPRequestHandler):

            def do_HEAD(self):
                self.send_response(200)
                self.end_headers()

            def log_message(self, format, *args):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            port = server.server_address[1]
            endpoint = Endpoint('Custom URLs', '127.0.0.1', 'Local test', f'http://127.0.0.1:{port}/health', source='custom')
            blocked = diagnose_endpoint(endpoint, timeout=1, allow_private=False)
            self.assertEqual(blocked.final_status, 'BLOCKED')
            self.assertEqual(blocked.tcp_status, 'NOT_TESTED')
            result = diagnose_endpoint(endpoint, timeout=1, allow_private=True)
            self.assertEqual(result.tcp_status, 'OK')
            self.assertEqual(result.https_status, 'REACHABLE')
            self.assertEqual(result.http_status_code, 200)
            self.assertEqual(result.final_status, 'REACHABLE')
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=1)
