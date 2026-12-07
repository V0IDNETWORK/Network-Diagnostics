import csv
import json
import tempfile
import unittest
from pathlib import Path
from src.models import DiagnosticResult
from src.reporter import build_report_from_rows, save_reports

class ReporterTests(unittest.TestCase):

    def make_result(self):
        return DiagnosticResult(timestamp_utc='2026-01-01T00:00:00+00:00', category='Test', provider='Example', name='Example endpoint', url='https://example.com/', hostname='example.com', dns_status='OK', dns_ips=['93.184.216.34'], https_status='REACHABLE', http_status_code=403, final_status='REACHABLE_RESTRICTED', interpretation='HTTP access restriction; host reachable.')

    def test_json_and_csv_exports(self):
        with tempfile.TemporaryDirectory() as directory:
            json_path, csv_path = save_reports([self.make_result()], Path(directory) / 'report')
            self.assertTrue(json_path.exists())
            self.assertTrue(csv_path.exists())
            data = json.loads(json_path.read_text(encoding='utf-8'))
            self.assertEqual(data['summary']['total'], 1)
            with csv_path.open(encoding='utf-8-sig', newline='') as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(rows[0]['http_status_code'], '403')

    def test_report_contains_no_public_ip_lookup_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            json_path, csv_path = save_reports([self.make_result()], Path(directory) / 'private-check')
            combined = json_path.read_text(encoding='utf-8') + csv_path.read_text(encoding='utf-8-sig')
            for forbidden in ('public_ip_info', 'approximate_city', 'latitude', 'longitude', 'ipwho.is', 'postal_code'):
                self.assertNotIn(forbidden, combined)
            self.assertIn('diagnostic results only', combined)

    def test_report_builder_drops_unrecognized_geoip_metadata(self):
        report = build_report_from_rows([{'category': 'Test', 'name': 'Endpoint', 'final_status': 'REACHABLE', 'public_ip_info': {'ip': '203.0.113.20', 'city': 'Example'}, 'latitude': 10.0, 'longitude': 20.0}])
        self.assertNotIn('public_ip_info', report['results'][0])
        self.assertNotIn('latitude', report['results'][0])
        self.assertNotIn('longitude', report['results'][0])


    def test_environment_report_is_allowlisted_and_excludes_ip_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = {
                "generated_platform": "test-platform",
                "tools": {"Flutter SDK": {"detected": True, "status": "AVAILABLE", "path": "/opt/flutter"}},
                "public_ip_info": {"Public IP": "203.0.113.50", "Approximate city": "Example"},
                "latitude": 10.0,
                "unapproved_metadata": "must-not-export",
            }
            json_path, _ = save_reports([self.make_result()], Path(directory) / "environment", environment)
            report = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertIn("environment", report)
            self.assertIn("tools", report["environment"])
            serialized = json_path.read_text(encoding="utf-8")
            self.assertNotIn("203.0.113.50", serialized)
            self.assertNotIn("Approximate city", serialized)
            self.assertNotIn("unapproved_metadata", serialized)

    def test_empty_results_are_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            json_path, csv_path = save_reports([], Path(directory) / 'empty')
            self.assertEqual(json.loads(json_path.read_text())['summary']['total'], 0)
            self.assertTrue(csv_path.exists())
if __name__ == '__main__':
    unittest.main()
