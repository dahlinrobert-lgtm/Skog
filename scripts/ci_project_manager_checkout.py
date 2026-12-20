"""Offline baseline evidence for the original Project Manager CI test job.

No workflow execution, API access, credentials, or checkout mutation here.
A future benchmark must separately bind commands, revision, runtime and exits.
"""
from __future__ import annotations

import hashlib
import json
import re

MODULES = (
    "ai_consultant", "ai_resume", "ai_consultant_pilot_001",
    "ai_witness_authority", "ai_anchor_custody", "ai_readiness_custody",
    "ai_activation", "ai_coordination", "ai_routing", "ai_comparison",
    "ai_qualification", "ai_evidence", "ai_evaluation", "ai_responsibility",
    "agent", "history",
)
COMMANDS = tuple(
    f'python -m unittest discover -s tests -p "test_project_manager_{m}.py" -v'
    for m in MODULES
)
COUNTS = (13, 10, 9, 16, 16, 16, 14, 11, 17, 18, 15, 17, 12, 10, 11, 15)
IDENTITY = re.compile(r"(test_\w+) \(([A-Za-z_][\w.]*)\) \.\.\. ok")
SUMMARY = re.compile(r"Ran ([1-9][0-9]*) tests? in [0-9]+\.[0-9]+s")
TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z (.*)$")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
SEPARATOR = "-" * 70


def parse_transcript(text: str, counts: tuple[int, ...] = COUNTS) -> tuple[tuple[str, ...], ...]:
    """Accept only complete successful verbose unittest suites, in order."""
    lines = iter(text.splitlines())
    suites = []
    for expected in counts:
        ids = []
        for line in lines:
            if line == "":
                break
            match = IDENTITY.fullmatch(line)
            if not match:
                raise ValueError("unexpected test outcome or transcript line")
            method, qualified = match.groups()
            if qualified.rsplit(".", 1)[-1] != method:
                raise ValueError("test identity mismatch")
            ids.append(qualified)
        if len(ids) != expected or len(set(ids)) != len(ids):
            raise ValueError("wrong suite count or duplicate identity")
        if next(lines, None) != SEPARATOR:
            raise ValueError("missing suite separator")
        summary = SUMMARY.fullmatch(next(lines, ""))
        if not summary or int(summary.group(1)) != expected:
            raise ValueError("wrong reported count")
        if next(lines, None) != "" or next(lines, None) != "OK":
            raise ValueError("missing successful suite conclusion")
        suites.append(tuple(ids))
    if next(lines, None) is not None:
        raise ValueError("extra transcript content")
    return tuple(suites)


def extract_hosted(log: str) -> str:
    """Extract the exact historical GitHub Actions unittest step, fail closed."""
    lines = []
    for line in log.removeprefix("\ufeff").splitlines():
        match = TIMESTAMP.fullmatch(line)
        if match is None:
            raise ValueError("unrecognized hosted log framing")
        lines.append(ANSI.sub("", match.group(1)))
    start_marker = "##[group]Run " + COMMANDS[0]
    starts = [i for i, line in enumerate(lines) if line == start_marker]
    if len(starts) != 1:
        raise ValueError("missing or duplicate unittest step")
    start = starts[0]
    try:
        header_end = lines.index("##[endgroup]", start + 1)
        end = lines.index("Post job cleanup.", header_end + 1)
    except ValueError as exc:
        raise ValueError("incomplete hosted step") from exc
    shell = [i for i in range(start+1, header_end) if lines[i].startswith("shell: ")]
    if len(shell) != 1:
        raise ValueError("unrecognized hosted command boundary")
    actual = tuple(lines[start+1:shell[0]])
    if actual != COMMANDS:
        raise ValueError("hosted command mismatch")
    return "\n".join(lines[header_end+1:end]) + "\n"


def identity_digest(suites: tuple[tuple[str, ...], ...]) -> str:
    return hashlib.sha256(json.dumps(suites, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def verify_baseline(text: str) -> str:
    suites = parse_transcript(text)
    digest = identity_digest(suites)
    if digest != BASELINE_SHA256:
        raise ValueError("ordered suite identities differ from baseline")
    return digest


BASELINE_SHA256 = "706193e356753d1f0b75310081030ba3842c416f1dc78c72984ca2aaac876590"
