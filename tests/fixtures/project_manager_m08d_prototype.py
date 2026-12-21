"""
M08D: korrigerad fristående prototyp för syntetiska GitHub-händelser.

Python 3.10+, endast standardbiblioteket. Inga nätverksanrop, filskrivningar,
Gmail-/GitHub-integrationer, autentiseringsuppgifter eller extern lagring.

Kör enhetstesterna lokalt med:
    python m08d_prototype.py

Viktiga antaganden och begränsningar:
- Indatan är en allowlistad mappning med syntetiska fält, inte ett riktigt
  e-postmeddelande. Fria e-posttexter, HTML och bifogade filer accepteras inte.
  Samtliga nycklar måste vara strängar; andra nyckeltyper ger ValueError.
- Tillstånd lagras endast i minnet och försvinner när processen avslutas.
- Arbets-ID är deterministiska och oberoende av meddelande-ID, GitHub-händelse-ID
  och PR head-SHA. Repository ingår alltid i dedupliceringsnyckeln.
- Schemalagda lyckade körningar korreleras via failure_fingerprint. En verklig
  implementation behöver en dokumenterad och granskad korrelationsnyckel.
- Omordning hanteras med occurred_at. Tidiga lyckade körningar och PR-mergningar
  senareläggs utan att skapa uppgifter och spelas upp när felet/konflikten kommer.
- Vid samma tidpunkt vinner felet/konflikten konservativt. Flera olika head-SHA
  vid samma tidpunkt ger head_sha=None, sorterade kandidater och manuell kontroll.
  Klockskev kan därför påverka resultatet.
- P0 används endast för olösta schemalagda körningar. Övriga typer kan inte få
  P0 i denna prototyp, även om en verklig riskanalys skulle motivera det.
- Tokenförnyelse är alltid ett förslag som kräver kontroll av fortsatt behov.
  Olika expires_at vid samma occurred_at ger expires_at=None, synliga kandidater
  och manuell kontroll i stället för ett ankomstordningsberoende val.
- verified_resolution sätts aldrig automatiskt. Prototypen implementerar inte
  något arbetsflöde för mänsklig verifiering eller slutlig stängning.
- Kontrollen mot känsliga markörer är begränsad och ersätter inte en riktig
  secret-scanning. Skicka inte privata data eller autentiseringsuppgifter.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import re
import unittest
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Mapping, Optional, Set, Tuple


EVENT_TYPES = frozenset(
    {
        "scheduled_workflow_failed",
        "scheduled_workflow_succeeded",
        "token_expiring",
        "pull_request_conflict",
        "pull_request_merged",
        "security_alert_created",
    }
)
INPUT_FIELDS = frozenset(
    {
        "message_id",
        "github_event_id",
        "event_type",
        "repository",
        "entity_id",
        "occurred_at",
        "head_sha",
        "failure_fingerprint",
        "expires_at",
    }
)
REQUIRED_FIELDS = frozenset(
    {
        "message_id",
        "github_event_id",
        "event_type",
        "repository",
        "entity_id",
        "occurred_at",
    }
)
ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
REPO_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]{0,199}")
SHA_RE = re.compile(r"[0-9a-fA-F]{7,64}")
FORBIDDEN_MARKERS = ("ghp_", "github_pat_", "-----begin", "password=", "secret=")


def _text(value: Any, name: str, pattern: Optional[re.Pattern[str]] = None) -> str:
    """Validerar obetrodda, korta textfält utan att tolka dem som HTML."""
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{name} måste vara en icke-tom, trimmad sträng")
    if len(value) > 200:
        raise ValueError(f"{name} är för långt")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"{name} innehåller kontrolltecken")
    lowered = value.lower()
    if any(marker in lowered for marker in FORBIDDEN_MARKERS):
        raise ValueError(f"{name} innehåller en förbjuden känslig markör")
    if pattern is not None and pattern.fullmatch(value) is None:
        raise ValueError(f"{name} har ogiltigt format")
    return value


def _utc(value: Any, name: str) -> datetime:
    if not isinstance(value, datetime):
        raise ValueError(f"{name} måste vara en datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} måste innehålla tidszon")
    return value.astimezone(timezone.utc)


def _parse_iso(value: str, name: str) -> datetime:
    _text(value, name)
    candidate = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError as exc:
        raise ValueError(f"{name} är inte giltig ISO-8601") from exc
    return _utc(parsed, name)


@dataclass(frozen=True)
class SyntheticEvent:
    """Allowlistad händelse. message_id och github_event_id är olika identiteter."""

    message_id: str
    github_event_id: str
    event_type: str
    repository: str
    entity_id: str
    occurred_at: datetime
    head_sha: Optional[str] = None
    failure_fingerprint: Optional[str] = None
    expires_at: Optional[datetime] = None

    def __post_init__(self) -> None:
        _text(self.message_id, "message_id", ID_RE)
        _text(self.github_event_id, "github_event_id", ID_RE)
        _text(self.event_type, "event_type", ID_RE)
        _text(self.repository, "repository", REPO_RE)
        _text(self.entity_id, "entity_id", ID_RE)
        if self.event_type not in EVENT_TYPES:
            raise ValueError("event_type är inte allowlistad")
        object.__setattr__(self, "occurred_at", _utc(self.occurred_at, "occurred_at"))

        if self.head_sha is not None:
            _text(self.head_sha, "head_sha", SHA_RE)
        if self.failure_fingerprint is not None:
            _text(self.failure_fingerprint, "failure_fingerprint", ID_RE)
        if self.expires_at is not None:
            object.__setattr__(self, "expires_at", _utc(self.expires_at, "expires_at"))

        scheduled = self.event_type in {
            "scheduled_workflow_failed",
            "scheduled_workflow_succeeded",
        }
        pull_request = self.event_type in {
            "pull_request_conflict",
            "pull_request_merged",
        }
        token = self.event_type == "token_expiring"

        if scheduled and self.failure_fingerprint is None:
            raise ValueError("Schemalagda händelser kräver failure_fingerprint")
        if not scheduled and self.failure_fingerprint is not None:
            raise ValueError("failure_fingerprint är endast tillåten för schemalagda händelser")
        if pull_request:
            if not self.entity_id.isdigit():
                raise ValueError("PR entity_id måste vara ett syntetiskt PR-nummer")
            if self.head_sha is None:
                raise ValueError("PR-händelser kräver head_sha")
        elif self.head_sha is not None:
            raise ValueError("head_sha är endast tillåten för PR-händelser")
        if token and self.expires_at is None:
            raise ValueError("token_expiring kräver expires_at")
        if not token and self.expires_at is not None:
            raise ValueError("expires_at är endast tillåten för token_expiring")

    @classmethod
    def from_untrusted_email(cls, data: Mapping[str, Any]) -> "SyntheticEvent":
        """Accepterar endast explicita syntetiska fält, aldrig fri e-posttext."""
        if not isinstance(data, Mapping):
            raise ValueError("Indatan måste vara en mappning")
        if any(not isinstance(key, str) for key in data):
            raise ValueError("Ogiltiga nyckeltyper: alla nycklar måste vara strängar")
        missing = REQUIRED_FIELDS - set(data)
        if missing:
            raise ValueError(f"Saknade obligatoriska fält: {sorted(missing)}")
        unknown = set(data) - INPUT_FIELDS
        if unknown:
            raise ValueError(f"Otillåtna fält: {sorted(unknown)}")
        values: Dict[str, Any] = dict(data)
        for key, value in values.items():
            if isinstance(value, str):
                _text(value, key)
        for name in ("occurred_at", "expires_at"):
            if isinstance(values.get(name), str):
                values[name] = _parse_iso(values[name], name)
        return cls(**values)

    def _payload(self, include_message_id: bool) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "github_event_id": self.github_event_id,
            "event_type": self.event_type,
            "repository": self.repository,
            "entity_id": self.entity_id,
            "occurred_at": self.occurred_at.isoformat(),
            "head_sha": self.head_sha,
            "failure_fingerprint": self.failure_fingerprint,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
        }
        if include_message_id:
            payload["message_id"] = self.message_id
        return payload

    def _fingerprint(self, include_message_id: bool) -> str:
        encoded = json.dumps(
            self._payload(include_message_id),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def github_fingerprint(self) -> str:
        """Samma GitHub-händelse kan återkomma i ett nytt e-postmeddelande."""
        return self._fingerprint(include_message_id=False)

    def message_fingerprint(self) -> str:
        return self._fingerprint(include_message_id=True)


@dataclass
class PendingEvent:
    """En händelse som väntar på sin skapande fel-/konflikthändelse."""

    work_id: str
    event: SyntheticEvent
    message_ids: Set[str] = field(default_factory=set)


@dataclass
class WorkItem:
    work_id: str
    dedup_key: str
    repository: str
    kind: str
    entity_id: str
    title: str
    created_at: datetime
    updated_at: datetime
    priority: str = "P3"
    status: str = "ny"
    proposal: str = ""
    head_sha: Optional[str] = None
    failure_fingerprint: Optional[str] = None
    expires_at: Optional[datetime] = None
    token_expiry_observations: Set[Tuple[datetime, datetime]] = field(default_factory=set)
    expires_at_ambiguous: bool = False
    expires_at_candidates: Set[datetime] = field(default_factory=set)
    last_failure_at: Optional[datetime] = None
    last_success_at: Optional[datetime] = None
    last_conflict_at: Optional[datetime] = None
    merged_at: Optional[datetime] = None
    head_observations: Set[Tuple[datetime, str]] = field(default_factory=set)
    head_sha_ambiguous: bool = False
    head_sha_candidates: Set[str] = field(default_factory=set)
    technical_success: bool = False
    technical_recovery: bool = False
    verified_resolution: bool = False
    human_verification_required: bool = True
    continued_need_confirmed: bool = False
    message_ids: Set[str] = field(default_factory=set)
    github_event_ids: Set[str] = field(default_factory=set)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "work_id": self.work_id,
            "dedup_key": self.dedup_key,
            "repository": self.repository,
            "kind": self.kind,
            "entity_id": self.entity_id,
            "title": self.title,
            "priority": self.priority,
            "status": self.status,
            "proposal": self.proposal,
            "head_sha": self.head_sha,
            "head_sha_ambiguous": self.head_sha_ambiguous,
            "head_sha_candidates": sorted(self.head_sha_candidates),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "expires_at_ambiguous": self.expires_at_ambiguous,
            "expires_at_candidates": sorted(
                candidate.isoformat() for candidate in self.expires_at_candidates
            ),
            "technical_success": self.technical_success,
            "technical_recovery": self.technical_recovery,
            "verified_resolution": self.verified_resolution,
            "human_verification_required": self.human_verification_required,
            "continued_need_confirmed": self.continued_need_confirmed,
            "message_ids": sorted(self.message_ids),
            "github_event_ids": sorted(self.github_event_ids),
            "occurrence_count": len(self.github_event_ids),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


class ProposalEngine:
    """Minnesbaserad motor som endast returnerar förslag, aldrig verkställer dem."""

    def __init__(self) -> None:
        self.tasks: Dict[str, WorkItem] = {}
        self._message_fingerprints: Dict[str, str] = {}
        self._github_fingerprints: Dict[str, str] = {}
        self._message_work: Dict[str, Optional[str]] = {}
        self._github_work: Dict[str, Optional[str]] = {}
        self._pending: Dict[str, PendingEvent] = {}

    @staticmethod
    def _identity(
        event: SyntheticEvent, kind: str, fingerprint: Optional[str] = None
    ) -> Tuple[str, str]:
        dedup_key = json.dumps(
            [event.repository, kind, event.entity_id, fingerprint],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        digest = hashlib.sha256(dedup_key.encode("utf-8")).hexdigest()[:20].upper()
        return dedup_key, f"WI-{digest}"

    @staticmethod
    def _title(kind: str, entity_id: str) -> str:
        titles = {
            "scheduled_workflow": f"Schemalagd körning: {entity_id}",
            "token_renewal": f"Tokenförnyelse kräver behovskontroll: {entity_id}",
            "pull_request": f"PR {entity_id}: konflikthantering och verifiering",
            "security_alert": f"Säkerhetsvarning: {entity_id}",
        }
        return titles[kind]

    def _create(
        self, event: SyntheticEvent, kind: str, dedup_key: str, work_id: str
    ) -> WorkItem:
        item = WorkItem(
            work_id=work_id,
            dedup_key=dedup_key,
            repository=event.repository,
            kind=kind,
            entity_id=event.entity_id,
            title=self._title(kind, event.entity_id),
            created_at=event.occurred_at,
            updated_at=event.occurred_at,
            failure_fingerprint=event.failure_fingerprint,
        )
        self.tasks[work_id] = item
        return item

    @staticmethod
    def _occurrence(item: WorkItem, event: SyntheticEvent) -> None:
        item.message_ids.add(event.message_id)
        item.github_event_ids.add(event.github_event_id)
        item.created_at = min(item.created_at, event.occurred_at)
        item.updated_at = max(item.updated_at, event.occurred_at)

    def _defer(
        self, event: SyntheticEvent, work_id: str
    ) -> Tuple[str, None]:
        pending = self._pending.get(event.github_event_id)
        if pending is None:
            pending = PendingEvent(work_id=work_id, event=event)
            self._pending[event.github_event_id] = pending
        pending.message_ids.add(event.message_id)
        return "ignored_no_open_incident", None

    def _release_pending(self, work_id: str) -> None:
        """Tillämpa tidigare mottagna händelser i deterministisk tidsordning."""
        item = self.tasks[work_id]
        ready = sorted(
            (p for p in self._pending.values() if p.work_id == work_id),
            key=lambda p: (p.event.occurred_at, p.event.github_event_id),
        )
        for pending in ready:
            source = pending.event
            if item.kind == "scheduled_workflow":
                self._apply_scheduled(item, source)
            elif item.kind == "pull_request":
                self._apply_pull_request(item, source)
            else:
                raise ValueError("Oväntad typ av senarelagd händelse")
            item.message_ids.update(pending.message_ids)
            self._github_work[source.github_event_id] = work_id
            for message_id in pending.message_ids:
                self._message_work[message_id] = work_id
            del self._pending[source.github_event_id]

    def _remember(
        self, event: SyntheticEvent, work_id: Optional[str]
    ) -> None:
        self._message_fingerprints[event.message_id] = event.message_fingerprint()
        self._github_fingerprints[event.github_event_id] = event.github_fingerprint()
        self._message_work[event.message_id] = work_id
        self._github_work[event.github_event_id] = work_id

    def _result(
        self, event: SyntheticEvent, action: str, work_id: Optional[str]
    ) -> Dict[str, Any]:
        item = self.tasks.get(work_id) if work_id is not None else None
        return {
            "action": action,
            "message_id": event.message_id,
            "github_event_id": event.github_event_id,
            "work_id": work_id,
            "task": item.to_dict() if item else None,
        }

    def handle(self, event: SyntheticEvent) -> Dict[str, Any]:
        message_fp = event.message_fingerprint()
        github_fp = event.github_fingerprint()
        if (
            event.message_id in self._message_fingerprints
            and self._message_fingerprints[event.message_id] != message_fp
        ):
            raise ValueError("message_id återanvänds med annat innehåll")
        if (
            event.github_event_id in self._github_fingerprints
            and self._github_fingerprints[event.github_event_id] != github_fp
        ):
            raise ValueError("github_event_id återanvänds med annat innehåll")

        seen_message = event.message_id in self._message_fingerprints
        seen_github = event.github_event_id in self._github_fingerprints
        if seen_message or seen_github:
            pending = self._pending.get(event.github_event_id)
            if pending is not None:
                pending.message_ids.add(event.message_id)
                self._remember(event, None)
                return self._result(event, "duplicate", None)
            work_id = (
                self._github_work.get(event.github_event_id)
                if seen_github
                else self._message_work.get(event.message_id)
            )
            if work_id is not None:
                item = self.tasks.get(work_id)
                if item is not None:
                    item.message_ids.add(event.message_id)
            self._remember(event, work_id)
            return self._result(event, "duplicate", work_id)

        action, work_id = self._apply(event)
        self._remember(event, work_id)
        return self._result(event, action, work_id)

    def _apply(self, event: SyntheticEvent) -> Tuple[str, Optional[str]]:
        if event.event_type in {
            "scheduled_workflow_failed",
            "scheduled_workflow_succeeded",
        }:
            return self._scheduled(event)
        if event.event_type == "token_expiring":
            return self._token(event)
        if event.event_type in {"pull_request_conflict", "pull_request_merged"}:
            return self._pull_request(event)
        return self._security_alert(event)

    def _scheduled(self, event: SyntheticEvent) -> Tuple[str, Optional[str]]:
        kind = "scheduled_workflow"
        dedup_key, work_id = self._identity(
            event, kind, event.failure_fingerprint
        )
        item = self.tasks.get(work_id)
        if item is None and event.event_type == "scheduled_workflow_succeeded":
            return self._defer(event, work_id)
        action = "update" if item else "create"
        if item is None:
            item = self._create(event, kind, dedup_key, work_id)
        self._apply_scheduled(item, event)
        if action == "create":
            self._release_pending(work_id)
        return action, work_id

    def _apply_scheduled(self, item: WorkItem, event: SyntheticEvent) -> None:
        self._occurrence(item, event)
        if event.event_type == "scheduled_workflow_failed":
            item.last_failure_at = (
                event.occurred_at
                if item.last_failure_at is None
                else max(item.last_failure_at, event.occurred_at)
            )
        else:
            item.last_success_at = (
                event.occurred_at
                if item.last_success_at is None
                else max(item.last_success_at, event.occurred_at)
            )

        item.verified_resolution = False
        recovered = (
            item.last_failure_at is not None
            and item.last_success_at is not None
            and item.last_success_at > item.last_failure_at
        )
        if recovered:
            item.status = "teknisk_återhämtning_avvaktar_verifiering"
            item.priority = "P2"
            item.technical_recovery = True
            item.technical_success = True
            item.proposal = (
                "Mänsklig granskare ska verifiera grundorsak, åtgärd och bevis."
            )
        else:
            item.status = "olöst_schemalagd_körning"
            item.priority = "P0"
            item.technical_recovery = False
            item.technical_success = False
            item.proposal = "Utred fellogg, felsignal och ansvarig åtgärd."

    def _token(self, event: SyntheticEvent) -> Tuple[str, str]:
        kind = "token_renewal"
        dedup_key, work_id = self._identity(event, kind)
        item = self.tasks.get(work_id)
        action = "update" if item else "create"
        if item is None:
            item = self._create(event, kind, dedup_key, work_id)
        self._occurrence(item, event)
        if event.expires_at is None:
            raise ValueError("token_expiring kräver expires_at")
        item.token_expiry_observations.add((event.occurred_at, event.expires_at))

        latest_token_time = max(ts for ts, _ in item.token_expiry_observations)
        candidates = sorted(
            {
                expiry
                for ts, expiry in item.token_expiry_observations
                if ts == latest_token_time
            }
        )
        item.expires_at_candidates = set(candidates)
        item.expires_at_ambiguous = len(candidates) > 1
        item.expires_at = None if item.expires_at_ambiguous else candidates[0]
        item.priority = "P1"
        item.human_verification_required = True
        item.continued_need_confirmed = False
        item.verified_resolution = False
        item.technical_success = False
        item.technical_recovery = False
        if item.expires_at_ambiguous:
            item.status = "tvetydigt_utgångsdatum_kräver_manuell_kontroll"
            item.proposal = (
                "Flera expires_at finns vid samma occurred_at. Kontrollera fortsatt "
                "behov och rätt utgångsdatum manuellt. Förnya inte automatiskt."
            )
        else:
            item.status = "förslag_kräver_behovskontroll"
            item.proposal = (
                "Kontrollera fortsatt behov. Förnya endast om behovet kvarstår, "
                "via godkänd secret-hantering."
            )
        return action, work_id

    def _pull_request(self, event: SyntheticEvent) -> Tuple[str, Optional[str]]:
        kind = "pull_request"
        dedup_key, work_id = self._identity(event, kind)
        item = self.tasks.get(work_id)
        if item is None and event.event_type == "pull_request_merged":
            return self._defer(event, work_id)
        action = "update" if item else "create"
        if item is None:
            item = self._create(event, kind, dedup_key, work_id)
        self._apply_pull_request(item, event)
        if action == "create":
            self._release_pending(work_id)
        return action, work_id

    def _apply_pull_request(self, item: WorkItem, event: SyntheticEvent) -> None:
        self._occurrence(item, event)
        if event.head_sha is None:
            raise ValueError("PR-händelser kräver head_sha")
        item.head_observations.add((event.occurred_at, event.head_sha))

        if event.event_type == "pull_request_conflict":
            item.last_conflict_at = (
                event.occurred_at
                if item.last_conflict_at is None
                else max(item.last_conflict_at, event.occurred_at)
            )
        else:
            item.merged_at = (
                event.occurred_at
                if item.merged_at is None
                else max(item.merged_at, event.occurred_at)
            )

        latest_head_time = max(ts for ts, _ in item.head_observations)
        candidates = sorted(
            {
                sha
                for ts, sha in item.head_observations
                if ts == latest_head_time
            }
        )
        item.head_sha_candidates = set(candidates)
        item.head_sha_ambiguous = len(candidates) > 1
        item.head_sha = None if item.head_sha_ambiguous else candidates[0]

        item.verified_resolution = False
        merged = item.merged_at is not None and (
            item.last_conflict_at is None or item.merged_at > item.last_conflict_at
        )
        if merged:
            item.status = "mergad_avvaktar_verifiering"
            item.priority = "P3"
            item.technical_success = True
            item.technical_recovery = False
            item.proposal = "Verifiera acceptanskriterier och efterkontroller manuellt."
        else:
            item.status = "öppen_mergekonflikt"
            item.priority = "P2"
            item.technical_success = False
            item.technical_recovery = False
            item.proposal = "Lös konflikten, kör kontroller och begär granskning."
        if item.head_sha_ambiguous:
            item.proposal += (
                " Samma tidsstämpel har flera head-SHA; manuell kontroll krävs."
            )

    def _security_alert(self, event: SyntheticEvent) -> Tuple[str, str]:
        kind = "security_alert"
        dedup_key, work_id = self._identity(event, kind)
        item = self.tasks.get(work_id)
        action = "update" if item else "create"
        if item is None:
            item = self._create(event, kind, dedup_key, work_id)
        self._occurrence(item, event)
        item.priority = "P1"
        item.status = "öppen_säkerhetstriagering"
        item.proposal = "Mänsklig triagering av allvarlighet, påverkan och åtgärd."
        item.verified_resolution = False
        item.technical_success = False
        item.technical_recovery = False
        return action, work_id


BASE = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def event(number: int, event_type: str, hour: int = 0, **changes: Any) -> SyntheticEvent:
    values: Dict[str, Any] = {
        "message_id": f"msg-{number}",
        "github_event_id": f"gh-{number}",
        "event_type": event_type,
        "repository": "synthetic/example",
        "entity_id": "wf-1",
        "occurred_at": BASE + timedelta(hours=hour),
    }
    values.update(changes)
    if event_type in {
        "scheduled_workflow_failed",
        "scheduled_workflow_succeeded",
    }:
        values.setdefault("failure_fingerprint", "build-step")
    return SyntheticEvent(**values)


class ProposalEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = ProposalEngine()

    def test_01_failure_creates_p0_and_separates_ids(self) -> None:
        source = event(1, "scheduled_workflow_failed")
        result = self.engine.handle(source)
        task = result["task"]
        self.assertEqual(result["action"], "create")
        self.assertEqual(task["priority"], "P0")
        self.assertEqual(task["status"], "olöst_schemalagd_körning")
        self.assertNotIn(result["work_id"], {source.message_id, source.github_event_id})
        self.assertFalse(task["verified_resolution"])

    def test_02_repeated_failure_updates_same_work_item(self) -> None:
        first = self.engine.handle(event(1, "scheduled_workflow_failed", 0))
        second = self.engine.handle(event(2, "scheduled_workflow_failed", 1))
        self.assertEqual(first["work_id"], second["work_id"])
        self.assertEqual(second["action"], "update")
        self.assertEqual(second["task"]["occurrence_count"], 2)
        self.assertEqual(len(self.engine.tasks), 1)

    def test_03_repository_changes_dedup_identity(self) -> None:
        first = self.engine.handle(
            event(1, "scheduled_workflow_failed", repository="synthetic/a")
        )
        second = self.engine.handle(
            event(2, "scheduled_workflow_failed", repository="synthetic/b")
        )
        self.assertNotEqual(first["work_id"], second["work_id"])
        self.assertEqual(len(self.engine.tasks), 2)

    def test_04_pr_head_sha_does_not_change_work_id(self) -> None:
        first = self.engine.handle(
            event(
                1,
                "pull_request_conflict",
                entity_id="42",
                head_sha="aaaaaaa",
            )
        )
        second = self.engine.handle(
            event(
                2,
                "pull_request_conflict",
                1,
                entity_id="42",
                head_sha="bbbbbbb",
            )
        )
        self.assertEqual(first["work_id"], second["work_id"])
        self.assertEqual(second["task"]["head_sha"], "bbbbbbb")
        self.assertEqual(len(self.engine.tasks), 1)

    def test_05_later_success_is_only_technical_recovery(self) -> None:
        self.engine.handle(event(1, "scheduled_workflow_failed", 0))
        result = self.engine.handle(event(2, "scheduled_workflow_succeeded", 1))
        task = result["task"]
        self.assertTrue(task["technical_recovery"])
        self.assertTrue(task["technical_success"])
        self.assertFalse(task["verified_resolution"])
        self.assertEqual(task["priority"], "P2")
        self.assertEqual(task["status"], "teknisk_återhämtning_avvaktar_verifiering")

    def test_06_old_success_does_not_close_newer_failure(self) -> None:
        self.engine.handle(event(1, "scheduled_workflow_failed", 2))
        result = self.engine.handle(event(2, "scheduled_workflow_succeeded", 1))
        self.assertEqual(result["task"]["priority"], "P0")
        self.assertEqual(result["task"]["status"], "olöst_schemalagd_körning")

    def test_07_old_failure_does_not_reopen_newer_success(self) -> None:
        self.engine.handle(event(1, "scheduled_workflow_failed", 1))
        self.engine.handle(event(2, "scheduled_workflow_succeeded", 3))
        result = self.engine.handle(event(3, "scheduled_workflow_failed", 0))
        self.assertEqual(result["task"]["status"], "teknisk_återhämtning_avvaktar_verifiering")
        self.assertEqual(result["task"]["priority"], "P2")
        self.assertEqual(result["task"]["occurrence_count"], 3)

    def test_08_new_failure_after_recovery_reopens_p0(self) -> None:
        self.engine.handle(event(1, "scheduled_workflow_failed", 0))
        self.engine.handle(event(2, "scheduled_workflow_succeeded", 1))
        result = self.engine.handle(event(3, "scheduled_workflow_failed", 2))
        self.assertEqual(result["task"]["priority"], "P0")
        self.assertFalse(result["task"]["technical_recovery"])
        self.assertFalse(result["task"]["verified_resolution"])

    def test_09_duplicate_message_and_github_event_are_idempotent(self) -> None:
        source = event(1, "scheduled_workflow_failed")
        self.engine.handle(source)
        exact_duplicate = self.engine.handle(source)
        new_email_same_github_event = self.engine.handle(
            replace(source, message_id="msg-other")
        )
        self.assertEqual(exact_duplicate["action"], "duplicate")
        self.assertEqual(new_email_same_github_event["action"], "duplicate")
        self.assertEqual(new_email_same_github_event["task"]["occurrence_count"], 1)
        self.assertEqual(len(self.engine.tasks), 1)

    def test_10_conflicting_github_event_id_is_rejected(self) -> None:
        source = event(1, "scheduled_workflow_failed")
        self.engine.handle(source)
        with self.assertRaises(ValueError):
            self.engine.handle(replace(source, repository="synthetic/other"))

    def test_11_token_renewal_requires_continued_need_check(self) -> None:
        first = self.engine.handle(
            event(
                1,
                "token_expiring",
                entity_id="build-token-alias",
                expires_at=BASE + timedelta(days=1),
            )
        )
        second = self.engine.handle(
            event(
                2,
                "token_expiring",
                1,
                entity_id="build-token-alias",
                expires_at=BASE + timedelta(days=2),
            )
        )
        self.assertEqual(first["work_id"], second["work_id"])
        self.assertEqual(second["task"]["priority"], "P1")
        self.assertEqual(second["task"]["status"], "förslag_kräver_behovskontroll")
        self.assertFalse(second["task"]["continued_need_confirmed"])
        self.assertTrue(second["task"]["human_verification_required"])
        self.assertEqual(len(self.engine.tasks), 1)

    def test_12_pr_merge_does_not_auto_verify_resolution(self) -> None:
        self.engine.handle(
            event(1, "pull_request_conflict", entity_id="42", head_sha="aaaaaaa")
        )
        result = self.engine.handle(
            event(
                2,
                "pull_request_merged",
                1,
                entity_id="42",
                head_sha="bbbbbbb",
            )
        )
        self.assertTrue(result["task"]["technical_success"])
        self.assertFalse(result["task"]["verified_resolution"])
        self.assertEqual(result["task"]["status"], "mergad_avvaktar_verifiering")

    def test_13_untrusted_email_rejects_unknown_and_sensitive_fields(self) -> None:
        valid = {
            "message_id": "msg-1",
            "github_event_id": "gh-1",
            "event_type": "scheduled_workflow_failed",
            "repository": "synthetic/example",
            "entity_id": "wf-1",
            "occurred_at": "2026-01-01T12:00:00Z",
            "failure_fingerprint": "build-step",
        }
        with self.assertRaises(ValueError):
            SyntheticEvent.from_untrusted_email({**valid, "body": "<img src=x>"})
        with self.assertRaises(ValueError):
            SyntheticEvent.from_untrusted_email({**valid, "entity_id": "ghp_abcdef"})

    def test_14_security_alert_never_gets_p0_in_this_prototype(self) -> None:
        result = self.engine.handle(
            event(1, "security_alert_created", entity_id="alert-1")
        )
        self.assertEqual(result["task"]["priority"], "P1")
        self.assertTrue(result["task"]["human_verification_required"])
        self.assertFalse(result["task"]["verified_resolution"])

    def test_15_orphan_success_creates_no_task(self) -> None:
        result = self.engine.handle(event(1, "scheduled_workflow_succeeded"))
        self.assertEqual(result["action"], "ignored_no_open_incident")
        self.assertIsNone(result["work_id"])
        self.assertEqual(len(self.engine.tasks), 0)

    def test_16_equal_timestamps_leave_failure_unresolved(self) -> None:
        self.engine.handle(event(1, "scheduled_workflow_failed", 0))
        result = self.engine.handle(event(2, "scheduled_workflow_succeeded", 0))
        self.assertEqual(result["task"]["priority"], "P0")
        self.assertFalse(result["task"]["technical_recovery"])

    def test_17_success_before_older_failure_is_replayed(self) -> None:
        self.engine.handle(event(1, "scheduled_workflow_succeeded", 2))
        result = self.engine.handle(event(2, "scheduled_workflow_failed", 1))
        self.assertEqual(result["task"]["status"], "teknisk_återhämtning_avvaktar_verifiering")
        self.assertEqual(result["task"]["priority"], "P2")
        self.assertEqual(result["task"]["occurrence_count"], 2)
        self.assertFalse(result["task"]["verified_resolution"])

    def test_18_merge_before_older_conflict_is_replayed(self) -> None:
        self.engine.handle(
            event(1, "pull_request_merged", 2, entity_id="42", head_sha="bbbbbbb")
        )
        result = self.engine.handle(
            event(2, "pull_request_conflict", 1, entity_id="42", head_sha="aaaaaaa")
        )
        self.assertEqual(result["task"]["status"], "mergad_avvaktar_verifiering")
        self.assertEqual(result["task"]["head_sha"], "bbbbbbb")
        self.assertEqual(result["task"]["occurrence_count"], 2)
        self.assertFalse(result["task"]["verified_resolution"])

    def test_19_newer_conflict_wins_over_older_deferred_merge(self) -> None:
        self.engine.handle(
            event(1, "pull_request_merged", 1, entity_id="42", head_sha="aaaaaaa")
        )
        result = self.engine.handle(
            event(2, "pull_request_conflict", 2, entity_id="42", head_sha="bbbbbbb")
        )
        self.assertEqual(result["task"]["status"], "öppen_mergekonflikt")
        self.assertEqual(result["task"]["head_sha"], "bbbbbbb")
        self.assertFalse(result["task"]["technical_success"])

    def test_20_equal_time_head_sha_is_deterministic_and_conservative(self) -> None:
        first = event(1, "pull_request_conflict", 0, entity_id="42", head_sha="aaaaaaa")
        second = event(2, "pull_request_conflict", 0, entity_id="42", head_sha="bbbbbbb")

        def run(order: Tuple[SyntheticEvent, ...]) -> Dict[str, Any]:
            engine = ProposalEngine()
            for source in order:
                result = engine.handle(source)
            return result["task"]

        forward = run((first, second))
        reverse = run((second, first))
        self.assertEqual(forward, reverse)
        self.assertIsNone(forward["head_sha"])
        self.assertTrue(forward["head_sha_ambiguous"])
        self.assertEqual(forward["head_sha_candidates"], ["aaaaaaa", "bbbbbbb"])
        self.assertFalse(forward["verified_resolution"])

    def test_21_equal_merge_and_conflict_time_keeps_conflict_open(self) -> None:
        merge = event(1, "pull_request_merged", 0, entity_id="42", head_sha="aaaaaaa")
        conflict = event(2, "pull_request_conflict", 0, entity_id="42", head_sha="bbbbbbb")
        for order in ((merge, conflict), (conflict, merge)):
            engine = ProposalEngine()
            for source in order:
                result = engine.handle(source)
            self.assertEqual(result["task"]["status"], "öppen_mergekonflikt")
            self.assertFalse(result["task"]["technical_success"])
            self.assertFalse(result["task"]["verified_resolution"])

    def test_22_new_message_preserves_history_without_new_github_event(self) -> None:
        source = event(1, "scheduled_workflow_failed")
        self.engine.handle(source)
        result = self.engine.handle(replace(source, message_id="msg-other"))
        self.assertEqual(result["action"], "duplicate")
        self.assertEqual(result["task"]["occurrence_count"], 1)
        self.assertEqual(result["task"]["github_event_ids"], ["gh-1"])
        self.assertEqual(result["task"]["message_ids"], ["msg-1", "msg-other"])

    def test_23_pending_duplicate_messages_are_preserved_on_replay(self) -> None:
        source = event(1, "scheduled_workflow_succeeded", 2)
        self.engine.handle(source)
        self.engine.handle(replace(source, message_id="msg-other"))
        result = self.engine.handle(event(2, "scheduled_workflow_failed", 1))
        self.assertEqual(result["task"]["occurrence_count"], 2)
        self.assertEqual(
            result["task"]["message_ids"], ["msg-1", "msg-2", "msg-other"]
        )

    def test_24_missing_required_fields_have_clear_validation_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "Saknade obligatoriska fält"):
            SyntheticEvent.from_untrusted_email({})
        valid = {
            "message_id": "msg-1",
            "github_event_id": "gh-1",
            "event_type": "scheduled_workflow_failed",
            "repository": "synthetic/example",
            "entity_id": "wf-1",
            "occurred_at": "2026-01-01T12:00:00Z",
        }
        with self.assertRaisesRegex(ValueError, "failure_fingerprint"):
            SyntheticEvent.from_untrusted_email(valid)

    def test_25_all_six_orders_with_latest_success_converge(self) -> None:
        sources = (
            event(1, "scheduled_workflow_failed", 1),
            event(2, "scheduled_workflow_failed", 2),
            event(3, "scheduled_workflow_succeeded", 3),
        )
        outcomes = set()
        for order in itertools.permutations(sources):
            engine = ProposalEngine()
            for source in order:
                result = engine.handle(source)
            task = result["task"]
            outcomes.add(
                (
                    task["status"],
                    task["priority"],
                    task["technical_recovery"],
                    task["verified_resolution"],
                    task["occurrence_count"],
                )
            )
        self.assertEqual(
            outcomes,
            {("teknisk_återhämtning_avvaktar_verifiering", "P2", True, False, 3)},
        )

    def test_26_all_six_orders_with_middle_success_converge_to_open(self) -> None:
        sources = (
            event(1, "scheduled_workflow_failed", 1),
            event(2, "scheduled_workflow_succeeded", 2),
            event(3, "scheduled_workflow_failed", 3),
        )
        outcomes = set()
        for order in itertools.permutations(sources):
            engine = ProposalEngine()
            for source in order:
                result = engine.handle(source)
            task = result["task"]
            outcomes.add(
                (
                    task["status"],
                    task["priority"],
                    task["technical_recovery"],
                    task["verified_resolution"],
                    task["occurrence_count"],
                )
            )
        self.assertEqual(
            outcomes,
            {("olöst_schemalagd_körning", "P0", False, False, 3)},
        )

    def test_27_equal_token_time_is_deterministic_and_conservative(self) -> None:
        first = event(
            1,
            "token_expiring",
            0,
            entity_id="build-token-alias",
            expires_at=BASE + timedelta(days=1),
        )
        second = event(
            2,
            "token_expiring",
            0,
            entity_id="build-token-alias",
            expires_at=BASE + timedelta(days=2),
        )

        def run(order: Tuple[SyntheticEvent, ...]) -> Dict[str, Any]:
            engine = ProposalEngine()
            for source in order:
                result = engine.handle(source)
            return result["task"]

        forward = run((first, second))
        reverse = run((second, first))
        self.assertEqual(forward, reverse)
        self.assertIsNone(forward["expires_at"])
        self.assertTrue(forward["expires_at_ambiguous"])
        self.assertEqual(
            forward["expires_at_candidates"],
            sorted(
                [
                    (BASE + timedelta(days=1)).isoformat(),
                    (BASE + timedelta(days=2)).isoformat(),
                ]
            ),
        )
        self.assertEqual(
            forward["status"], "tvetydigt_utgångsdatum_kräver_manuell_kontroll"
        )
        self.assertTrue(forward["human_verification_required"])
        self.assertFalse(forward["continued_need_confirmed"])
        self.assertFalse(forward["verified_resolution"])

    def test_28_mixed_key_types_raise_value_error_without_state_change(self) -> None:
        self.engine.handle(event(90, "scheduled_workflow_failed"))
        before = {
            work_id: item.to_dict() for work_id, item in self.engine.tasks.items()
        }
        payload = {
            "message_id": "msg-token",
            "github_event_id": "gh-token",
            "event_type": "token_expiring",
            "repository": "synthetic/example",
            "entity_id": "build-token-alias",
            "occurred_at": "2026-01-01T12:00:00Z",
            "expires_at": "2026-01-02T12:00:00Z",
            7: "heltalsnyckel",
            "extra": "strängnyckel",
        }
        original = dict(payload)
        with self.assertRaisesRegex(ValueError, "Ogiltiga nyckeltyper"):
            SyntheticEvent.from_untrusted_email(payload)
        after = {
            work_id: item.to_dict() for work_id, item in self.engine.tasks.items()
        }
        self.assertEqual(after, before)
        self.assertEqual(payload, original)


if __name__ == "__main__":
    unittest.main(verbosity=2)