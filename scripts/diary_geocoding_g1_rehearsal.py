"""Offline synthetic reference-identity rehearsal; never a production geocoder."""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import re
import unicodedata


@dataclass(frozen=True)
class Reference:
    product: str
    version: str
    object_id: str
    kind: str
    name: str
    municipality: str
    crs: str
    x: float
    y: float
    semantics: str


@dataclass(frozen=True)
class Result:
    decision: str
    reason: str
    references: tuple = ()


TYPES = {
    "naturreservatet": "reserve", "naturreservat": "reserve",
    "nationalparken": "park", "nationalpark": "park",
    "natura 2000-området": "natura2000", "natura 2000-område": "natura2000",
}
SEMANTICS = {"reserve": "area_reference_point", "park": "area_reference_point",
             "natura2000": "area_reference_point", "place": "label_point"}
NAME = r"[A-ZÅÄÖ][a-zåäöéüA-ZÅÄÖÉÜ0-9-]*(?: [A-ZÅÄÖ][a-zåäöéüA-ZÅÄÖÉÜ0-9-]*){0,4}"
ACTION = re.compile(r"^(?i:(?:(?:föranmälan|anmälan|ansökan) om |planerad )?(?:naturvårdsbränning|återvätning|våtmarksrestaurering|restaurering av vattendrag)) (?:i|på|vid|inom) (.+)$")
SUBSITE = re.compile(r"^(?i:föranmälan om naturvårdsbränning), (" + NAME + r") i (.+)$")
BLOCK = re.compile(r"\b(?:inte|ej|avslag|inställd|uppföljning|samråd|jämförelse|avsändare|beslut|utanför|nära|eller)\b", re.I)


def norm(value):
    return unicodedata.normalize("NFC", value).casefold()


def digest(rows):
    ordered = sorted((asdict(r) for r in rows),
                     key=lambda r: (r["product"], r["version"], r["object_id"]))
    return hashlib.sha256(json.dumps(ordered, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def valid_inventory(rows, expected):
    try:
        ids = set()
        for r in rows:
            key = (r.product, r.version, r.object_id)
            if (not all(isinstance(s, str) and s and s == s.strip()
                        for s in (*key, r.name, r.municipality))
                    or key in ids or r.kind not in SEMANTICS
                    or r.semantics != SEMANTICS[r.kind] or r.crs != "EPSG:4326"
                    or any(type(v) not in (float, int) or not math.isfinite(v)
                           for v in (r.x, r.y))
                    or not (-180 <= r.x <= 180 and -90 <= r.y <= 90)):
                return False
            ids.add(key)
        return bool(rows) and digest(rows) == expected
    except (TypeError, ValueError, AttributeError, OverflowError):
        return False


def parse_name(value):
    for marker, kind in TYPES.items():
        if norm(value).startswith(marker + " "):
            name = value[len(marker)+1:]
            return (name, kind, False) if re.fullmatch(NAME, name) else None
        if norm(value).endswith(" " + marker):
            name = value[:-(len(marker)+1)]
            return (name, kind, True) if re.fullmatch(NAME, name) else None
    return (value, "place", False) if re.fullmatch(NAME, value) else None


def resolve(title, rows, expected_digest):
    """Only explicit title location; not sender/postort, site geometry or action status."""
    if not valid_inventory(rows, expected_digest):
        return Result("HOLD", "inventory_identity")
    if not isinstance(title, str) or len(title) > 400:
        return Result("HOLD", "unsupported_title")
    title = unicodedata.normalize("NFC", title)
    if BLOCK.search(title):
        return Result("HOLD", "ambiguous_context")
    match = ACTION.fullmatch(title)
    sub = SUBSITE.fullmatch(title)
    if not match and not sub:
        return Result("HOLD", "unsupported_title")
    location = match[1] if match else sub[2]
    municipality = None
    m = re.fullmatch(r"(.+), (" + NAME + r") kommun", location)
    if m:
        location, municipality = m[1], m[2]
    if norm(location).endswith(" kommun"):
        return Result("HOLD", "municipality_only")
    # An explicit subsite must remain unresolved: the enclosing reserve is not the subsite.
    if sub:
        return Result("HOLD", "subsite_not_verified")
    parts = location.split(" och ")
    if len(parts) > 4:
        return Result("HOLD", "unsupported_location")
    chosen = []
    for part in parts:
        parsed = parse_name(part)
        if parsed is None:
            return Result("HOLD", "unsupported_location")
        name, kind, genitive = parsed
        hits = [r for r in rows if r.kind == kind and
                (norm(name) == norm(r.name) or
                 (genitive and norm(name) == norm(r.name) + "s"))]
        if municipality:
            hits = [r for r in hits if norm(r.municipality) == norm(municipality)]
        if len(hits) != 1:
            return Result("HOLD", "ambiguous_reference" if hits else "no_exact_reference")
        r = hits[0]
        identity = (r.product, r.version, r.object_id, r.semantics)
        if identity in chosen:
            return Result("HOLD", "duplicate_reference")
        chosen.append(identity)
    return Result("REFERENCE_ONLY", "exact_synthetic_reference", tuple(chosen))
