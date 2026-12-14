"""Fail closed on PyPI metadata mismatch or OSV vulnerability findings."""
import json
import re
import urllib.request
from pathlib import Path

LOCK = Path("requirements/private-property-crypto-linux-py312.txt")
FILES = {
    "cryptography": "cryptography-51.0.1-cp311-abi3-manylinux_2_34_x86_64.whl",
    "cffi": "cffi-2.1.1-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
    "pycparser": "pycparser-3.12-py3-none-any.whl",
}


def fetch(url, body=None):
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "User-Agent": "Skog-crypto-audit/1"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def main():
    seen = set()
    for line in LOCK.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        match = re.fullmatch(r"([a-z]+)==([0-9.]+) --hash=sha256:([a-f0-9]{64})", line)
        if not match:
            raise ValueError("invalid lock entry")
        name, version, digest = match.groups()
        if name in seen or name not in FILES:
            raise ValueError("unexpected dependency")
        seen.add(name)
        metadata = fetch(f"https://pypi.org/pypi/{name}/{version}/json")
        matches = [f for f in metadata["urls"] if f["filename"] == FILES[name]]
        if len(matches) != 1 or matches[0]["digests"]["sha256"] != digest or matches[0]["yanked"]:
            raise ValueError(f"PyPI metadata mismatch: {name}")
        print(f"{name} {version}: PyPI filename/hash match; not yanked", flush=True)
        result = fetch("https://api.osv.dev/v1/query", json.dumps({"package": {"name": name, "ecosystem": "PyPI"}, "version": version}).encode())
        if not isinstance(result, dict) or set(result) - {"vulns", "next_page_token"} or result.get("next_page_token"):
            raise ValueError("unexpected or incomplete OSV response")
        findings = result.get("vulns", [])
        if not isinstance(findings, list):
            raise ValueError("invalid OSV response")
        if findings:
            raise ValueError(f"{name}: OSV findings: {[v['id'] for v in findings]}")
        print(f"{name}: no OSV findings returned", flush=True)
    if seen != set(FILES):
        raise ValueError("incomplete lock")


if __name__ == "__main__":
    main()
