"""Offline exact membership validation for the dual-profile Samråd rehearsal.

Git tree evidence is not runner attestation. These labels nominate profiles for
a diagnostic audition only. No raw archive reads, fallback, publication or CLI.
"""
from .samrad_archive_receipt import decode, digest, sha, require
from .samrad_compatibility_audit import validate_pins, OID, REPOSITORY
from .samrad_legacy_presence import REVIEWED_WRITER_BLOB

NATIVE_WRITER_CONTEXT = "0d59f0d5d74bb852af7ac5808ef296396150629d"
PROFILES = {REVIEWED_WRITER_BLOB: "legacy_presence_candidate",
            NATIVE_WRITER_CONTEXT: "native_strict_candidate"}
MAX_METADATA = 64 * 1024


def validate_cohort(pins_raw, cohort_raw, *, approved_pins_sha256, approved_cohort_sha256):
    """Return exact profile routing (metadata only) after independent digest pins.

    Caller must independently review Git evidence; this function verifies
    structure, binding and no missing/extra member, not the truth of Git facts.
    Both profiles still need real payload qualification; legacy never has
    completeness/absence/baseline authority.
    """
    for raw, expected in ((pins_raw, approved_pins_sha256), (cohort_raw, approved_cohort_sha256)):
        digest(expected)
        require(isinstance(raw, bytes) and 0 < len(raw) <= MAX_METADATA
                and sha(raw) == expected, "profile metadata pin mismatch")
    pins, cohort = decode(pins_raw), decode(cohort_raw)
    validate_pins(pins)
    require(set(cohort) == {"schema_version", "repository", "pins_sha256", "evidence_kind",
                            "runner_attested", "publication_authorized", "entries"}
            and type(cohort["schema_version"]) is int and cohort["schema_version"] == 1
            and cohort["repository"] == REPOSITORY and cohort["pins_sha256"] == approved_pins_sha256
            and cohort["evidence_kind"] == "git_tree_writer_context_only"
            and cohort["runner_attested"] is False and cohort["publication_authorized"] is False,
            "profile cohort identity")
    rows = cohort["entries"]
    require(isinstance(rows, list) and len(rows) == len(pins["archives"]), "profile member count")
    result = {}
    seen_blobs = set()
    for entry, item in zip(pins["archives"], rows, strict=True):
        require(isinstance(item, dict) and set(item) == {
                    "entry", "introducing_commit", "parent_commit", "introducing_tree",
                    "archive_tree", "writer_blob", "parent_writer_blob", "profile",
                    "context", "runner_attested", "related_run_ids"
                }, "profile member shape")
        record = item["entry"]
        require(isinstance(record, dict) and set(record) == set(entry)
                and type(record.get("bytes")) is int and record == entry
                and entry["blob"] not in seen_blobs, "profile exact member mismatch")
        seen_blobs.add(entry["blob"])
        for key in ("introducing_commit", "parent_commit", "introducing_tree",
                    "archive_tree", "writer_blob", "parent_writer_blob"):
            require(isinstance(item[key], str) and OID.fullmatch(item[key]), "profile tree identity")
        require(item["introducing_commit"] != item["parent_commit"]
                and item["writer_blob"] == item["parent_writer_blob"]
                and item["writer_blob"] in PROFILES and item["profile"] == PROFILES[item["writer_blob"]]
                and item["runner_attested"] is False, "profile writer context mismatch")
        require(item["context"] in ("archive_commit", "restored_archive", "retained_repair")
                and (item["profile"] != "legacy_presence_candidate" or item["context"] == "archive_commit"),
                "profile unsupported restoration context")
        ids = item["related_run_ids"]
        require(isinstance(ids, list) and len(ids) <= 100
                and all(type(run) is int and run > 0 for run in ids)
                and ids == sorted(set(ids)), "profile related run metadata")
        result[entry["path"]] = {"profile": item["profile"], "writer_blob": item["writer_blob"],
                                 "runner_attested": False}
    require(result[pins["archives"][-1]["path"]]["profile"] == "native_strict_candidate",
            "profile seed tip must remain native")
    return result
