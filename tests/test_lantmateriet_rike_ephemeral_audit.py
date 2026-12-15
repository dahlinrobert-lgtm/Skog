import unittest
from unittest.mock import Mock, patch
from scripts.lantmateriet_rike_ephemeral_audit import audit, NoRedirect, EXPECTED_BYTES

class AuditTests(unittest.TestCase):
    def test_denied_before_metadata(self):
        request = Mock()
        with self.assertRaises(ValueError):
            audit(request)
        request.assert_not_called()

    @patch("scripts.lantmateriet_rike_ephemeral_audit._build_plan")
    def test_changed_size_no_asset(self, plan):
        plan.return_value = ("https://dl1.lantmateriet.se/test.zip", {"declared_bytes": EXPECTED_BYTES+1})
        opener = Mock()
        with self.assertRaises(ValueError):
            audit(Mock(), authorized=True, opener=opener)
        opener.open.assert_not_called()

    def test_redirect_denied(self):
        with self.assertRaises(ValueError):
            NoRedirect().redirect_request(None,None,302,None,None,"https://dl1.lantmateriet.se/other")

    @patch("scripts.lantmateriet_rike_ephemeral_audit._build_plan")
    def test_short_response(self, plan):
        plan.return_value = ("https://dl1.lantmateriet.se/test.zip", {"declared_bytes": EXPECTED_BYTES})
        opener = Mock()
        response = Mock(status=200, headers={})
        response.geturl.return_value = plan.return_value[0]
        response.read.return_value = b""
        from contextlib import nullcontext
        opener.open.return_value = nullcontext(response)
        validator = Mock()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            audit(Mock(), authorized=True, opener=opener, validator=validator)
        validator.assert_not_called()
