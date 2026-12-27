"""D2.5b0: validate independent-review evidence before inference, not a scorer.

No classifier import, model predictions, provider access or external dispatch.
Structural attestation is not authenticated reviewer independence.
"""
import hashlib
import json
import unicodedata

from scripts import diary_nature_title_d25_preregistration as pre

MAX_RECEIPT = 192 * 1024
RUBRIC = "docs/LANSSTYRELSEN_DIARY_D2_5_REVIEWER_RUBRIC.md"
RUBRIC_SHA = "f998d5aac9afc14d73f615b35faefa803c2c14dd96d4a5e22eab0c8c7816eae6"
ATTEST = {"not_development_author": True, "titles_and_rubric_only": True,
          "no_provisional_labels": True, "no_classifier_or_predictions": True,
          "no_external_source_material": True}
ADJ_ATTEST = {"not_development_author": True, "distinct_from_reviewer": True,
              "no_classifier_or_predictions": True, "no_external_source_material": True}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def decode(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_RECEIPT, "receipt byte bounds")
    try:
        return json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=pairs,
                          parse_constant=lambda _: require(False, "nonfinite JSON"))
    except (UnicodeError, RecursionError, json.JSONDecodeError) as exc:
        raise ValueError("invalid review JSON") from exc


def keys(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), "exact keys")


def string(value, maximum):
    return (type(value) is str and 0 < len(value) <= maximum and value == value.strip()
            and not any(unicodedata.category(c).startswith("C") for c in value))


def identity(obj):
    keys(obj, "alias role")
    require(string(obj["alias"], 80) and string(obj["role"], 120), "reviewer identity")
    return obj["alias"].casefold()


def attestation(obj, expected):
    require(type(obj) is dict and set(obj) == set(expected)
            and all(obj[k] is True for k in expected), "attestation")


def validate_label(row):
    disposition, stratum, topics = row["disposition"], row["stratum"], row["topics"]
    require(type(disposition) is str and disposition in pre.STRATA
            and type(stratum) is str and stratum in pre.STRATA[disposition]
            and type(topics) is list and all(type(t) is str for t in topics)
            and len(topics) == len(set(topics)) and set(topics) <= pre.TOPICS
            and ((disposition == "CANDIDATE") == bool(topics))
            and ((stratum == "multitag") == (len(topics) > 1)), "label semantics")
    require(type(row["uncertain"]) is bool and string(row["rationale"], 512), "review rationale")
    require(not row["uncertain"] or disposition == "REVIEW", "uncertainty requires abstention")


def semantic(row):
    return row["disposition"], row["stratum"], frozenset(row["topics"])


def validate_review(raw, packet_sha, ids, rubric_sha):
    obj = decode(raw)
    keys(obj, "schema packet_sha256 rubric_sha256 reviewer attestation rows")
    require(type(obj["schema"]) is int and obj["schema"] == 1
            and obj["packet_sha256"] == packet_sha and obj["rubric_sha256"] == rubric_sha,
            "packet/rubric binding")
    identity(obj["reviewer"])
    attestation(obj["attestation"], ATTEST)
    rows = obj["rows"]
    require(type(rows) is list and len(rows) == len(ids), "review count")
    for row, expected in zip(rows, ids):
        keys(row, "id disposition stratum topics uncertain rationale")
        require(row["id"] == expected, "ordered review identity")
        validate_label(row)
    return obj


def discrepancies(review, provisional):
    """Semantics only; reviewer uncertainty still requires adjudication."""
    rows = review["rows"]
    require(len(rows) == len(provisional), "draft count")
    result = []
    for r, p in zip(rows, provisional):
        keys(p, "id gold stratum topics")
        require(r["id"] == p["id"], "draft identity")
        draft_semantic = p["gold"], p["stratum"], frozenset(p["topics"])
        if semantic(r) != draft_semantic or r["uncertain"]:
            result.append(r["id"])
    return result


def reconcile(raw, draft_raw, packet_sha, ids, rubric_sha, adjudication_raw=None):
    """Pure evidence staging: no authorization, scoring, or actual gold promotion."""
    review = validate_review(raw, packet_sha, ids, rubric_sha)
    draft = decode(draft_raw)
    require(type(draft) is list, "draft rows")
    disputed = discrepancies(review, draft)
    rows = review["rows"]
    resolutions = {}
    if adjudication_raw is not None:
        adj = decode(adjudication_raw)
        keys(adj, "schema packet_sha256 rubric_sha256 review_sha256 draft_sha256 adjudicator attestation rows")
        require(type(adj["schema"]) is int and adj["schema"] == 1
                and adj["packet_sha256"] == packet_sha and adj["rubric_sha256"] == rubric_sha
                and adj["review_sha256"] == sha(raw) and adj["draft_sha256"] == sha(draft_raw),
                "adjudication binding")
        require(identity(adj["adjudicator"]) != identity(review["reviewer"]), "distinct adjudicator")
        attestation(adj["attestation"], ADJ_ATTEST)
        require(type(adj["rows"]) is list and len(adj["rows"]) == len(disputed), "dispute coverage")
        for r, expected in zip(adj["rows"], disputed):
            keys(r, "id disposition stratum topics uncertain rationale")
            require(r["id"] == expected, "ordered dispute identity")
            validate_label(r)
            require(r["uncertain"] is False, "unresolved adjudication")
            resolutions[expected] = r
    unresolved = [i for i in disputed if i not in resolutions]
    proposed = [resolutions.get(r["id"], r) for r in rows] if not unresolved else None
    # Denominators must be positive under frozen D2.5a protocol; not fixed to draft counts.
    strata = {r["stratum"] for r in proposed or []}
    topics = {t for r in proposed or [] for t in r["topics"]}
    complete_denoms = (strata == set().union(*pre.STRATA.values()) and topics == pre.TOPICS)
    return {"review_sha256": sha(raw), "draft_sha256": sha(draft_raw),
            "adjudication_sha256": sha(adjudication_raw) if adjudication_raw is not None else None,
            "rows": len(rows), "disputed_ids": disputed, "unresolved_ids": unresolved,
            "proposed_gold_sha256": sha(json.dumps(proposed, sort_keys=True, ensure_ascii=False,
                                                  separators=(",", ":")).encode("utf-8"))
            if proposed is not None else None,
            "denominators_structurally_complete": complete_denoms,
            "independence_verified": False, "gold_frozen": False,
            "inference_count": 0, "decision": "HOLD", "scoring_allowed": False,
            "production_allowed": False}


def _packet():
    """Only pins the title-only packet and rubric; no provisional labels read."""
    with (pre.ROOT / RUBRIC).open("rb") as f:
        rubric = f.read(pre.MAX_BYTES+1)
    require(0 < len(rubric) <= pre.MAX_BYTES and sha(rubric) == RUBRIC_SHA, "rubric pin")
    raw = pre.read_pinned(pre.PACKET)
    packet = pre.decode(raw, pre.PACKET)
    keys(packet, "schema id cases")
    require(packet["schema"] == 1 and packet["id"] == "synthetic-d2.5-blind-title-packet-v1"
            and type(packet["cases"]) is list and len(packet["cases"]) == 96, "packet schema")
    for i, row in enumerate(packet["cases"], 1):
        keys(row, "id title")
        require(row["id"] == f"J{i:03}" and string(row["title"], 512), "packet row")
    return raw, packet


def packet_info():
    raw, packet = _packet()
    return {"packet_sha256": sha(raw), "rubric_sha256": RUBRIC_SHA, "cases": len(packet["cases"]),
            "review_received": False, "inference_count": 0, "decision": "HOLD",
            "scoring_allowed": False, "production_allowed": False}

def stage_pinned_receipt(review_raw, adjudication_raw=None):
    """For a future separately supplied authorized receipt. Never scores.
    Verify review structure before opening the same-author provisional labels.
    No receipt is persisted and self-attestation cannot grant independence.
    """
    raw, packet = _packet()
    ids = [r["id"] for r in packet["cases"]]
    validate_review(review_raw, sha(raw), ids, RUBRIC_SHA)
    for path in pre.PINS:
        pre.read_pinned(path)
    draft = pre.decode(pre.read_pinned(pre.LABELS), pre.LABELS)
    pre.validate_packet(packet, draft)
    rows = json.dumps(draft["cases"], ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    return reconcile(review_raw, rows, sha(raw), ids, RUBRIC_SHA, adjudication_raw)
