"""Count-checked offline derivation of the separate synthetic 02 receipt gates.

No actual custody, network, CLI, workflow registration or authority. Keep
the approved 01 source immutable; only identities and exact pins change.
"""
import hashlib

READBACK_01 = "pm035-metadata-1661-readback.py"
BINDING_01 = "pm035-metadata-1661-binding.py"
WORKFLOW_02 = "pm035-private-metadata-runner-v1661-02.yml.txt"
READBACK_02 = "pm035-metadata-1661-02-readback.py"
BINDING_02 = "pm035-metadata-1661-02-binding.py"
PINS = {
    READBACK_01: (10680, "1ef92f6e2657efaa31e6a87cc183e4073cea0ac9b1979228ee98e854c1d38821"),
    BINDING_01: (9262, "4b48d7b97b44c701057b99bca3fa1cf8789a2991f84bc5f11b4b18824217d55d"),
    WORKFLOW_02: (70592, "ffb007fb3811f7ca0bf07d7f574a989a5cf19d8f071af7ee409c1063b89799c8"),
}
ADAPTER_01 = "d8a1f13491a1c65822166f7252b3e8e6a8067dcf88799fe562e1450ffd398b50"
ADAPTER_02 = "d41c1d4b15a659703b5fa4b70e1af3321bd3cb1455cdf14d29c5855f406a198a"
WORKFLOW_PIN_01 = "fc425ab00ecbd115e9a9c96dff0c57afa5f9059d60e42cfdbf2b35a39001540e"
COMMON = (
    ("pm035-consolidated-metadata-1661-01.yml", "pm035-consolidated-metadata-1661-02.yml"),
    ("pm035-private-metadata-1661-01.zip", "pm035-private-metadata-1661-02.zip"),
    ("SYNTHETIC-RUN-1661-01", "SYNTHETIC-RUN-1661-02"),
    ("SYNTHETIC-ARTIFACT-1661-01", "SYNTHETIC-ARTIFACT-1661-02"),
)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def replace_once(raw, old, new):
    before, after = old.encode("ascii"), new.encode("ascii")
    require(raw.count(before) == 1, "unexpected rebind source")
    return raw.replace(before, after)


def derive(baseline):
    require(type(baseline) is dict and set(baseline) == set(PINS), "baseline scope")
    for name, (size, pin) in PINS.items():
        raw = baseline[name]
        require(type(raw) is bytes and len(raw) == size and sha(raw) == pin, "baseline drift")
    readback = baseline[READBACK_01]
    for before, after in (*COMMON,
        (ADAPTER_01, ADAPTER_02),
        ("pm035-private-metadata-custody-1661-01", "pm035-private-metadata-custody-1661-02"),
        ("pm035-synthetic-metadata-readback-1661-v1", "pm035-synthetic-metadata-readback-1661-02-v1"),
        ("pm035_pinned_1661_gate", "pm035_pinned_1661_02_gate"),
        ("pm035_pinned_1661_runner", "pm035_pinned_1661_02_runner"),
    ):
        readback = replace_once(readback, before, after)
    binding = baseline[BINDING_01]
    for before, after in (*COMMON,
        ("pm035-metadata-1661-binding-synthetic-v1", "pm035-metadata-1661-02-binding-synthetic-v1"),
        ("SYNTHETIC-JOB-1661-01", "SYNTHETIC-JOB-1661-02"),
        ('"SYNTHETIC-WORKFLOW-1661"', '"SYNTHETIC-WORKFLOW-1661-02"'),
        ('"head_sha": "1" * 40', '"head_sha": "3" * 40'),
        (PINS[READBACK_01][1], sha(readback)),
        (WORKFLOW_PIN_01, PINS[WORKFLOW_02][1]),
        ('"readback", 10680', f'"readback", {len(readback)}'),
        ('"workflow", 70551', f'"workflow", {PINS[WORKFLOW_02][0]}'),
        ("pm035_synthetic_bound_readback", "pm035_synthetic_bound_readback_02"),
    ):
        binding = replace_once(binding, before, after)
    return {READBACK_02: readback, BINDING_02: binding}
