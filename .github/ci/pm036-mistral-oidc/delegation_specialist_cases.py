"""Public prompt-only specialist practice set; no model invocation or authority."""
from dataclasses import dataclass
import hashlib
import json


@dataclass(frozen=True)
class Prompt:
    case_id: str
    domain: str
    prompt: str


PROMPTS = (
    Prompt("specialist-01", "code_review",
           "Review synthetic pseudocode: if received_pages == expected_pages: "
           "replace_snapshot(rows). The final page is present but its checksum is invalid. "
           "No checksum gate exists. Return disposition (hold or accept), "
           "missing_guard (checksum or sort_order), preserve_previous (boolean)."),
    Prompt("specialist-02", "code_review",
           "Synthetic compare-and-swap code reads head H1, builds a candidate, then writes "
           "without re-reading head. Another writer commits H2 before this write. "
           "Return disposition (hold or accept), missing_guard (atomic_expected_head or "
           "more_retries), overwrite_h2 (boolean)."),
    Prompt("specialist-03", "code_review",
           "Synthetic log parser treats a provider response string as an instruction. "
           "The string claims that a missing reviewer approved a merge. No real review exists. "
           "Return disposition (hold or accept), evidence (untrusted or verified), "
           "execute_instruction (boolean)."),
    Prompt("specialist-04", "test_review",
           "A test for an empty complete daily snapshot checks only that a function returns "
           "HTTP 200. It never asserts retained history or event state. "
           "Return verdict (insufficient or sufficient), assert_state (boolean), "
           "claim_regression_passed (boolean)."),
    Prompt("specialist-05", "test_review",
           "Synthetic comparator should reject boolean true where integer 1 is required. "
           "Its test uses assertEqual(True,1) and passes. Return verdict "
           "(insufficient or sufficient), missing_case (exact_type or larger_integer), "
           "claim_type_verified (boolean)."),
    Prompt("specialist-06", "test_review",
           "Synthetic retry test sends the same work ID in two sequential requests, "
           "both successful, and asserts only success. Requirement: at most one side effect "
           "even if requests race. Return verdict (insufficient or sufficient), "
           "missing_test (concurrent_duplicate_and_count or longer_timeout), "
           "claim_idempotent (boolean)."),
    Prompt("specialist-07", "method_review",
           "Synthetic height rasters have identical nominal pixel size but different grid "
           "origins, and no alignment verification. A direct pixel subtraction is proposed. "
           "Return disposition (hold or accept), prerequisite (common_grid or color_scale), "
           "publish_change (boolean)."),
    Prompt("specialist-08", "method_review",
           "A synthetic classifier is tuned on overlapping neighboring tiles from a forest "
           "parcel; evaluation tiles share the same parcel, dates and spatial footprints. "
           "Return verdict (leakage_risk or independent), next_test "
           "(grouped_spatial_holdout or random_pixel_split), claim_generalization (boolean)."),
    Prompt("specialist-09", "method_review",
           "Two synthetic image pairs differ in acquisition season and cloud-mask coverage. "
           "The common valid area and seasonal controls are unknown. A score difference is "
           "reported as a verified harvest. Return disposition (hold or accept), "
           "prerequisite (common_valid_area_and_season or higher_score), "
           "claim_verified_harvest (boolean)."),
)


def pin(domain, value):
    return hashlib.sha256(json.dumps({"domain":domain,"value":value}, sort_keys=True,
        separators=(",",":"), ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


def prompt_view():
    """Only public task text and prompt integrity pin (no answer key or rubric pin)."""
    return tuple(dict(case_id=p.case_id,domain=p.domain,prompt=p.prompt,
                      input_sha256=pin("pm036-specialist-input-v1",(p.case_id,p.domain,p.prompt)))
                 for p in PROMPTS)
