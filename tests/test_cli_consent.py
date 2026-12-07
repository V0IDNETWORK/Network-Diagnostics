import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.cli import main
from src.models import Endpoint

class CLIConsentTests(unittest.TestCase):

    def setUp(self):
        self.endpoint = Endpoint('Test', 'Example', 'Example', 'https://example.com/')

    @patch('src.cli.run_diagnostics')
    @patch('src.cli.request_diagnostics_consent', return_value=False)
    @patch('src.cli.load_catalog', return_value=[Endpoint('Test', 'Example', 'Example', 'https://example.com/')])
    def test_skip_ip_info_does_not_skip_diagnostic_consent(self, _catalog, _consent, run_diagnostics):
        result = main(['--skip-ip-info', '--limit', '1'])
        self.assertEqual(result, 0)
        run_diagnostics.assert_not_called()

    @patch('src.cli.run_diagnostics')
    @patch('src.cli.lookup_public_ip')
    @patch('src.cli.request_ip_info_consent', return_value=False)
    @patch('src.cli.load_catalog', return_value=[Endpoint('Test', 'Example', 'Example', 'https://example.com/')])
    def test_declined_ip_info_means_no_lookup_or_diagnostics(self, _catalog, _ip_consent, lookup, run_diagnostics):
        result = main(['--limit', '1'])
        self.assertEqual(result, 0)
        lookup.assert_not_called()
        run_diagnostics.assert_not_called()

    @patch('src.cli.run_diagnostics')
    @patch('src.cli.lookup_public_ip', return_value=({'Public IP': '203.0.113.20'}, None))
    @patch('src.cli.ask_yes_no', return_value=False)
    @patch('src.cli.request_ip_info_consent', return_value=True)
    @patch('src.cli.load_catalog', return_value=[Endpoint('Test', 'Example', 'Example', 'https://example.com/')])
    def test_declined_continuation_after_ip_display_means_no_diagnostics(self, _catalog, _stage_a, _continue, lookup, run_diagnostics):
        result = main(['--limit', '1'])
        self.assertEqual(result, 0)
        lookup.assert_called_once()
        run_diagnostics.assert_not_called()
if __name__ == '__main__':
    unittest.main()
