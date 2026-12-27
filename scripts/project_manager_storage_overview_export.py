"""GD9.6c offline export of the exact reviewed documentary view, no I/O."""
import hashlib
import json

from scripts.project_manager_storage_overview import project_storage_overview

SOURCE_REPOSITORY = "dahlinrobert-lgtm/Skog"
SOURCE_COMMIT = "4e26c5f383ace2f49cca53597103979838b09fbe"
PROJECTION_BYTES = 23948
PROJECTION_SHA256 = "4b6db685f8cf900eca41ceea415f1e57226da5f82524b34d096a539b230a0197"


def export_storage_overview(base_raw, extension_raw, proposal_raw, matrix_raw):
    """Return canonical bytes only for the exact GD9.6a output; otherwise None.

    SOURCE_COMMIT is historical reviewed provenance, not caller attestation or
    current inventory. No IO, transfer, publication, or operational authority.
    """
    model = project_storage_overview(base_raw, extension_raw, proposal_raw, matrix_raw)
    if (model["classification"] != "documentary_pm_storage_overview"
            or model["decision"] != "HOLD" or model["operation_allowed"] is not False):
        return None
    raw = json.dumps(model, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                     allow_nan=False).encode("ascii")
    if len(raw) != PROJECTION_BYTES or hashlib.sha256(raw).hexdigest() != PROJECTION_SHA256:
        return None
    return raw
