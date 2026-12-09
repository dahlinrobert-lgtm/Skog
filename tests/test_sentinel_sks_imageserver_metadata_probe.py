import unittest
from unittest.mock import Mock

import requests

from scripts.probe_sentinel_sks_imageserver_metadata import (
    SERVICE,
    _request_json,
    collect_report,
    extract_source_information,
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


    def test_source_information_extraction_keeps_allowlisted_fields_only(self):
        xml = (
            b'<metadata><Dataset_Sources>'
            b'<Source_Information mosaic_index="17" Mission="SENTINEL-2A" '
            b'Source_Path="/private/server/path/scene.tif" Scene_ID="S2A_TEST">'
            b'<AcquisitionDate>2018-06-24</AcquisitionDate>'
            b'<FileName>private.tif</FileName>'
            b'</Source_Information></Dataset_Sources></metadata>'
        )
        result = extract_source_information(xml)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["source_information_count"], 1)
        record = result["source_information"][0]
        self.assertEqual(record["safe_attributes"]["mosaic_index"], "17")
        self.assertEqual(record["safe_attributes"]["Mission"], "SENTINEL-2A")
        self.assertEqual(record["safe_attributes"]["Scene_ID"], "S2A_TEST")
        self.assertEqual(record["safe_child_values"]["AcquisitionDate"], "2018-06-24")
        self.assertNotIn("Source_Path", record["safe_attributes"])
        self.assertNotIn("FileName", record["safe_child_values"])

    def test_source_information_rejects_doctype(self):
        xml = b'<!DOCTYPE metadata [<!ENTITY x "boom">]><metadata>&x;</metadata>'
        result = extract_source_information(xml)
        self.assertEqual(result["status"], "unsafe_xml_declaration")

    def test_probe_never_requests_export_image(self):
        session = Mock()
        response = Mock()
        response.status_code = 200
        response.headers = {"content-type": "application/json"}
        response.ok = True
        response.content = b'<metadata />'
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
        self.assertEqual(len(requested_urls), 5)
        self.assertEqual(requested_urls[0], SERVICE)
        self.assertTrue(requested_urls[1].endswith("/rasterFunctionInfos"))
        self.assertTrue(all("/exportImage" not in url for url in requested_urls))
        self.assertTrue(all("/query" in url or url == SERVICE or url.endswith("/rasterFunctionInfos") or url.endswith("/1/info/metadata") for url in requested_urls))
        self.assertTrue(requested_urls[4].endswith("/1/info/metadata"))
        self.assertEqual(report["checks"]["raster_catalog_item_metadata"]["requested_count"], 1)
        self.assertTrue(report["checks"]["raster_catalog_item_metadata"]["metadata_only"])
        self.assertEqual(session.get.call_args_list[2].kwargs["params"]["returnCountOnly"], "true")
        catalog_request = session.get.call_args_list[3]
        self.assertEqual(catalog_request.kwargs["params"]["resultRecordCount"], 50)
        self.assertEqual(report["checks"]["catalog_count"]["count"], 1)
        self.assertEqual(report["checks"]["catalog_inventory"]["feature_count"], 1)
        self.assertTrue(report["checks"]["catalog_inventory"]["matches_catalog_count"])
        self.assertFalse(report["checks"]["catalog_inventory"]["exceeded_transfer_limit"])


if __name__ == "__main__":
    unittest.main()
