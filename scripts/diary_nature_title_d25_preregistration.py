"""D2.5a pre-inference freeze validation only; deliberately no classifier import."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
PACKET = "tests/fixtures/diary_nature_title_d25_review_packet.json"
LABELS = "tests/fixtures/diary_nature_title_d25_provisional_labels.json"
OLD_FIXTURE = "tests/fixtures/diary_nature_title_holdout_d23.json"
OLD_DEV = "tests/test_diary_nature_title_taxonomy_rehearsal.py"
OLD_SEMANTIC_TEST = "tests/test_diary_nature_title_semantic_rehearsal.py"
PINS = {
    PACKET: "f29c9adf407f8529b8642a67e0ef163e2de83584cc13d3886c51487db6f795bd",
    LABELS: "caf08640e059396ae7c07830e6ebd0af3317d784f9abb1bec86a32a150fc0fdc",
    OLD_FIXTURE: "25fb79061f36a88cf61f7e4969563025f5ab94ded4215ee060f9c8ab7d526c6f",
    OLD_DEV: "afd958635173fb153cf47388616b7ae79cefdc31ae9f9a4c2461015f05bb3512",
    OLD_SEMANTIC_TEST: "bdc32a67f29eb7c6163e8b1cf633745b55a663a92900e2f2a0eaf726d321e0fb",
    "scripts/diary_nature_title_taxonomy_rehearsal.py":
        "de5bfb741ff689766a0170b497a161d4c7494ce6f14e1b3612d4e95155225c4c",
    "scripts/diary_nature_title_semantic_rehearsal.py":
        "26910f2c8fd916726fc3db85202639810d30607c5a34ea3aa0843280a50f6195",
    "scripts/diary_nature_title_holdout_rehearsal.py":
        "8aee9629798e636068f69ee8e0bc44ef304a5d39d47ae88245843219ca2437c4",
}
MAX_BYTES = 65536
TOPICS = frozenset(("burn", "wetland", "watercourse", "forest_care", "habitat_care", "area_protection"))
STRATA = {"CANDIDATE": {"explicit", "paraphrase", "multitag"},
          "REVIEW": {"negative", "administrative", "mixed", "ambiguous"},
          "NO_SIGNAL": {"conventional", "lexical", "unrelated"}}
CLASS_COUNTS = {"CANDIDATE": 36, "REVIEW": 36, "NO_SIGNAL": 24}
STRATUM_COUNTS = {"explicit": 12, "paraphrase": 18, "multitag": 6,
                  "negative": 9, "administrative": 9, "mixed": 9, "ambiguous": 9,
                  "conventional": 8, "lexical": 8, "unrelated": 8}
# Integer percent rules frozen before inference. All denominators must be positive;
# final reviewed labels, not the provisional class counts, determine denominators.
MIN_PERCENT = {
    "candidate_precision": 90, "candidate_recall": 80,
    "candidate_plus_review_recall": 95, "review_recall": 80,
    "no_signal_recall": 85, "exact_candidate_topics_recall": 75,
    "paraphrase_candidate_recall": 70, "multitag_exact_candidate_recall": 65,
    "per_topic_candidate_tag_recall": 70,
}
MAX_COUNTS = {"negative_or_admin_or_mixed_to_candidate": 0,
              "no_signal_to_candidate": 0, "authority_true": 0,
              "missing_or_duplicate_predictions": 0}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def _pairs(items):
    output = {}
    for key, value in items:
        require(key not in output, "duplicate JSON key")
        output[key] = value
    return output


def decode(raw, path):
    require(path in PINS and type(raw) is bytes and 0 < len(raw) <= MAX_BYTES
            and hashlib.sha256(raw).hexdigest() == PINS[path], "pin or bounds")
    return json.loads(raw, object_pairs_hook=_pairs)


def read_pinned(path):
    require(path in PINS, "unknown pin path")
    with (ROOT / path).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(0 < len(raw) <= MAX_BYTES and hashlib.sha256(raw).hexdigest() == PINS[path], "pin or bounds")
    return raw


def normalize(title):
    """Match the prior classifier's documented title normalization, not inference."""
    require(type(title) is str and 1 <= len(title) <= 512
            and not any(unicodedata.category(c).startswith("C") for c in title), "title")
    value = " ".join(unicodedata.normalize("NFC", title).casefold().split())
    require(1 <= len(value) <= 512, "normalized title")
    return value.replace("‐", "-").replace("‑", "-").replace("–", "-")


def _keys(row, expected, label):
    require(type(row) is dict and set(row) == set(expected.split()), label)


def validate_packet(packet, draft):
    _keys(packet, "schema id cases", "packet keys")
    _keys(draft, "schema id title_packet_sha256 review_status cases", "label keys")
    require(type(packet["schema"]) is int and packet["schema"] == 1
            and type(draft["schema"]) is int and draft["schema"] == 1
            and packet["id"] == "synthetic-d2.5-blind-title-packet-v1"
            and draft["id"] == "synthetic-d2.5-provisional-labels-v1"
            and draft["title_packet_sha256"] == PINS[PACKET]
            and draft["review_status"] == "same_author_provisional_not_independent", "fixture identity/status")
    require(type(packet["cases"]) is list and type(draft["cases"]) is list
            and len(packet["cases"]) == len(draft["cases"]) == 96, "case count")
    titles = set()
    for i, (row, label) in enumerate(zip(packet["cases"], draft["cases"]), 1):
        _keys(row, "id title", "title-only row")
        _keys(label, "id gold stratum topics", "label row")
        require(row["id"] == label["id"] == f"J{i:03}", "ordered identity")
        title = normalize(row["title"])
        require(title not in titles, "duplicate normalized title")
        titles.add(title)
        gold, stratum, topics = label["gold"], label["stratum"], label["topics"]
        require(type(gold) is str and gold in STRATA and type(stratum) is str and stratum in STRATA[gold]
                and type(topics) is list and all(type(t) is str for t in topics)
                and len(topics) == len(set(topics)) and set(topics) <= TOPICS
                and (gold == "CANDIDATE") == bool(topics)
                and (stratum == "multitag") == (len(topics) > 1), "provisional label")
    require(Counter(row["gold"] for row in draft["cases"]) == CLASS_COUNTS, "class counts")
    require(Counter(row["stratum"] for row in draft["cases"]) == STRATUM_COUNTS, "stratum counts")
    require(Counter(t for row in draft["cases"] for t in row["topics"])
            == dict.fromkeys(TOPICS, 7), "topic counts")
    return titles


def development_titles():
    """AST constants only; no classifier or unittest module is imported/executed."""
    old = decode(read_pinned(OLD_FIXTURE), OLD_FIXTURE)
    titles = {normalize(row["title"]) for row in old["cases"]}
    # Includes all valid string literals in two pinned test modules, a conservative
    # lexical superset of their literal title examples; not a semantic novelty check.
    for path in (OLD_DEV, OLD_SEMANTIC_TEST):
        tree = ast.parse(read_pinned(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and type(node.value) is str:
                try:
                    titles.add(normalize(node.value))
                except ValueError:
                    pass
    return titles


def report():
    for path in PINS:
        read_pinned(path)
    packet = decode(read_pinned(PACKET), PACKET)
    draft = decode(read_pinned(LABELS), LABELS)
    titles = validate_packet(packet, draft)
    require(not titles & development_titles(), "exact normalized developmental overlap")
    return {"scope": "synthetic_pre_inference_freeze", "cases": len(titles),
            "provisional_class_counts": CLASS_COUNTS.copy(), "provisional_stratum_counts": STRATUM_COUNTS.copy(),
            "exact_normalized_development_overlap": 0, "pinned_files": len(PINS),
            "minimum_percent": MIN_PERCENT.copy(), "maximum_counts": MAX_COUNTS.copy(),
            "independent_review": False, "new_fixture_inference_count": 0,
            "quality_result": "HOLD", "source_access_allowed": False,
            "notification_allowed": False, "production_allowed": False}
