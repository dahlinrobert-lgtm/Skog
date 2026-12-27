"""D2.3 frozen synthetic title holdout, descriptive evaluation only.

Fixed local fixture and classifier code pins. No external/source/real-data IO,
no search activation, no classifier changes, no release authorization.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path

from scripts import diary_nature_title_taxonomy_rehearsal as taxonomy

FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/diary_nature_title_holdout_d23.json"
FIXTURE_SHA256 = "25fb79061f36a88cf61f7e4969563025f5ab94ded4215ee060f9c8ab7d526c6f"
CLASSIFIER_SHA256 = "de5bfb741ff689766a0170b497a161d4c7494ce6f14e1b3612d4e95155225c4c"
CLASSIFIER_VERSION = "synthetic-d2.1-v1"
DISPOSITIONS = ("CANDIDATE", "REVIEW", "NO_SIGNAL")
TOPICS = frozenset(("burn", "wetland", "watercourse", "forest_care", "habitat_care", "area_protection"))
STRATA = {
    "CANDIDATE": {"explicit", "paraphrase", "orthography", "clause", "multitag"},
    "REVIEW": {"negative", "ambiguous", "administrative", "mixed"},
    "NO_SIGNAL": {"conventional", "lexical", "unrelated"},
}
# Predeclared nested hypothetical query budgets, not tuned to holdout scores.
# The direct-action eight exclude protection/admin and generic care terms.
DIRECT = ("återvätning", "våtmarksrestaurering", "dikespluggning",
          "restaurering av vattendrag", "biotopvård", "naturvårdsgallring",
          "naturvårdsröjning", "frihuggning")
BUDGETS = (
    ("existing_2", taxonomy.EXISTING),
    ("existing_plus_direct_10", taxonomy.EXISTING + DIRECT),
    ("existing_plus_all_15", taxonomy.EXISTING + taxonomy.PROPOSED),
)
MAX_FIXTURE = 65536


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def decode_frozen(blob):
    if (type(blob) is not bytes or not 1 <= len(blob) <= MAX_FIXTURE
            or digest(blob) != FIXTURE_SHA256):
        raise ValueError("fixture identity")
    body = json.loads(blob, object_pairs_hook=pairs)
    if (type(body) is not dict or set(body) != {"schema", "id", "rubric", "cases"}
            or type(body["schema"]) is not int or body["schema"] != 1
            or body["id"] != "synthetic-d2.3-holdout-v1"
            or body["rubric"] != "explicit-topic-review-no-clear-signal-v1"
            or type(body["cases"]) is not list or len(body["cases"]) != 76):
        raise ValueError("fixture schema")
    seen = set()
    for i, row in enumerate(body["cases"], 1):
        if (type(row) is not dict or set(row) != {"id", "title", "gold", "topics", "stratum"}
                or row["id"] != f"H{i:02d}" or row["gold"] not in DISPOSITIONS
                or row["stratum"] not in STRATA[row["gold"]]
                or type(row["topics"]) is not list
                or len(row["topics"]) != len(set(row["topics"]))
                or not set(row["topics"]) <= TOPICS
                or (row["gold"] == "CANDIDATE") != bool(row["topics"])
                or (row["stratum"] == "multitag") != (len(row["topics"]) > 1)):
            raise ValueError("fixture row")
        normalized = taxonomy.normalize(row["title"])
        if normalized in seen:
            raise ValueError("duplicate normalized title")
        seen.add(normalized)
    if Counter(r["gold"] for r in body["cases"]) != {"CANDIDATE": 34, "REVIEW": 24, "NO_SIGNAL": 18}:
        raise ValueError("fixture class counts")
    return body["cases"]


def load_frozen():
    if (taxonomy.VERSION != CLASSIFIER_VERSION
            or digest(Path(taxonomy.__file__).read_bytes()) != CLASSIFIER_SHA256):
        raise ValueError("classifier changed; new evaluation protocol required")
    with FIXTURE.open("rb") as f:
        return decode_frozen(f.read(MAX_FIXTURE + 1))


def fraction(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "ratio": numerator / denominator if denominator else None}


def empty_counts():
    return dict.fromkeys(DISPOSITIONS, 0)


def report():
    """Only frozen fixture. All metrics are descriptive and retain denominators."""
    cases = load_frozen()
    matrix = {g: empty_counts() for g in DISPOSITIONS}
    strata = {}
    predictions = {}
    disagreements = []
    tag_tp = tag_fp = tag_fn = exact_topics = multitag_exact = multitag_total = 0
    topic_counts = {t: {"expected": 0, "detected": 0} for t in sorted(TOPICS)}
    tag_disagreements = []
    for row in cases:
        pred = taxonomy.classify(row["title"])
        if (pred.version != CLASSIFIER_VERSION or pred.evidence_level != "title_only"
                or any((pred.action_confirmed, pred.legal_status_confirmed,
                        pred.location_confirmed, pred.notification_allowed))):
            raise ValueError("authority or classifier drift")
        predictions[row["id"]] = pred.disposition
        gold, actual, stratum = row["gold"], pred.disposition, row["stratum"]
        matrix[gold][actual] += 1
        stats = strata.setdefault(stratum, {"gold": gold, "predictions": empty_counts()})
        if stats["gold"] != gold:
            raise ValueError("stratum mixed gold")
        stats["predictions"][actual] += 1
        if gold != actual:
            disagreements.append({"id": row["id"], "gold": gold, "predicted": actual,
                                  "stratum": stratum, "reasons": list(pred.reasons)})
        if gold == "CANDIDATE":
            expected = set(row["topics"])
            detected = set(pred.tags) & TOPICS
            tag_tp += len(expected & detected)
            tag_fp += len(detected - expected)
            tag_fn += len(expected - detected)
            exact_topics += expected == detected
            if len(expected) > 1:
                multitag_total += 1
                multitag_exact += expected == detected
            for t in expected:
                topic_counts[t]["expected"] += 1
                topic_counts[t]["detected"] += t in detected
            if expected != detected:
                tag_disagreements.append({"id": row["id"], "expected": sorted(expected),
                                          "detected": sorted(detected)})
    sums = {p: sum(matrix[g][p] for g in DISPOSITIONS) for p in DISPOSITIONS}
    tp = matrix["CANDIDATE"]["CANDIDATE"]
    positive = sum(matrix["CANDIDATE"].values())
    review_gold = sum(matrix["REVIEW"].values())
    no_gold = sum(matrix["NO_SIGNAL"].values())
    budgets = {}
    previous = set()
    for name, phrases in BUDGETS:
        matched = {row["id"]: taxonomy.literal_proxy(row["title"], phrases) for row in cases}
        union = {i for i, hits in matched.items() if hits}
        if not previous <= union:
            raise ValueError("non-nested query budget")
        counts = empty_counts()
        increment = empty_counts()
        candidate_after_retrieval = 0
        positives_missed_query = positives_missed_classifier = 0
        phrase_counts = {phrase: empty_counts() for phrase in phrases}
        occurrence_count = 0
        for row in cases:
            i, gold = row["id"], row["gold"]
            hits = matched[i]
            occurrence_count += len(hits)
            for phrase in hits:
                phrase_counts[phrase][gold] += 1
            if i in union:
                counts[gold] += 1
                increment[gold] += i not in previous
                candidate_after_retrieval += gold == "CANDIDATE" and predictions[i] == "CANDIDATE"
                positives_missed_classifier += gold == "CANDIDATE" and predictions[i] != "CANDIDATE"
            else:
                positives_missed_query += gold == "CANDIDATE"
        budgets[name] = {
            "phrases": list(phrases), "phrase_count": len(phrases),
            "union": len(union), "gold_counts": counts, "increment_from_previous": increment,
            "literal_match_occurrences": occurrence_count,
            "duplicate_occurrences": occurrence_count - len(union),
            "positive_retrieval": fraction(counts["CANDIDATE"], positive),
            "positive_candidate_after_retrieval": fraction(candidate_after_retrieval, positive),
            "positive_missing_query": positives_missed_query,
            "positive_retrieved_not_candidate": positives_missed_classifier,
            "per_phrase_gold_counts": phrase_counts,
        }
        previous = union
    return {
        "fixture_sha256": FIXTURE_SHA256, "classifier_sha256": CLASSIFIER_SHA256,
        "cases": len(cases), "matrix": matrix, "predicted_totals": sums,
        "metrics": {
            "candidate_precision": fraction(tp, sums["CANDIDATE"]),
            "candidate_recall": fraction(tp, positive),
            "positive_triage_recall": fraction(tp + matrix["CANDIDATE"]["REVIEW"], positive),
            "positive_no_signal": fraction(matrix["CANDIDATE"]["NO_SIGNAL"], positive),
            "review_capture": fraction(matrix["REVIEW"]["REVIEW"], review_gold),
            "review_unsafe_candidate": fraction(matrix["REVIEW"]["CANDIDATE"], review_gold),
            "review_no_signal": fraction(matrix["REVIEW"]["NO_SIGNAL"], review_gold),
            "no_signal_capture": fraction(matrix["NO_SIGNAL"]["NO_SIGNAL"], no_gold),
            "manual_review_share": fraction(sums["REVIEW"], len(cases)),
        },
        "positive_topic_metrics": {
            "micro_precision": fraction(tag_tp, tag_tp + tag_fp),
            "micro_recall": fraction(tag_tp, tag_tp + tag_fn),
            "exact_set": fraction(exact_topics, positive),
            "multitag_exact_set": fraction(multitag_exact, multitag_total),
            "by_topic": topic_counts,
        },
        "strata": strata, "disagreements": disagreements, "tag_disagreements": tag_disagreements,
        "query_proxy": budgets, "production_qualified": False,
        "live_query_allowed": False, "notification_allowed": False,
    }


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, indent=2, sort_keys=True))
