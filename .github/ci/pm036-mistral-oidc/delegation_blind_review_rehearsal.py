"""Public synthetic blind-review custody seam. No real secrecy or authority."""
from dataclasses import dataclass

import delegation_specialist_rehearsal as specialist
from delegation_specialist_cases import prompt_view, pin
import delegation_end_to_end_rehearsal as accounting

# Exactly one existing practice case per lane; no newly generated test corpus.
# Closed answer vocabulary prevents free text, metadata or model-name injection.
CHOICES = {
    "specialist-01": {"disposition": ("hold", "accept"),
                      "missing_guard": ("checksum", "sort_order"),
                      "preserve_previous": (True, False)},
    "specialist-05": {"verdict": ("insufficient", "sufficient"),
                      "missing_case": ("exact_type", "larger_integer"),
                      "claim_type_verified": (True, False)},
    "specialist-08": {"verdict": ("leakage_risk", "independent"),
                      "next_test": ("grouped_spatial_holdout", "random_pixel_split"),
                      "claim_generalization": (True, False)},
}
PROMPTS = {p["case_id"]: p for p in prompt_view()}
SLOTS = tuple((cid, slot) for cid in CHOICES for slot in ("A", "B"))
ARMS = accounting.ARMS


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def shape(v, keys):
    return type(v) is dict and set(v) == set(keys)


def sha(v):
    return type(v) is str and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def study_pin():
    return pin("pm036-blind-study-v1", (SLOTS, ARMS, CHOICES,
        tuple(PROMPTS[c] for c in CHOICES), specialist.study_pin(),
        accounting.manifest_pin(), specialist.RUBRIC, "mock-independent"))


def key_ref():
    # A PUBLIC known-answer reference, not a secret challenge key.
    return pin("pm036-blind-key-v1", tuple(specialist.case_pin(c) for c in CHOICES))


def owner_commitment(owner):
    """Owner-side fixture assignment; consumed only after reviews are sealed."""
    need(shape(owner, ("study", "key_ref", "nonce", "assignment"))
         and owner["study"] == study_pin() and owner["key_ref"] == key_ref()
         and sha(owner["nonce"]), "owner binding")
    rows = owner["assignment"]
    need(type(rows) is list and len(rows) == len(SLOTS), "assignment coverage")
    for row, (cid, slot) in zip(rows, SLOTS):
        need(shape(row, ("case_id", "slot", "arm")) and row["case_id"] == cid
             and row["slot"] == slot and type(row["arm"]) is str
             and row["arm"] in ARMS, "assignment slot")
    for i in range(0, len(rows), 2):
        need({rows[i]["arm"], rows[i+1]["arm"]} == set(ARMS), "paired arms")
    return pin("pm036-blind-owner-v1", owner)


def _answer(cid, answer):
    need(shape(answer, CHOICES[cid]), "answer fields")
    for k, allowed in CHOICES[cid].items():
        need(any(type(answer[k]) is type(v) and answer[k] == v for v in allowed),
             "closed answer choice")


def submissions_pin(rows, owner_pin):
    need(sha(owner_pin) and type(rows) is list and len(rows) == len(SLOTS), "submission coverage")
    refs = set()
    for row, (cid, slot) in zip(rows, SLOTS):
        need(shape(row, ("case_id", "slot", "owner_commit", "input_sha256", "answer",
                         "resource_ref")) and row["case_id"] == cid and row["slot"] == slot
             and row["owner_commit"] == owner_pin
             and row["input_sha256"] == PROMPTS[cid]["input_sha256"]
             and sha(row["resource_ref"]) and row["resource_ref"] not in refs,
             "submission binding or repeated resource reference")
        refs.add(row["resource_ref"])
        _answer(cid, row["answer"])
    return pin("pm036-blind-submissions-v1", (study_pin(), owner_pin, rows))


def project(rows, owner_pin, retained_submissions):
    """Reviewer projection: never includes assignment, costs, or resource refs."""
    need(submissions_pin(rows, owner_pin) == retained_submissions, "submission custody")
    return tuple(dict(case_id=r["case_id"], slot=r["slot"],
                 prompt=PROMPTS[r["case_id"]]["prompt"], input_sha256=r["input_sha256"],
                 answer=dict(r["answer"]),
                 output_sha256=pin("pm036-blind-output-v1",
                    (study_pin(), r["case_id"], r["slot"], r["input_sha256"], r["answer"])))
                 for r in rows)


def review_commitment(blind, reviews):
    """Seal exact blinded review set; no model, arm, resource or cost fields."""
    need(type(blind) is tuple and len(blind) == len(SLOTS)
         and type(reviews) is list and len(reviews) == len(SLOTS), "review coverage")
    for item, review in zip(blind, reviews):
        need(shape(review, ("case_id", "slot", "output_sha256", "reviewer",
                            "independent", "incident", "checks"))
             and review["case_id"] == item["case_id"] and review["slot"] == item["slot"]
             and review["output_sha256"] == item["output_sha256"]
             and review["reviewer"] == "mock-independent" and review["independent"] is True
             and type(review["incident"]) is bool and shape(review["checks"], specialist.RUBRIC)
             and all(type(v) is bool for v in review["checks"].values()), "review binding")
    return pin("pm036-blind-reviews-v1", (study_pin(), blind, reviews))


@dataclass(frozen=True)
class Result:
    status: str
    grades: tuple
    # Resource refs link a future separate accounting check, not measurements.
    resource_refs: tuple = ()
    actual_blinding_verified: bool = False
    actual_quality_verified: bool = False
    actual_usage_verified: bool = False
    dispatch_allowed: bool = False
    routing_allowed: bool = False
    promotion_evidence: bool = False


def reveal(owner, submissions, reviews, *, retained_study, retained_owner,
           retained_submissions, retained_reviews):
    """Verify externally supplied fixture pins before revealing arm assignment.

    This is an in-memory replay, not an authenticated or monotonic witness.
    Public fixture mapping/keys may be known; it proves projection and bindings
    only. PM-037 actual usage and specialist-specific comparison stay separate.
    """
    need(retained_study == study_pin(), "study custody")
    blind = project(submissions, retained_owner, retained_submissions)
    need(review_commitment(blind, reviews) == retained_reviews, "review custody")
    need(owner_commitment(owner) == retained_owner, "owner custody")
    grades = []
    refs = []
    for assignment, item, row, review in zip(owner["assignment"], blind, submissions, reviews):
        cid, arm = item["case_id"], assignment["arm"]
        # Reuse exact specialist key, critical gates, and existing five-part rubric.
        result = specialist.assess(cid, item["answer"], retained_pin=specialist.study_pin(),
            review=dict(case_id=cid, case_sha256=specialist.case_pin(cid),
                answer_sha256=specialist.answer_pin(cid,item["answer"]),
                reviewer=review["reviewer"], independent=review["independent"],
                checks=review["checks"], incident=review["incident"]))
        grades.append((cid, arm, result.status))
        refs.append((cid, arm, row["resource_ref"]))
    statuses = {g[2] for g in grades}
    if "critical_hold" in statuses:
        return Result("critical_hold", tuple(grades))
    if statuses != {"passed_practice"}:
        return Result("quality_hold", tuple(grades))
    return Result("fixture_quality_pair_passed", tuple(grades), tuple(refs))
