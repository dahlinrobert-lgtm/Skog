import contextlib
import io
import json
import subprocess
import sys
from pathlib import Path
import unittest
from unittest.mock import patch, Mock

from scripts import orthophoto_stac_capability_probe as p

SECRET = "never-output-secret"
ROOT = {"type": "Catalog", "id": "lantmateriet-stac-bild", "stac_version": "1.0.0",
        "links": [{"rel": "conformance", "href": "https://" + p.HOST + p.PATHS["conformance"]},
                  {"rel": "data", "href": p.PATHS["collections"]},
                  {"rel": "search", "href": "https://untrusted.invalid/" + SECRET}]}
CONFORMANCE = {"conformsTo": list(p.KNOWN_CONFORMANCE.values()) + ["https://untrusted.invalid/"+SECRET]}
COLLECTIONS = {"links": [], "collections": [{"type": "Collection", "id": SECRET,
                "description": SECRET, "extent": {"spatial": {"bbox": [[1,2,3,4]]}},
                "links": [{"rel": "items", "href": "https://untrusted.invalid/" + SECRET}]}]}
SAMPLE = dict(zip(p.STAGES, (ROOT, CONFORMANCE, COLLECTIONS)))


def raw(obj):
    return json.dumps(obj).encode()


class CapabilityProbe(unittest.TestCase):
    def assert_error(self, reason, call, *args):
        with self.assertRaises(p.ProbeError) as e:
            call(*args)
        self.assertEqual(str(e.exception), reason)

    def test_complete_ordered_sanitized_fixture(self):
        calls = []
        def fixture(stage, timeout):
            calls.append((stage,timeout))
            return p.inspect(stage,raw(SAMPLE[stage]))
        result = p.run_probe(fixture)
        self.assertEqual([x[0] for x in calls], list(p.STAGES))
        self.assertEqual(result["attempted_requests"],3)
        self.assertEqual(result["stages"]["collections"]["collection_count"],1)
        self.assertTrue(result["stages"]["conformance"]["item_search_declared"])
        self.assertFalse(result["product_entitlement_verified"])
        self.assertNotIn(SECRET,str(result))
        self.assertNotIn("bbox",str(result))
        self.assertFalse(result["assets_requested"])

    def test_link_allowlist_denies_ambiguity_and_bad_spelling(self):
        for href in ("http://"+p.HOST+p.PATHS["collections"],
                     "https://"+p.HOST+".evil.invalid"+p.PATHS["collections"],
                     "https://"+p.HOST+"@evil.invalid"+p.PATHS["collections"],
                     p.PATHS["collections"]+"?page=2", p.PATHS["collections"]+"#x",
                     p.BASE+"../collections", p.BASE+"%63ollections", p.BASE+"search",
                     p.BASE+"collections/items", p.BASE+"collections/"):
            with self.subTest(href=href):
                self.assert_error("link_denied",p.inspect,"root",raw(ROOT | {"links":[ROOT["links"][0],
                                  {"rel":"data","href":href}]}))
        for links in (ROOT["links"][:1], ROOT["links"]+[ROOT["links"][0]]):
            self.assert_error("missing_or_ambiguous_link",p.inspect,"root",raw(ROOT | {"links":links}))
        self.assert_error("link_denied",p.inspect,"root",raw(ROOT | {"links":[ROOT["links"][0],
                              ROOT["links"][1] | {"method":"POST"}]}))

    def test_unknown_root_and_version_rejected(self):
        self.assert_error("invalid_schema",p.inspect,"root",raw(ROOT | {"id":"other"}))
        self.assert_error("unsupported_version",p.inspect,"root",raw(ROOT | {"stac_version":"9.9.9"}))

    def test_duplicate_json_and_nonfinite_rejected(self):
        for body in (b'{"links":[],"links":[]}', b'{"value":NaN}', b'\xff', b"{"):
            self.assert_error("invalid_json",p.inspect,"root",body)
        self.assert_error("response_size_denied",p.inspect,"root",b"x"*(p.MAX_BODY+1))

    def test_pagination_fail_closed(self):
        for stage in p.STAGES:
            self.assert_error("pagination_unsupported",p.inspect,stage,raw(SAMPLE[stage] |
                              {"links":[{"rel":"next","href":"https://evil.invalid"}]}))

    def test_collections_duplicate_and_invalid_ids(self):
        for ids in (["same","same"],["bad id"],["/path"],["x"*129]):
            self.assert_error("invalid_schema",p.inspect,"collections",
                              raw({"links":[],"collections":[{"type":"Collection","id":x} for x in ids]}))
        self.assert_error("invalid_schema",p.inspect,"collections",
                          raw({"links":[],"collections":[{"id":"a","type":"Feature"}]}))
        self.assertEqual(p.inspect("collections",raw({"links":[],"collections":[]}))["collection_count"],0)

    def test_conformance_no_untrusted_strings(self):
        result=p.inspect("conformance",raw(CONFORMANCE))
        self.assertNotIn(SECRET,str(result))
        for values in ([],["x","x"],[1],["x"*513],["x"]*(p.MAX_LIST+1)):
            self.assert_error("invalid_schema",p.inspect,"conformance",raw({"conformsTo":values}))

    def test_stop_after_first_failure_no_retry(self):
        calls=[]
        def fixture(stage,timeout):
            calls.append(stage)
            if stage=="conformance":
                raise p.ProbeError("http_forbidden")
            return p.inspect(stage,raw(ROOT))
        result=p.run_probe(fixture)
        self.assertEqual(calls,["root","conformance"])
        self.assertEqual(result["reason"],"http_forbidden")
        self.assertEqual(result["attempted_requests"],2)

    def test_total_deadline_stops_further_calls(self):
        moments=iter([0,0,61])
        calls=[]
        def fixture(stage,timeout):
            calls.append((stage,timeout))
            return p.inspect(stage,raw(ROOT))
        result=p.run_probe(fixture,clock=lambda:next(moments))
        self.assertEqual(result["reason"],"deadline_exceeded")
        self.assertEqual(calls,[("root",15)])

    def test_worker_returns_unapproved_fields_fails(self):
        result=p.run_probe(lambda s,t: {"summary":SECRET})
        self.assertEqual(result["status"],"blocked")
        self.assertNotIn(SECRET,str(result))

    def response(self, status=200, headers=None, body=None):
        response=Mock()
        response.status=status
        response.getheaders.return_value=headers if headers is not None else [("Content-Type","application/json")]
        response.read.return_value=raw(ROOT) if body is None else body
        return response

    def test_https_fixed_request_tls_and_bounded_body(self):
        response=self.response()
        with patch.object(p.http.client,"HTTPSConnection") as ctor:
            conn=ctor.return_value
            conn.getresponse.return_value=response
            self.assertTrue(p._https("root","u","p")["fixed_links_verified"])
            self.assertEqual(ctor.call_args.args,(p.HOST,443))
            self.assertTrue(ctor.call_args.kwargs["context"].check_hostname)
            self.assertEqual(conn.request.call_args.args,("GET",p.PATHS["root"]))
            self.assertEqual(conn.request.call_args.kwargs["headers"]["Authorization"],"Basic dTpw")
            response.read.assert_called_once_with(p.MAX_BODY+1)
            conn.close.assert_called_once()

    def test_https_denies_non_200_without_read(self):
        for status,reason in ((301,"http_redirect_denied"),(401,"http_unauthorized"),
                              (403,"http_forbidden"),(429,"http_status_denied"),(500,"http_status_denied")):
            response=self.response(status)
            with patch.object(p.http.client,"HTTPSConnection") as ctor:
                ctor.return_value.getresponse.return_value=response
                self.assert_error(reason,p._https,"root","u","p")
                response.read.assert_not_called()
                ctor.return_value.request.assert_called_once()

    def test_https_headers_and_truncation(self):
        base=[("Content-Type","application/json")]
        cases=[(base+[("Content-Encoding","gzip")],None,"response_encoding_denied"),
               ([("Content-Type","image/tiff")],None,"response_type_denied"),
               (base+[("Content-Type","application/json")],None,"response_type_denied"),
               (base+[("Content-Length",str(p.MAX_BODY+1))],None,"response_size_denied"),
               (base+[("Content-Length","99")],b"{}", "response_size_denied"),
               (base+[("Content-Length","2"),("Transfer-Encoding","chunked")],None,"response_type_denied"),
               (base,b"x"*(p.MAX_BODY+1),"response_size_denied")]
        for headers,body,reason in cases:
            with patch.object(p.http.client,"HTTPSConnection") as ctor:
                ctor.return_value.getresponse.return_value=self.response(headers=headers,body=body)
                self.assert_error(reason,p._https,"root","u","p")

    def test_transport_exception_is_sanitized(self):
        with patch.object(p.http.client,"HTTPSConnection",side_effect=OSError(SECRET)):
            self.assert_error("transport_failed",p._https,"root","u","p")

    def test_worker_credentials_only_on_stdin_and_timeout(self):
        with patch.object(p.subprocess,"run") as child:
            child.return_value=subprocess.CompletedProcess([],0,raw({"summary":p.inspect("root",raw(ROOT))}),b"")
            self.assertTrue(p._worker_fetch("root","u",SECRET,12)["fixed_links_verified"])
            self.assertNotIn(SECRET,str(child.call_args.args))
            self.assertIn(SECRET,child.call_args.kwargs["input"].decode())
            self.assertEqual(child.call_args.kwargs["timeout"],12)
            child.side_effect=subprocess.TimeoutExpired("private",12)
            self.assert_error("deadline_exceeded",p._worker_fetch,"root","u",SECRET,12)

    def test_cli_no_confirmation_no_network(self):
        for args in ([],["--confirm-live-local-metadata-only"],
                     ["--private-worker","root"],["--unknown",SECRET]):
            output=io.StringIO()
            with patch.object(p,"_https") as net, patch.object(p,"_worker_fetch") as worker:
                with contextlib.redirect_stdout(output):
                    try:
                        rc=p.main(args)
                    except SystemExit as exc:
                        rc=exc.code
                self.assertEqual(rc,2)
                self.assertNotIn(SECRET,output.getvalue())
                net.assert_not_called()
                worker.assert_not_called()

    def test_actual_child_cli_inert_and_malformed_worker_stops(self):
        script = str(Path(p.__file__).resolve())
        base = [sys.executable, "-I", "-S", "-B", script]
        inert = subprocess.run(base, capture_output=True, timeout=5)
        self.assertEqual(inert.returncode, 2)
        self.assertEqual(json.loads(inert.stdout)["attempted_requests"], 0)
        malformed = subprocess.run(base + ["--private-worker", "root",
                                    "--confirm-live-local-metadata-only",
                                    "--confirm-local-environment-terms"],
                                   input=raw({"unexpected": SECRET}), capture_output=True, timeout=5)
        self.assertEqual(malformed.returncode, 0)
        self.assertEqual(json.loads(malformed.stdout), {"error": "invalid_credentials"})
        self.assertNotIn(SECRET, malformed.stdout.decode())
        self.assertEqual(malformed.stderr, b"")

    def test_collection_diagnostic_fixed_reasons_without_values(self):
        cases = [
            ([], "top_level_not_object"),
            ({}, "links_missing"),
            ({"links": SECRET}, "links_not_list"),
            ({"links": [{}]*(p.MAX_LIST+1)}, "links_limit"),
            ({"links": [SECRET]}, "link_not_object"),
            ({"links": [{}]}, "link_rel_missing"),
            ({"links": [{"rel": 1}]}, "link_rel_not_string"),
            ({"links": [{"rel": "self"}]}, "link_href_missing"),
            ({"links": [{"rel": "self", "href": 1}]}, "link_href_not_string"),
            ({"links": [{"rel": "next", "href": SECRET}]}, "pagination_unsupported"),
            ({"links": []}, "collections_missing"),
            ({"links": [], "collections": SECRET}, "collections_not_list"),
            ({"links": [], "collections": [{}]*(p.MAX_LIST+1)}, "collections_limit"),
            ({"links": [], "collections": [SECRET]}, "collection_not_object"),
            ({"links": [], "collections": [{"id": SECRET}]}, "collection_type_missing"),
            ({"links": [], "collections": [{"type": SECRET}]}, "collection_type_unexpected"),
            ({"links": [], "collections": [{"type": "Collection"}]}, "collection_id_missing"),
            ({"links": [], "collections": [{"type": "Collection", "id": 1}]}, "collection_id_not_string"),
            ({"links": [], "collections": [{"type": "Collection", "id": SECRET+"/x"}]}, "collection_id_policy"),
            ({"links": [], "collections": COLLECTIONS["collections"]*2}, "collection_id_duplicate"),
            (COLLECTIONS, "schema_accepted"),
        ]
        for body,reason in cases:
            with self.subTest(reason=reason):
                result=p._diagnose_collections(raw(body))
                self.assertEqual(result, {"schema_reason":reason,"schema_accepted":reason=="schema_accepted"})
                self.assertNotIn(SECRET,str(result))
                if reason=="schema_accepted":
                    self.assertEqual(p.inspect("collections",raw(body))["collection_count"],1)
                else:
                    with self.assertRaises(p.ProbeError):
                        p.inspect("collections",raw(body))

    def test_diagnostic_one_call_and_no_promotion(self):
        calls=[]
        def fixture(stage,timeout):
            calls.append((stage,timeout))
            return p._diagnose_collections(raw({"links":[],"collections":[{"id":SECRET}]}))
        result=p.run_collections_diagnostic(fixture)
        self.assertEqual(calls,[(p.DIAGNOSTIC_STAGE,15)])
        self.assertEqual(result["schema_reason"],"collection_type_missing")
        self.assertFalse(result["schema_accepted"])
        self.assertFalse(result["product_entitlement_verified"])
        self.assertFalse(result["assets_requested"])
        self.assertNotIn(SECRET,str(result))

    def test_diagnostic_http_exact_collections_path(self):
        response=self.response(body=raw({"links":[],"collections":[{"id":SECRET}]}))
        with patch.object(p.http.client,"HTTPSConnection") as ctor:
            conn=ctor.return_value
            conn.getresponse.return_value=response
            self.assertEqual(p._https(p.DIAGNOSTIC_STAGE,"u","p")["schema_reason"],"collection_type_missing")
            conn.request.assert_called_once()
            self.assertEqual(conn.request.call_args.args,("GET",p.PATHS["collections"]))

    def test_diagnostic_no_retry_transport_or_pagination(self):
        calls=[]
        def fixture(stage,timeout):
            calls.append(stage)
            raise p.ProbeError("http_forbidden")
        result=p.run_collections_diagnostic(fixture)
        self.assertEqual(calls,[p.DIAGNOSTIC_STAGE])
        self.assertEqual(result["reason"],"http_forbidden")
        self.assertEqual(result["attempted_requests"],1)

    def test_diagnostic_rejects_unsanitized_worker_output(self):
        for value in ({"schema_reason":SECRET,"schema_accepted":False},
                      {"schema_reason":"schema_accepted","schema_accepted":False},
                      {"schema_reason":"collection_type_missing","schema_accepted":False,"raw":SECRET}):
            result=p.run_collections_diagnostic(lambda s,t:value)
            self.assertEqual(result["reason"],"worker_failed")
            self.assertNotIn(SECRET,str(result))

    def test_diagnostic_cli_without_confirmations_inert(self):
        output=io.StringIO()
        with patch.object(p,"_worker_fetch") as worker, contextlib.redirect_stdout(output):
            self.assertEqual(p.main(["--collections-schema-diagnostic"]),2)
            worker.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())["attempted_requests"],0)

    def test_census_boundaries_preserve_strict_gate(self):
        for count in (0, 256, 257, 4096, 4097):
            with self.subTest(count=count):
                body = raw({"links": [], "collections": [
                    {"type": "Collection", "id": "test-%s" % n} for n in range(count)]})
                result = p._diagnose_collections(body, census=True)
                accepted = count <= p.MAX_CENSUS_COLLECTIONS
                self.assertEqual(result, {"schema_reason": "schema_accepted" if accepted else "collections_limit",
                                          "schema_accepted": accepted,
                                          "collection_count": count if accepted else None})
                if count > 256:
                    self.assertEqual(p._diagnose_collections(body)["schema_reason"], "collections_limit")
                    self.assert_error("invalid_schema", p.inspect, "collections", body)
                else:
                    self.assertEqual(p.inspect("collections", body)["collection_count"], count)

    def test_census_rejects_late_bad_record_and_duplicate(self):
        rows = [{"type": "Collection", "id": "test-%s" % n} for n in range(300)]
        for bad, reason in (({"type": "Collection", "id": SECRET + "/x"}, "collection_id_policy"),
                            (rows[0], "collection_id_duplicate"), ({"id": SECRET}, "collection_type_missing")):
            result = p._diagnose_collections(raw({"links": [], "collections": rows + [bad]}), census=True)
            self.assertEqual(result, {"schema_reason": reason, "schema_accepted": False, "collection_count": 301})
            self.assertNotIn(SECRET, str(result))

    def test_census_preserves_link_and_body_limits(self):
        for body, reason in (({"links": [{}] * 257, "collections": []}, "links_limit"),
                             ({"links": [{"rel": "next", "href": SECRET}], "collections": []}, "pagination_unsupported"),
                             ([], "top_level_not_object")):
            result = p._diagnose_collections(raw(body), census=True)
            self.assertEqual(result, {"schema_reason": reason, "schema_accepted": False, "collection_count": None})
        self.assert_error("response_size_denied", lambda: p._diagnose_collections(b"x" * (p.MAX_BODY + 1), census=True))

    def test_census_one_call_and_no_promotion(self):
        calls = []
        def fixture(stage, timeout):
            calls.append((stage, timeout))
            return {"schema_reason": "schema_accepted", "schema_accepted": True, "collection_count": 300}
        result = p.run_collections_census(fixture)
        self.assertEqual(calls, [(p.CENSUS_STAGE, 15)])
        self.assertEqual(result["collection_count"], 300)
        self.assertEqual(result["status"], "collections_bounded_census_complete")
        for key in ("strict_capability_verified", "product_entitlement_verified", "assets_requested",
                    "actual_reference_verified", "model_evaluation_authorized"):
            self.assertIs(result[key], False)

    def test_census_exact_endpoint_and_inert_cli(self):
        response = self.response(body=raw(COLLECTIONS))
        with patch.object(p.http.client, "HTTPSConnection") as ctor:
            conn = ctor.return_value
            conn.getresponse.return_value = response
            self.assertEqual(p._https(p.CENSUS_STAGE, "u", "p")["collection_count"], 1)
            conn.request.assert_called_once()
            self.assertEqual(conn.request.call_args.args, ("GET", p.PATHS["collections"]))
        output = io.StringIO()
        with patch.object(p, "_worker_fetch") as worker, contextlib.redirect_stdout(output):
            self.assertEqual(p.main(["--collections-bounded-census"]), 2)
            worker.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())["attempted_requests"], 0)

    def test_census_rejects_untrusted_worker_counts(self):
        for reason, accepted, count in (("schema_accepted", True, True), ("schema_accepted", True, 4097),
                                        ("schema_accepted", True, None), ("collections_limit", False, 4097),
                                        ("collection_id_duplicate", False, 0), ("links_limit", False, 1),
                                        (SECRET, False, None)):
            result = p.run_collections_census(lambda s,t: {"schema_reason": reason, "schema_accepted": accepted,
                                                            "collection_count": count})
            self.assertEqual(result["reason"], "worker_failed")
            self.assertNotIn(SECRET, str(result))

    def test_bad_credentials_or_endpoint_never_connect(self):
        with patch.object(p.http.client,"HTTPSConnection") as ctor:
            self.assert_error("endpoint_denied",p._https,"search","u","p")
            self.assert_error("invalid_credentials",p._https,"root","u:bad","p")
            self.assert_error("invalid_credentials",p._https,"root","u","p\n")
            ctor.assert_not_called()


if __name__ == "__main__":
    unittest.main()
