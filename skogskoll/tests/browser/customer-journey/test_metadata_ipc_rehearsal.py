"""Real local fixture children, zero provider/network/browser requests."""
import json
import sys
import unittest
from unittest.mock import patch

from metadata_ipc_rehearsal import rehearse_session, decode_frame, request_binding
from metadata_supervisor_rehearsal import rehearse_ipc, IPC_MAX_OUTPUT
from metadata_transport_candidate import Request, NS
from review_runtime_metadata import TAG, INDEX_TYPES, MAX_BYTES, Hold

@unittest.skipUnless(sys.platform == "linux", "Linux-only candidate")
class IPCTests(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result["status"], "hold")
        for key in ("hard_deadline_verified", "network_bytes_verified",
                    "transport_verified", "provenance_verified", "acquisition_authorized",
                    "execution_authorized"):
            self.assertIs(result[key], False)

    def test_complete_real_fixture_chain(self):
        with patch("socket.socket", side_effect=AssertionError), patch("socket.getaddrinfo", side_effect=AssertionError):
            result = rehearse_session()
        self.assert_hold(result)
        self.assertEqual(result["fixture_status"], "passed")
        self.assertEqual(result["reviewed_responses"], 3)
        self.assertEqual(result["exchanges"], 3)
        self.assertEqual([x["stage"] for x in result["children"]], [0,1,2])
        self.assertTrue(all(x["frame_verified"] and x["child_reaped"] for x in result["children"]))
        self.assertNotIn("body_b64", json.dumps(result))

    def test_bad_binding_at_each_stage(self):
        for stage in range(3):
            result = rehearse_session(stage, "wrong_binding")
            self.assert_hold(result)
            self.assertEqual(result["exchanges"], stage+1)
            self.assertEqual(result["reviewed_responses"], stage)
            self.assertEqual(result["children"][-1]["reason"], "ipc_binding")
            self.assertFalse(result["children"][-1]["frame_verified"])

    def test_framing_and_body_digest(self):
        for mode, reason in (("truncated", "ipc_frame_length"), ("trailing", "ipc_frame_length"),
                             ("wrong_body", "ipc_body_digest")):
            result = rehearse_session(1, mode)
            self.assert_hold(result)
            self.assertEqual(result["exchanges"], 2)
            self.assertEqual(result["children"][-1]["reason"], reason)
            self.assertEqual(result["reviewed_responses"], 1)

    def test_transport_status_rejected_after_frame(self):
        result = rehearse_session(1, "bad_status")
        self.assert_hold(result)
        self.assertEqual(result["exchanges"], 2)
        self.assertEqual(result["reviewed_responses"], 1)
        self.assertTrue(result["children"][-1]["frame_verified"])
        self.assertEqual(result["reason"], "http_status")

    def test_hang_stops_before_next_stage(self):
        result = rehearse_session(1, "hang")
        self.assert_hold(result)
        self.assertEqual(result["exchanges"], 2)
        child = result["children"][-1]
        self.assertEqual(child["reason"], "fixture_deadline")
        self.assertTrue(child["kill_requested"])
        self.assertTrue(child["child_reaped"])
        self.assertFalse(child["frame_verified"])

    def test_flood_and_nonzero(self):
        for mode, reason in (("flood", "stdout_overflow"), ("nonzero", "child_nonzero")):
            result = rehearse_session(0, mode)
            self.assert_hold(result)
            self.assertEqual(result["exchanges"], 1)
            child = result["children"][-1]
            self.assertEqual(child["reason"], reason)
            self.assertTrue(child["child_reaped"])
            self.assertFalse(child["frame_verified"])
            self.assertLessEqual(child["stdout_bytes_read"], IPC_MAX_OUTPUT+1)

    def test_session_binding_and_request_mutation(self):
        req = Request(TAG, INDEX_TYPES, None, MAX_BYTES, 30*NS)
        binding = request_binding(req, 0, "fixture-session")
        report, frame = rehearse_ipc(0, binding)
        self.assertEqual(report["fixture_status"], "passed")
        self.assertEqual(decode_frame(frame, req, 0, binding)["status"], 200)
        for stage, nonce in ((0, "other-session"), (1, "fixture-session")):
            with self.assertRaisesRegex(Hold, "ipc_binding"):
                decode_frame(frame, req, stage, request_binding(req, stage, nonce))
        changed = Request(TAG, INDEX_TYPES, None, MAX_BYTES-1, 30*NS)
        with self.assertRaisesRegex(Hold, "ipc_binding"):
            decode_frame(frame, changed, 0, request_binding(changed, 0, "fixture-session"))

    def test_invalid_scope_no_spawn(self):
        with patch("subprocess.Popen", side_effect=AssertionError):
            for args in ((True, "hang"), (None, "hang"), (0, "ok"), (0, "unknown")):
                self.assertEqual(rehearse_session(*args)["reason"], "invalid_scope")
            for stage in (True, -1, 3):
                report, payload = rehearse_ipc(stage, "a"*64)
                self.assertIsNone(payload)
                self.assertFalse(report["child_started"])

if __name__ == "__main__":
    unittest.main()
