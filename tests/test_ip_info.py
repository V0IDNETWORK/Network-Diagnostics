import io
import json
import unittest
from unittest.mock import patch
from src.ip_info import lookup_public_ip

class FakeResponse:

    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return json.dumps(self.value).encode('utf-8')

class IPInfoTests(unittest.TestCase):

    @patch('src.ip_info.urllib.request.urlopen')
    def test_selected_fields_are_returned_for_display(self, urlopen):
        urlopen.return_value = FakeResponse({'success': True, 'ip': '203.0.113.20', 'type': 'IPv4', 'country': 'Example', 'region': 'Region', 'city': 'Town', 'latitude': 1.2, 'longitude': 3.4, 'connection': {'isp': 'Example ISP', 'org': 'Example Org', 'asn': 'AS64500'}, 'timezone': {'id': 'Etc/UTC'}, 'postal': '00000'})
        info, error = lookup_public_ip()
        self.assertIsNone(error)
        self.assertEqual(info['Public IP'], '203.0.113.20')
        self.assertEqual(info['ASN'], 'AS64500')
        self.assertEqual(info['Time zone'], 'Etc/UTC')

    @patch('src.ip_info.urllib.request.urlopen', side_effect=TimeoutError('late'))
    def test_lookup_failure_is_graceful(self, _urlopen):
        info, error = lookup_public_ip(timeout=0.1)
        self.assertIsNone(info)
        self.assertIn('IP lookup failed', error)

    @patch('src.ip_info.urllib.request.urlopen', return_value=FakeResponse({'success': False, 'message': 'invalid query'}))
    def test_provider_failure_payload_is_graceful(self, _urlopen):
        info, error = lookup_public_ip()
        self.assertIsNone(info)
        self.assertIn('invalid query', error)
if __name__ == '__main__':
    unittest.main()
