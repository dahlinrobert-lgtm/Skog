import unittest
from unittest.mock import Mock

import requests

from scripts.probe_sentinel_sks_imageserver_metadata import (
    SERVICE,
    _request_json,
    collect_report,
)


class SentinelImageServerMetadataProbeTests(unittest.TestCase):
    def test_service_url_is_the_documented_image_server(self):
        self.assertTrue(SERVICE.endswith("/Publikt/Satellitdata_2_0/ImageServer"))

    def test_arcgis_error_is_reported_without_payload_dump(self):
        session = Mock()
        response = Mock()
        response.status_code = 403
        response.headers = {"content-type": "application/json"}
        response.json.return_value = {
            "error": {"code": 403, "message": "Forbidden", "details": ["No access"]}
        }
        session.get.return_value = response

        result = _request_json(session, SERVICE, {"f": "json"})

        self.assertEqual(result["status"], "service_error")
        self.assertEqual(result["error"]["code"], 403)
        self.assertNotIn("payload", result)

    def test_transport_error_is_sanitized(self):
        session = Mock()
        session.get.side_effect = requests.Timeout("sensitive URL and query")
        result = _request_json(session, SERVICE, {"f": "json"})
        self.assertEqual(result["status"], "request_error")
        self.assertEqual(result["error_type"], "Timeout")
        self.assertNotIn("sensitive", str(result))

    def test_probe_never_requests_export_image(self):
        session = Mock()
        response = Mock()
        response.status_code = 200
        response.headers = {"content-type": "application/json"}
        response.ok = True
        response.json.side_effect = [
            {"name": "ImageServer", "capabilities": "Catalog"},
            {"rasterFunctionInfos": []},
            {"count": 1, "fields": []},
            {
                "fields": [{"name": "OBJECTID", "type": "esriFieldTypeOID"}],
                "features": [{"attributes": {"OBJECTID": 1}}],
                "exceededTransferLimit": False,
            },
        ]
        session.get.return_value = response

        report = collect_report(session)
        requested_urls = [call.args[0] for call in session.get.call_args_list]

        self.assertFalse(report["raster_export_performed"])
        self.assertEqual(len(requested_urls), 4)
        self.assertEqual(requested_urls[0], SERVICE)
        self.assertTrue(requested_urls[1].endswith("/rasterFunctionInfos"))
        self.assertTrue(all("/exportImage" not in url for url in requested_urls))
        self.assertTrue(all("/query" in url or url == SERVICE or url.endswith("/rasterFunctionInfos") for url in requested_urls))
        self.assertEqual(session.get.call_args_list[2].kwargs["params"]["returnCountOnly"], "true")
        catalog_request = session.get.call_args_list[3]
        self.assertEqual(catalog_request.kwargs["params"]["resultRecordCount"], 10)
        self.assertEqual(report["checks"]["catalog_count"]["count"], 1)
        self.assertEqual(len(report["checks"]["catalog_sample"]["sample_features"]), 1)
        self.assertFalse(report["checks"]["catalog_sample"]["exceeded_transfer_limit"])
        self.assertTrue(all("/exportImage" not in url for url in requested_urls))
        self.assertTrue(all("/query" in url or url == SERVICE or url.endswith("/rasterFunctionInfos") for url in requested_urls))
        catalog_request = session.get.call_args_list[-1]
        self.assertEqual(catalog_request.kwargs["params"]["resultRecordCount"], 50)
        self.assertIn("catalog_inventory", report["checks"])
        self.assertEqual(report["checks"]["catalog_inventory"]["feature_count"], 0)
        self.assertFalse(report["checks"]["catalog_inventory"]["matches_catalog_count"])


if __name__ == "__main__":
    unittest.main()
