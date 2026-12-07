import unittest
from unittest.mock import patch
from src.consent import ask_yes_no, request_diagnostics_consent, request_ip_info_consent

class ConsentTests(unittest.TestCase):

    def test_only_yes_is_affirmative(self):
        self.assertTrue(ask_yes_no('?', lambda _: 'YES'))
        self.assertFalse(ask_yes_no('?', lambda _: 'yep'))
        self.assertFalse(ask_yes_no('?', lambda _: 'no'))

    def test_eof_declines(self):

        def fail(_):
            raise EOFError
        self.assertFalse(ask_yes_no('?', fail))

    def test_two_stages_are_separate(self):
        self.assertTrue(request_ip_info_consent(lambda _: 'y'))
        self.assertFalse(request_diagnostics_consent(lambda _: 'n'))

    @patch('src.ip_info.urllib.request.urlopen')
    def test_ip_lookup_is_not_implicit_in_consent_module(self, urlopen):
        request_ip_info_consent(lambda _: 'n')
        urlopen.assert_not_called()
if __name__ == '__main__':
    unittest.main()
