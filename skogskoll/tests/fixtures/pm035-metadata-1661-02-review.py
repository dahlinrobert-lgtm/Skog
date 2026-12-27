"""Offline-only exact derivative of the consumed 1.66.1/01 candidate.

No CLI, network, workflow registration, dispatch or retry authority.
Keep the transport payload, fail-closed invocation and budget unchanged.
"""
import ast
import base64
import hashlib

BASELINE = "pm035-private-metadata-runner-v1661.yml.txt"
CANDIDATE = "pm035-private-metadata-runner-v1661-02.yml.txt"
BASELINE_PIN = "fc425ab00ecbd115e9a9c96dff0c57afa5f9059d60e42cfdbf2b35a39001540e"
ADAPTER_PIN = "d8a1f13491a1c65822166f7252b3e8e6a8067dcf88799fe562e1450ffd398b50"
PATH_01 = "pm035-consolidated-metadata-1661-01.yml"
PATH_02 = "pm035-consolidated-metadata-1661-02.yml"
ARCHIVE_01 = "pm035-private-metadata-1661-01.zip"
ARCHIVE_02 = "pm035-private-metadata-1661-02.zip"
SCHEMA_01 = "pm035-private-metadata-custody-1661-01"
SCHEMA_02 = "pm035-private-metadata-custody-1661-02"
NAME_01 = "PM035 private metadata 1.66.1 01 (one-shot candidate)"
NAME_02 = "PM035 private metadata 1.66.1 02 (one-shot candidate)"
DESCRIPTION_01 = "Explicit approved RUN-METADATA-ONLY:<reviewed SHA>"
DESCRIPTION_02 = "STOP - replace DO-NOT-RUN with approved RUN-METADATA-ONLY:<reviewed SHA> before final click"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def replace_once(raw, old, new):
    require(raw.count(old) == 1, "unexpected migration source")
    return raw.replace(old, new)


def bootstrap(raw):
    text = raw.decode("ascii")
    body = text.split("<<'PM035_SEALED_PY'\n", 1)[1].split(
        "          PM035_SEALED_PY\n", 1)[0]
    parsed = ast.parse("\n".join(line[10:] for line in body.splitlines()))
    encoded = ast.literal_eval(parsed.body[1].value.args[0])
    adapter = base64.b64decode(encoded, validate=True)
    pin = ast.literal_eval(parsed.body[2].test.comparators[0])
    require(sha(adapter) == pin, "sealed adapter pin")
    payload = ast.literal_eval(parsed.body[-2].value)
    return adapter, payload


def derive(raw):
    require(type(raw) is bytes and sha(raw) == BASELINE_PIN, "baseline drift")
    old, payload = bootstrap(raw)
    require(sha(old) == ADAPTER_PIN, "adapter drift")
    new = old
    for before, after in ((PATH_01, PATH_02), (ARCHIVE_01, ARCHIVE_02),
                          (SCHEMA_01, SCHEMA_02)):
        new = replace_once(new, before.encode("ascii"), after.encode("ascii"))
    candidate = replace_once(raw, base64.b64encode(old), base64.b64encode(new))
    candidate = replace_once(candidate, ADAPTER_PIN.encode(), sha(new).encode())
    candidate = replace_once(candidate, NAME_01.encode(), NAME_02.encode())
    candidate = replace_once(candidate, DESCRIPTION_01.encode(), DESCRIPTION_02.encode())
    assert bootstrap(candidate) == (new, payload)
    return candidate
