"""Offline GD8b exact synthetic GML geometry fixture.

Only pinned bytes may be parsed. This is not a general XML/GML parser,
XSD validation, real CRS/topology verification or authority to access data.
"""
import hashlib
import xml.etree.ElementTree as ET

EXPECTED_SIZE = 627
EXPECTED_SHA256 = "b51c67e84dd9f11600588d2e63846eba319edcd260456833f4f839f297f70846"
GML = "{http://www.opengis.net/gml/3.2}"
FIXTURE = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<gml:MultiGeometry xmlns:gml=\"http://www.opengis.net/gml/3.2\" gml:id=\"gd8b-synthetic\">\n  <gml:name>Syntetiskt prov – lokala testkoordinater</gml:name>\n  <gml:geometryMember>\n    <gml:Point gml:id=\"point-1\" srsDimension=\"2\">\n      <gml:pos>2 3</gml:pos>\n    </gml:Point>\n  </gml:geometryMember>\n  <gml:geometryMember>\n    <gml:Polygon gml:id=\"polygon-1\" srsDimension=\"2\">\n      <gml:exterior>\n        <gml:LinearRing>\n          <gml:posList>0 0 4 0 4 4 0 4 0 0</gml:posList>\n        </gml:LinearRing>\n      </gml:exterior>\n    </gml:Polygon>\n  </gml:geometryMember>\n</gml:MultiGeometry>\n".encode("utf-8")


def build_fixture():
    if len(FIXTURE) != EXPECTED_SIZE or hashlib.sha256(FIXTURE).hexdigest() != EXPECTED_SHA256:
        raise ValueError("fixture_pin_mismatch")
    return FIXTURE


def _check(node, name, attrs=None, value="", children=()):
    return (node.tag == GML + name and node.attrib == (attrs or {})
            and (node.text or "").strip() == value
            and not (node.tail or "").strip()
            and len(node) == len(children)
            and all(_check(c, *spec) for c, spec in zip(node, children)))


def _geometry_matches(root):
    point = ("Point", {GML + "id": "point-1", "srsDimension": "2"}, "",
             (("pos", {}, "2 3"),))
    ring = ("LinearRing", {}, "", (("posList", {}, "0 0 4 0 4 4 0 4 0 0"),))
    polygon = ("Polygon", {GML + "id": "polygon-1", "srsDimension": "2"}, "",
               (("exterior", {}, "", (ring,)),))
    return _check(root, "MultiGeometry", {GML + "id": "gd8b-synthetic"}, "",
                  (("name", {}, "Syntetiskt prov – lokala testkoordinater"),
                   ("geometryMember", {}, "", (point,)),
                   ("geometryMember", {}, "", (polygon,))))


def assess_fixture(payload):
    result = {
        "decision": "HOLD", "reason": "invalid_payload",
        "byte_identity_verified": False, "xml_well_formed_verified": False,
        "synthetic_geometry_verified": False, "source_schema_verified": False,
        "real_geometry_verified": False, "transport_verified": False,
        "file_read_authorized": False, "upload_authorized": False,
        "pilot_authorized": False, "publication_authorized": False,
    }
    if type(payload) is not bytes or len(payload) != EXPECTED_SIZE:
        return result
    if hashlib.sha256(payload).hexdigest() != EXPECTED_SHA256:
        result["reason"] = "fixture_pin_mismatch"
        return result
    result.update(byte_identity_verified=True, reason="forbidden_xml_marker")
    # Only the single exact UTF-8 literal reaches this gate. No external
    # references, DTD, entities, XInclude or schema processing are invoked.
    if any(marker in payload.upper() for marker in (b"<!DOCTYPE", b"<!ENTITY", b"\x00",
                                                     b"XINCLUDE", b"SCHEMALOCATION", b"XLINK")):
        return result
    result["reason"] = "xml_invalid"
    try:
        root = ET.fromstring(payload)
        result.update(xml_well_formed_verified=True, reason="geometry_mismatch")
        if not _geometry_matches(root):
            return result
    except (ET.ParseError, ValueError, TypeError):
        return result
    result.update(synthetic_geometry_verified=True, reason="exact_synthetic_fixture")
    return result
