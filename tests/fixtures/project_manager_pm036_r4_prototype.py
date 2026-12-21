"""
PM-036-A/B revision 4 (PM-036-R4): syntetisk statusmotor för Skogssikt.

Python 3.10+, endast standardbiblioteket, endast processminne. Inga nätverksanrop,
filskrivningar, integrationer eller autentiseringsuppgifter.

SÄKERHETSMODELL OCH BEGRÄNSNINGAR
- FixtureConfig är den enda betrodda aktörskonfigurationen. Inkommande förslag kan
  inte registrera eller ändra aktörer. Python-objekt är dock ingen verklig
  säkerhetsgräns mot en fientlig körande process.
- Observationer skapas alltid som Inkommen utan evidens eller historik. Motorn
  kopierar endast tillåtna indatafält till internt tillstånd.
- Evidens och bedömningar binds till rapport, observation, revision,
  revisionsgeneration, statusgeneration och avsedd övergång. Varje evidensutkast
  måste ha ett strukturerat RevisionPin som förberetts för exakt denna kontext.
  Motorn kontrollerar pinnen före mutering och fyller aldrig i den åt anroparen.
  Fördröjda, saknade eller felbundna pins avvisas atomärt, även vid A-B-A.
  ID:n är globalt unika. Fritext i note eller motivation är aldrig revisionsbevis.
- Konfliktlösning kräver ägarrollen via samma kontrollväg oavsett registrerings-API
  och måste referera exakt samtliga aktuella bedömningar. Nya motstridiga
  bedömningar aktiverar konflikten igen.
- Om pinnad revision ändras ogiltigförklaras gammal evidens. Tidigare verifiering
  behålls i historiken men överförs inte till den nya revisionen.
- Historik är append-only via motorns API och exponeras som oföränderliga tupler.
  logical_time är en deterministisk sekvensräknare, aldrig väggklocka.
- reopen_on_current_revision() återöppnar senare livscykellägen atomärt på aktuell
  main med ny revisionsbunden evidens, oberoende granskning och ägarbeslut. Varje
  post i paketet måste ha samma förhandspinnade målkontext; ett paket förberett på
  revision B kan inte lämnas in och bindas om till C efter en mainändring.
- main_epoch skiljer olika main-generationer även vid revisionstur och retur (A-B-A).
  Disposition kräver aktuell generation; utredning och rättelse blockeras inte.
- Olösta konflikter blockerar disposition och genomförande men inte utredning eller
  återöppning. Konfliktlösning måste vara färsk för den relevanta övergången.
- GitHub-issuet och spårbara dispositionskommentarer är auktoritativa. inbox_view()
  är endast en härledd läsvy och visar current_revision, freshness samt skillnaden
  mellan aktuell, historisk och omstridd verifiering. Den skriver aldrig.

Kör lokalt:
    python3 -m unittest pm036_prototype_r4 -v
"""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from dataclasses import dataclass, field, FrozenInstanceError, replace
from typing import Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Statusar, roller och evidens
# ---------------------------------------------------------------------------

INKOMMEN = "Inkommen"
UNDER_UTREDNING = "Under utredning"
IDEA_FORKASTAD = "Idé förkastad"
GODKAND_PLANERAD = "Godkänd/planerad"
IMPLEMENTERAS = "Implementeras"
VERIFIERAT_GENOMFORD = "Verifierat genomförd"
REDAN_LOST = "Redan löst/utanför scope"

STATUSES = frozenset({
    INKOMMEN, UNDER_UTREDNING, IDEA_FORKASTAD, GODKAND_PLANERAD,
    IMPLEMENTERAS, VERIFIERAT_GENOMFORD, REDAN_LOST,
})

E_TRIAGE = "triage_note"
E_REVIEW = "review_statement"
E_OWNER = "owner_decision"
E_VERIF = "verification_evidence"
E_REVISION = "revision_pin"
E_NEW = "new_evidence"
E_EXISTING = "existing_solution_evidence"
E_CONFLICT = "conflict_resolution"

ROLE_PROPOSER = "proposer"
ROLE_REVIEWER = "reviewer"
ROLE_OWNER = "owner"
ROLE_AI = "ai"
ROLES = frozenset({ROLE_PROPOSER, ROLE_REVIEWER, ROLE_OWNER, ROLE_AI})

REVIEW_KINDS = frozenset({E_REVIEW, E_OWNER, E_VERIF})
NOT_VERIFICATION = frozenset({"merge_commit", "ci_success"})
ALLOWED_EVIDENCE_KINDS = frozenset({
    E_TRIAGE, E_REVIEW, E_OWNER, E_VERIF, E_REVISION, E_NEW,
    E_EXISTING, E_CONFLICT, *NOT_VERIFICATION,
})

ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")


class StatusError(Exception):
    """Basklass för regelbrott."""


class InvalidInputError(StatusError, ValueError):
    pass


class ForbiddenTransition(StatusError):
    pass


class MissingEvidence(StatusError):
    pass


class SelfAttestationError(StatusError):
    pass


class ForgedApprovalError(StatusError):
    pass


class StaleRevisionError(StatusError):
    pass


class ConflictError(StatusError):
    pass


class DuplicateProposalError(StatusError):
    pass


class DuplicateObservationError(StatusError):
    pass


class DuplicateReportError(StatusError):
    pass


class DuplicateEvidenceError(StatusError):
    pass


class DuplicateAssessmentError(StatusError):
    pass


class ActorRegistrationError(StatusError):
    pass


class UnknownActorError(StatusError):
    pass


class UnknownReportError(StatusError):
    pass


class UnknownObservationError(StatusError):
    pass


class UnknownAssessmentError(StatusError):
    pass


def _identifier(value: object, name: str) -> str:
    if not isinstance(value, str) or ID_RE.fullmatch(value) is None:
        raise InvalidInputError(f"{name} har ogiltigt format")
    return value


def _text(value: object, name: str, max_length: int = 500, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise InvalidInputError(f"{name} måste vara text")
    if not allow_empty and (not value or value != value.strip()):
        raise InvalidInputError(f"{name} måste vara ifylld och trimmad")
    if allow_empty and value and value != value.strip():
        raise InvalidInputError(f"{name} måste vara trimmad")
    if len(value) > max_length or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise InvalidInputError(f"{name} har ogiltig längd eller kontrolltecken")
    return value


def _normalized(text: str) -> str:
    return " ".join(text.split()).strip().lower()


def content_hash(text: str) -> str:
    return hashlib.sha256(_normalized(text).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Actor:
    actor_id: str
    role: str

    def __post_init__(self) -> None:
        _identifier(self.actor_id, "actor_id")
        if self.role not in ROLES:
            raise InvalidInputError(f"Okänd roll: {self.role}")


@dataclass(frozen=True)
class FixtureConfig:
    """Betrodd testkonfiguration, separat från inkommande förslag."""

    current_revision: str
    actors: Tuple[Actor, ...]

    def __post_init__(self) -> None:
        _identifier(self.current_revision, "current_revision")
        if not isinstance(self.actors, tuple) or any(type(a) is not Actor for a in self.actors):
            raise InvalidInputError("actors måste vara en tupel av Actor")
        ids = [a.actor_id for a in self.actors]
        if len(ids) != len(set(ids)):
            raise InvalidInputError("Aktörs-ID:n måste vara unika i FixtureConfig")


@dataclass(frozen=True)
class Observation:
    """Rent incoming-förslag. Status, evidens och historik kan inte skickas in."""

    observation_id: str
    proposer_id: str
    revision: Optional[str]
    content: str

    def __post_init__(self) -> None:
        _identifier(self.observation_id, "observation_id")
        _identifier(self.proposer_id, "proposer_id")
        if self.revision is not None:
            _identifier(self.revision, "revision")
        _text(self.content, "content", max_length=5000)

    @property
    def content_hash(self) -> str:
        return content_hash(self.content)


@dataclass(frozen=True)
class RevisionPin:
    """Strukturerad förväntad kontext, aldrig härledd från fritext."""

    report_id: str
    observation_id: str
    revision: str
    main_epoch: int
    revision_epoch: int
    status_epoch: int
    from_status: str
    to_status: str

    def __post_init__(self) -> None:
        _identifier(self.report_id, "report_id")
        _identifier(self.observation_id, "observation_id")
        _identifier(self.revision, "revision")
        for name in ("main_epoch", "revision_epoch", "status_epoch"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise InvalidInputError(f"{name} måste vara ett icke-negativt heltal")
        if self.from_status not in STATUSES or self.to_status not in STATUSES:
            raise InvalidInputError("RevisionPin har okänd från- eller tillstatus")


@dataclass(frozen=True)
class Evidence:
    """Evidensutkast med uttrycklig förväntad revisions- och generationskontext."""

    evidence_id: str
    kind: str
    author_id: str
    note: str = ""
    assessment_ids: Tuple[str, ...] = ()
    revision_pin: Optional[RevisionPin] = None

    def __post_init__(self) -> None:
        _identifier(self.evidence_id, "evidence_id")
        _identifier(self.author_id, "author_id")
        if self.kind not in ALLOWED_EVIDENCE_KINDS:
            raise InvalidInputError(f"Okänd evidens typ: {self.kind}")
        _text(self.note, "note", allow_empty=True)
        if not isinstance(self.assessment_ids, tuple):
            raise InvalidInputError("assessment_ids måste vara en tupel")
        for assessment_id in self.assessment_ids:
            _identifier(assessment_id, "assessment_id")
        if len(set(self.assessment_ids)) != len(self.assessment_ids):
            raise InvalidInputError("assessment_ids får inte innehålla dubbletter")
        if self.kind != E_CONFLICT and self.assessment_ids:
            raise InvalidInputError(
                "assessment_ids är endast tillåtna för conflict_resolution"
            )
        if self.revision_pin is not None and type(self.revision_pin) is not RevisionPin:
            raise InvalidInputError("revision_pin måste vara ett RevisionPin-objekt")


@dataclass(frozen=True)
class Assessment:
    """Bedomningsutkast. Motorn binder revision och generationskontext."""

    assessment_id: str
    assessor_id: str
    conclusion: str

    def __post_init__(self) -> None:
        _identifier(self.assessment_id, "assessment_id")
        _identifier(self.assessor_id, "assessor_id")
        _text(self.conclusion, "conclusion", max_length=100)


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    kind: str
    author_id: str
    report_id: str
    observation_id: str
    revision: str
    main_epoch: int
    revision_epoch: int
    status_epoch: int
    from_status: str
    to_status: str
    note: str
    assessment_ids: Tuple[str, ...]
    logical_time: int


@dataclass(frozen=True)
class AssessmentRecord:
    assessment_id: str
    assessor_id: str
    conclusion: str
    report_id: str
    observation_id: str
    revision: str
    revision_epoch: int
    status_epoch: int
    logical_time: int


@dataclass(frozen=True)
class HistoryEntry:
    logical_time: int
    report_id: str
    observation_id: str
    from_status: str
    to_status: str
    actor_id: str
    revision: str
    previous_revision: Optional[str]
    revision_epoch: int
    status_epoch: int
    evidence_ids: Tuple[str, ...]
    motivation: str


@dataclass(frozen=True)
class RevisionRecord:
    logical_time: int
    report_id: str
    observation_id: str
    from_revision: str
    to_revision: str
    from_revision_epoch: int
    to_revision_epoch: int
    actor_id: str
    motivation: str


@dataclass(frozen=True)
class ObservationView:
    observation_id: str
    proposer_id: str
    content: str
    original_revision: str
    revision: str
    main_epoch: int
    revision_epoch: int
    status_epoch: int
    status: str
    evidence: Tuple[EvidenceRecord, ...]
    assessments: Tuple[AssessmentRecord, ...]
    history: Tuple[HistoryEntry, ...]
    revision_history: Tuple[RevisionRecord, ...]
    verified_revisions: Tuple[str, ...]
    created_logical_time: int

    @property
    def content_hash(self) -> str:
        return content_hash(self.content)


@dataclass(frozen=True)
class ReportView:
    report_id: str
    title: str
    observations: Tuple[ObservationView, ...]


@dataclass(frozen=True)
class TransitionSpec:
    required_evidence: Tuple[str, ...]
    require_reviewer: bool
    require_owner: bool
    require_current_revision: bool


TRANSITIONS: Dict[Tuple[str, str], TransitionSpec] = {
    (INKOMMEN, UNDER_UTREDNING): TransitionSpec((E_TRIAGE,), True, False, True),
    (INKOMMEN, IDEA_FORKASTAD): TransitionSpec((E_REVIEW, E_OWNER), True, True, True),
    (INKOMMEN, REDAN_LOST): TransitionSpec((E_EXISTING, E_REVIEW, E_OWNER), True, True, True),
    (UNDER_UTREDNING, IDEA_FORKASTAD): TransitionSpec((E_REVIEW, E_OWNER), True, True, True),
    (UNDER_UTREDNING, GODKAND_PLANERAD): TransitionSpec((E_REVIEW, E_OWNER, E_REVISION), True, True, True),
    (UNDER_UTREDNING, REDAN_LOST): TransitionSpec((E_EXISTING, E_REVIEW, E_OWNER), True, True, True),
    (GODKAND_PLANERAD, IMPLEMENTERAS): TransitionSpec((E_OWNER, E_REVISION), False, True, True),
    (GODKAND_PLANERAD, UNDER_UTREDNING): TransitionSpec((E_NEW, E_OWNER), False, True, True),
    (GODKAND_PLANERAD, IDEA_FORKASTAD): TransitionSpec((E_REVIEW, E_OWNER), True, True, True),
    (IMPLEMENTERAS, VERIFIERAT_GENOMFORD): TransitionSpec((E_VERIF, E_REVIEW, E_OWNER), True, True, True),
    (IMPLEMENTERAS, UNDER_UTREDNING): TransitionSpec((E_NEW, E_REVIEW), True, False, True),
    (VERIFIERAT_GENOMFORD, UNDER_UTREDNING): TransitionSpec((E_NEW, E_REVIEW, E_OWNER), True, True, True),
    (REDAN_LOST, UNDER_UTREDNING): TransitionSpec((E_NEW, E_REVIEW, E_OWNER), True, True, True),
    (IDEA_FORKASTAD, UNDER_UTREDNING): TransitionSpec((E_NEW, E_OWNER), False, True, True),
}

# Olösta konflikter blockerar disposition och genomförande, men aldrig utredning
# eller återöppning till Under utredning. Varje sådan övergång kräver dessutom en
# färsk konfliktlösning som är bunden till just den övergången.
CONFLICT_BLOCKING_TARGETS = frozenset({
    GODKAND_PLANERAD,
    IMPLEMENTERAS,
    VERIFIERAT_GENOMFORD,
    IDEA_FORKASTAD,
    REDAN_LOST,
})

# Dessa lägen kan återöppnas direkt på aktuell main via den atomära
# reopen_on_current_revision()-övergången. Tidigare beslut återanvänds inte.
RESUMABLE_ON_MAIN_CHANGE = frozenset({
    VERIFIERAT_GENOMFORD,
    IDEA_FORKASTAD,
    GODKAND_PLANERAD,
    IMPLEMENTERAS,
    REDAN_LOST,
})

STATUS_LABELS = {
    INKOMMEN: "status/inkommen",
    UNDER_UTREDNING: "status/under-utredning",
    IDEA_FORKASTAD: "status/ide-forkastad",
    GODKAND_PLANERAD: "status/godkand-planerad",
    IMPLEMENTERAS: "status/implementeras",
    VERIFIERAT_GENOMFORD: "status/verifierat-genomford",
    REDAN_LOST: "status/redan-lost-utanfor-scope",
}


@dataclass
class _ObservationState:
    observation_id: str
    proposer_id: str
    content: str
    original_revision: str
    revision: str
    created_logical_time: int
    main_epoch: int
    status: str = INKOMMEN
    revision_epoch: int = 0
    status_epoch: int = 0
    evidence: List[EvidenceRecord] = field(default_factory=list)
    assessments: List[AssessmentRecord] = field(default_factory=list)
    history: List[HistoryEntry] = field(default_factory=list)
    revision_history: List[RevisionRecord] = field(default_factory=list)
    evidence_mark: int = 0


@dataclass
class _ReportState:
    report_id: str
    title: str
    observations: Dict[str, _ObservationState] = field(default_factory=dict)


class StatusEngine:
    """Deterministisk in-memory-motor. Verkställer inget externt."""

    def __init__(self, config: FixtureConfig) -> None:
        if type(config) is not FixtureConfig:
            raise InvalidInputError("StatusEngine kräver FixtureConfig")
        self.current_revision = config.current_revision
        self._main_epoch = 0
        self._actors: Dict[str, Actor] = {a.actor_id: a for a in config.actors}
        self._reports: Dict[str, _ReportState] = {}
        self._evidence_ids: set[str] = set()
        self._evidence_fingerprints: set[str] = set()
        self._assessment_ids: set[str] = set()
        self._sequence = 0

    @property
    def logical_time(self) -> int:
        return self._sequence

    @property
    def main_epoch(self) -> int:
        return self._main_epoch

    def register_actor(self, actor: Actor) -> None:
        """Blockerar omregistrering via incoming-API:t."""
        raise ActorRegistrationError(
            "Aktörer kan endast anges i betrodd FixtureConfig och kan inte omregistreras"
        )

    def get_actor(self, actor_id: str) -> Actor:
        _identifier(actor_id, "actor_id")
        try:
            return self._actors[actor_id]
        except KeyError:
            raise UnknownActorError(f"Okänd aktör: {actor_id}")

    def fixture_advance_revision(self, new_revision: str) -> None:
        """Endast betrodd testfixture simulerar att main ändras."""
        _identifier(new_revision, "new_revision")
        if new_revision == self.current_revision:
            raise InvalidInputError("Ny fixture-revision måste skilja sig från aktuell")
        self.current_revision = new_revision
        self._main_epoch += 1

    # -- rapporter och observationer -----------------------------------------

    def create_report(self, report_id: str, title: str) -> ReportView:
        _identifier(report_id, "report_id")
        _text(title, "title", max_length=200)
        if report_id in self._reports:
            raise DuplicateReportError(f"Rapport finns redan: {report_id}")
        self._reports[report_id] = _ReportState(report_id, title)
        return self.get_report(report_id)

    def _report(self, report_id: str) -> _ReportState:
        _identifier(report_id, "report_id")
        try:
            return self._reports[report_id]
        except KeyError:
            raise UnknownReportError(f"Okänd rapport: {report_id}")

    def _state(self, report_id: str, observation_id: str) -> _ObservationState:
        report = self._report(report_id)
        _identifier(observation_id, "observation_id")
        try:
            return report.observations[observation_id]
        except KeyError:
            raise UnknownObservationError(
                f"Okänd observation {observation_id} i rapport {report_id}"
            )

    def add_observation(self, report_id: str, obs: Observation) -> ObservationView:
        report = self._report(report_id)
        if type(obs) is not Observation:
            raise InvalidInputError("Endast rena Observation-utkast accepteras")
        proposer = self.get_actor(obs.proposer_id)
        if proposer.role != ROLE_PROPOSER:
            raise InvalidInputError("Förslagsställaren måste ha rollen proposer")
        revision = obs.revision or self.current_revision
        if revision != self.current_revision:
            raise StaleRevisionError("Ny observation måste registreras på aktuell revision")
        if obs.observation_id in report.observations:
            raise DuplicateObservationError(
                f"Observations-ID finns redan: {obs.observation_id}; originalet ändras inte"
            )
        for existing in report.observations.values():
            if existing.content and content_hash(existing.content) == obs.content_hash:
                raise DuplicateProposalError(
                    f"Dubblett av {existing.observation_id}: samma normaliserade innehåll"
                )
        logical_time = self._sequence + 1
        state = _ObservationState(
            observation_id=obs.observation_id,
            proposer_id=obs.proposer_id,
            content=obs.content,
            original_revision=revision,
            revision=revision,
            created_logical_time=logical_time,
            main_epoch=self._main_epoch,
        )
        report.observations[obs.observation_id] = state
        self._sequence = logical_time
        return self._view(state)

    def _view(self, state: _ObservationState) -> ObservationView:
        verified: List[str] = []
        for entry in state.history:
            if entry.to_status == VERIFIERAT_GENOMFORD and entry.revision not in verified:
                verified.append(entry.revision)
        return ObservationView(
            observation_id=state.observation_id,
            proposer_id=state.proposer_id,
            content=state.content,
            original_revision=state.original_revision,
            revision=state.revision,
            main_epoch=state.main_epoch,
            revision_epoch=state.revision_epoch,
            status_epoch=state.status_epoch,
            status=state.status,
            evidence=tuple(state.evidence),
            assessments=tuple(state.assessments),
            history=tuple(state.history),
            revision_history=tuple(state.revision_history),
            verified_revisions=tuple(verified),
            created_logical_time=state.created_logical_time,
        )

    def get_observation(self, report_id: str, observation_id: str) -> ObservationView:
        return self._view(self._state(report_id, observation_id))

    def get_report(self, report_id: str) -> ReportView:
        report = self._report(report_id)
        views = tuple(
            self._view(report.observations[key]) for key in sorted(report.observations)
        )
        return ReportView(report.report_id, report.title, views)

    @property
    def reports(self) -> Tuple[ReportView, ...]:
        return tuple(self.get_report(key) for key in sorted(self._reports))

    # -- evidens och bedömningar ---------------------------------------------

    def add_fixture_fields(self, report_id: str, observation_id: str, **fields: object) -> None:
        self._state(report_id, observation_id)
        for name, value in fields.items():
            if isinstance(value, bool):
                raise ForgedApprovalError(
                    f"Booleskt fixturefält {name!r} är inte verklig autentisering"
                )
        raise StatusError("Fixturefält utan evidensobjekt accepteras inte")

    def _validate_evidence_role(self, kind: str, author: Actor, state: _ObservationState) -> None:
        if author.actor_id == state.proposer_id and (kind in REVIEW_KINDS or kind == E_CONFLICT):
            raise SelfAttestationError("Förslagsställaren får inte attestera eget förslag")
        if kind in {E_OWNER, E_REVISION, E_CONFLICT} and author.role != ROLE_OWNER:
            raise ForgedApprovalError(f"{kind} måste komma från projektägaren")
        if kind in {E_REVIEW, E_VERIF} and author.role != ROLE_REVIEWER:
            raise ForgedApprovalError(f"{kind} måste komma från oberoende granskare")
        if kind in {E_TRIAGE, E_EXISTING} and author.role not in {ROLE_REVIEWER, ROLE_OWNER}:
            raise ForgedApprovalError(f"{kind} kräver granskare eller ägare")

    @staticmethod
    def _evidence_fingerprint(record: EvidenceRecord) -> str:
        payload = {
            "kind": record.kind,
            "author_id": record.author_id,
            "report_id": record.report_id,
            "observation_id": record.observation_id,
            "revision": record.revision,
            "main_epoch": record.main_epoch,
            "revision_epoch": record.revision_epoch,
            "status_epoch": record.status_epoch,
            "from_status": record.from_status,
            "to_status": record.to_status,
            "note": record.note,
            "assessment_ids": record.assessment_ids,
        }
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def expected_revision_pin(
        self,
        report_id: str,
        observation_id: str,
        target_status: str,
        *,
        for_reopen: bool = False,
    ) -> RevisionPin:
        """Returnerar aktuell förväntad kontext utan att mutera motorn.

        För vanlig evidens är revision och revisionsgeneration observationens,
        medan main_epoch alltid är motorns aktuella auktoritativa generation.
        För återöppning beskrivs i stället den nya målgeneration som paketet
        uttryckligen ska binda till. Fabriksmetoden är endast en läsoperation;
        add_evidence och reopen_on_current_revision kontrollerar pinnen igen.
        """
        state = self._state(report_id, observation_id)
        if target_status not in STATUSES:
            raise ForbiddenTransition(f"Okänd status: {target_status}")
        if type(for_reopen) is not bool:
            raise InvalidInputError("for_reopen måste vara booleskt")
        if for_reopen and target_status != UNDER_UTREDNING:
            raise InvalidInputError("Återöppningspaket måste ha Under utredning som mål")
        return RevisionPin(
            report_id=report_id,
            observation_id=observation_id,
            revision=self.current_revision if for_reopen else state.revision,
            main_epoch=self._main_epoch,
            revision_epoch=(
                state.revision_epoch + 1 if for_reopen else state.revision_epoch
            ),
            status_epoch=state.status_epoch,
            from_status=state.status,
            to_status=target_status,
        )

    def _validate_revision_pin(
        self,
        report_id: str,
        observation_id: str,
        evidence: Evidence,
        target_status: str,
        *,
        for_reopen: bool = False,
    ) -> None:
        if evidence.revision_pin is None:
            raise MissingEvidence(
                "Saknad strukturerad revision_pin för revisionsbundet beslut"
            )
        expected = self.expected_revision_pin(
            report_id, observation_id, target_status, for_reopen=for_reopen
        )
        if evidence.revision_pin != expected:
            raise StaleRevisionError(
                "revision_pin är fördröjd, felbunden eller inaktuell för "
                f"{report_id}/{observation_id}: {evidence.revision_pin} != {expected}"
            )

    def add_evidence(
        self, report_id: str, observation_id: str, evidence: Evidence, target_status: str
    ) -> EvidenceRecord:
        state = self._state(report_id, observation_id)
        if type(evidence) is not Evidence:
            raise InvalidInputError("Endast rena Evidence-utkast accepteras")
        if target_status not in STATUSES:
            raise ForbiddenTransition(f"Okänd status: {target_status}")
        main_changed = state.main_epoch != self._main_epoch
        if state.revision != self.current_revision or (
            main_changed and target_status != UNDER_UTREDNING
        ):
            raise StaleRevisionError(
                "Evidens för disposition kräver aktuell main-generation; "
                "utredning tillåts endast om revisionssträngen fortfarande matchar"
            )
        if TRANSITIONS.get((state.status, target_status)) is None:
            raise ForbiddenTransition(
                f"Otillåten avsedd övergång: {state.status} -> {target_status}"
            )
        if evidence.evidence_id in self._evidence_ids:
            raise DuplicateEvidenceError(f"Evidens-ID återanvänds: {evidence.evidence_id}")
        author = self.get_actor(evidence.author_id)
        self._validate_evidence_role(evidence.kind, author, state)
        self._validate_revision_pin(report_id, observation_id, evidence, target_status)
        if evidence.kind == E_CONFLICT:
            self._validate_conflict_resolution(state, evidence)

        record = EvidenceRecord(
            evidence_id=evidence.evidence_id,
            kind=evidence.kind,
            author_id=evidence.author_id,
            report_id=report_id,
            observation_id=observation_id,
            revision=state.revision,
            main_epoch=self._main_epoch,
            revision_epoch=state.revision_epoch,
            status_epoch=state.status_epoch,
            from_status=state.status,
            to_status=target_status,
            note=evidence.note,
            assessment_ids=evidence.assessment_ids,
            logical_time=self._sequence + 1,
        )
        fingerprint = self._evidence_fingerprint(record)
        if fingerprint in self._evidence_fingerprints:
            raise DuplicateEvidenceError("Samma evidensinnehåll får inte spelas om")
        state.evidence.append(record)
        self._evidence_ids.add(record.evidence_id)
        self._evidence_fingerprints.add(fingerprint)
        self._sequence = record.logical_time
        return record

    def add_assessment(
        self, report_id: str, observation_id: str, assessment: Assessment
    ) -> AssessmentRecord:
        state = self._state(report_id, observation_id)
        if type(assessment) is not Assessment:
            raise InvalidInputError("Endast rena Assessment-utkast accepteras")
        if (
            state.revision != self.current_revision
            or state.main_epoch != self._main_epoch
        ):
            raise StaleRevisionError("Bedömning kan inte registreras på inaktuell main")
        if assessment.assessment_id in self._assessment_ids:
            raise DuplicateAssessmentError(
                f"Bedömnings-ID återanvänds: {assessment.assessment_id}"
            )
        assessor = self.get_actor(assessment.assessor_id)
        if assessor.actor_id == state.proposer_id:
            raise SelfAttestationError("Förslagsställaren får inte bedöma eget förslag")
        if assessor.role not in {ROLE_REVIEWER, ROLE_AI, ROLE_OWNER}:
            raise InvalidInputError("Rollen får inte lämna bedömningar")
        record = AssessmentRecord(
            assessment_id=assessment.assessment_id,
            assessor_id=assessment.assessor_id,
            conclusion=assessment.conclusion,
            report_id=report_id,
            observation_id=observation_id,
            revision=state.revision,
            revision_epoch=state.revision_epoch,
            status_epoch=state.status_epoch,
            logical_time=self._sequence + 1,
        )
        state.assessments.append(record)
        self._assessment_ids.add(record.assessment_id)
        self._sequence = record.logical_time
        return record

    # -- konfliktshantering ---------------------------------------------------

    def _current_assessments(self, state: _ObservationState) -> List[AssessmentRecord]:
        return [
            a for a in state.assessments
            if a.revision == state.revision and a.revision_epoch == state.revision_epoch
        ]

    def _conflict_pairs(
        self, state: _ObservationState
    ) -> List[Tuple[AssessmentRecord, AssessmentRecord]]:
        current = self._current_assessments(state)
        pairs = []
        for index, left in enumerate(current):
            for right in current[index + 1:]:
                if _normalized(left.conclusion) != _normalized(right.conclusion):
                    pairs.append((left, right))
        return pairs

    def _validate_conflict_resolution(
        self, state: _ObservationState, evidence: Evidence
    ) -> None:
        current = self._current_assessments(state)
        by_id = {a.assessment_id: a for a in current}
        if not evidence.assessment_ids:
            raise InvalidInputError("Konfliktlösning måste referera granskade bedömningar")
        unknown = set(evidence.assessment_ids) - set(by_id)
        if unknown:
            raise UnknownAssessmentError(
                f"Konfliktlösningen refererar okända bedömningar: {sorted(unknown)}"
            )
        if set(evidence.assessment_ids) != set(by_id):
            raise ConflictError(
                "Konfliktlösning måste referera exakt samtliga aktuella bedömningar"
            )
        if not self._conflict_pairs(state):
            raise ConflictError("Det finns ingen konflikt att lösa")

    def resolve_conflict(
        self,
        report_id: str,
        observation_id: str,
        actor_id: str,
        note: str = "Ägaren har granskat samtliga refererade bedömningar",
        target_status: str = GODKAND_PLANERAD,
        evidence_id: Optional[str] = None,
        assessment_ids: Optional[Tuple[str, ...]] = None,
        revision_pin: Optional[RevisionPin] = None,
    ) -> EvidenceRecord:
        """Samma kontroller som add_evidence; pinnen fylls aldrig i automatiskt."""
        state = self._state(report_id, observation_id)
        if assessment_ids is None:
            assessment_ids = tuple(a.assessment_id for a in self._current_assessments(state))
        draft = Evidence(
            evidence_id=evidence_id or f"conflict-{observation_id}-{self._sequence + 1}",
            kind=E_CONFLICT,
            author_id=actor_id,
            note=note,
            assessment_ids=assessment_ids,
            revision_pin=revision_pin,
        )
        return self.add_evidence(report_id, observation_id, draft, target_status)

    def _has_unresolved_conflict(self, state: _ObservationState) -> bool:
        resolutions = [
            e for e in state.evidence
            if e.kind == E_CONFLICT
            and e.revision == state.revision
            and e.revision_epoch == state.revision_epoch
        ]
        for left, right in self._conflict_pairs(state):
            resolved = any(
                resolution.logical_time > max(left.logical_time, right.logical_time)
                and left.assessment_id in resolution.assessment_ids
                and right.assessment_id in resolution.assessment_ids
                for resolution in resolutions
            )
            if not resolved:
                return True
        return False

    def has_unresolved_conflict(self, report_id: str, observation_id: str) -> bool:
        return self._has_unresolved_conflict(self._state(report_id, observation_id))

    # -- revision och statusövergångar ---------------------------------------

    def rebase(
        self, report_id: str, observation_id: str, actor_id: str, motivation: str
    ) -> ObservationView:
        state = self._state(report_id, observation_id)
        actor = self.get_actor(actor_id)
        _text(motivation, "motivation")
        if actor.role != ROLE_OWNER:
            raise ForgedApprovalError("Endast projektägaren kan pinna om revision")
        if (
            state.revision == self.current_revision
            and state.main_epoch == self._main_epoch
        ):
            raise InvalidInputError("Observationen har redan aktuell main-generation")

        if state.status not in {INKOMMEN, UNDER_UTREDNING}:
            raise ForbiddenTransition(
                "Om pinnad revision får inte kringgå återöppningskraven; "
                "öppna först uttryckligen med ny evidens, granskning och ägarbeslut"
            )

        old_revision = state.revision
        new_revision_epoch = state.revision_epoch + 1
        new_status_epoch = state.status_epoch + 1
        logical_time = self._sequence + 1
        revision_record = RevisionRecord(
            logical_time=logical_time,
            report_id=report_id,
            observation_id=observation_id,
            from_revision=old_revision,
            to_revision=self.current_revision,
            from_revision_epoch=state.revision_epoch,
            to_revision_epoch=new_revision_epoch,
            actor_id=actor_id,
            motivation=motivation,
        )
        state.revision = self.current_revision
        state.main_epoch = self._main_epoch
        state.revision_epoch = new_revision_epoch
        state.status_epoch = new_status_epoch
        state.evidence_mark = len(state.evidence)
        state.revision_history.append(revision_record)
        self._sequence = logical_time
        return self._view(state)

    def reopen_on_current_revision(
        self,
        report_id: str,
        observation_id: str,
        actor_id: str,
        motivation: str,
        evidence: Tuple[Evidence, ...],
    ) -> ObservationView:
        """Återöppna ett senare livscykelläge direkt på aktuell main, atomärt.

        Kräver exakt ny evidens, oberoende granskning, ägarbeslut och
        revisionspinne. Varje utkast måste redan vara pinnat till den aktuella
        målkontexten med expected_revision_pin(..., for_reopen=True). Motorn
        kontrollerar rapport, observation, revision, samtliga generationer och
        övergång före mutering; den binder inte om ett förberett paket till en
        senare main. Main ändras aldrig och gamla poster accepteras inte.
        Övergången går till Under utredning; gammal verifiering eller plan blir
        därmed inte automatiskt gällande på den nya revisionen.
        """
        _text(motivation, "motivation")
        state = self._state(report_id, observation_id)
        actor = self.get_actor(actor_id)
        if actor.role != ROLE_OWNER:
            raise ForgedApprovalError("Återöppning på aktuell main kräver ägarbeslut")
        if (
            state.revision == self.current_revision
            and state.main_epoch == self._main_epoch
        ):
            raise InvalidInputError(
                "Observationen har redan aktuell main-generation; använd vanlig transition"
            )
        if state.status not in RESUMABLE_ON_MAIN_CHANGE:
            raise ForbiddenTransition(
                f"Direkt återöppning på main stöds inte från {state.status}"
            )
        if type(evidence) is not tuple or not evidence:
            raise InvalidInputError("evidence måste vara en icke-tom tupel av utkast")
        if any(type(draft) is not Evidence for draft in evidence):
            raise InvalidInputError("Endast nya Evidence-utkast accepteras")

        required = {E_NEW, E_REVIEW, E_OWNER, E_REVISION}
        kinds = [draft.kind for draft in evidence]
        missing = sorted(required - set(kinds))
        if missing:
            raise MissingEvidence(
                f"Saknad aktuell revisionsbunden evidens: {missing}"
            )
        if len(evidence) != len(required) or set(kinds) != required:
            raise InvalidInputError(
                "Paketet måste innehålla exakt new_evidence, review_statement, "
                "owner_decision och revision_pin"
            )

        seen_ids: set[str] = set()
        for draft in evidence:
            if draft.evidence_id in self._evidence_ids or draft.evidence_id in seen_ids:
                raise DuplicateEvidenceError(
                    f"Evidens-ID återanvänds: {draft.evidence_id}"
                )
            seen_ids.add(draft.evidence_id)
            author = self.get_actor(draft.author_id)
            self._validate_evidence_role(draft.kind, author, state)
            if draft.kind in {E_OWNER, E_REVISION} and draft.author_id != actor_id:
                raise ForgedApprovalError(
                    "Ägarbeslut och revisionspinkod måste utfärdas av beslutande ägare"
                )
            self._validate_revision_pin(
                report_id,
                observation_id,
                draft,
                UNDER_UTREDNING,
                for_reopen=True,
            )

        old_revision = state.revision
        old_status = state.status
        new_revision_epoch = state.revision_epoch + 1
        new_status_epoch = state.status_epoch + 1
        next_time = self._sequence + 1
        records: List[EvidenceRecord] = []
        batch_fingerprints: set[str] = set()
        for draft in evidence:
            record = EvidenceRecord(
                evidence_id=draft.evidence_id,
                kind=draft.kind,
                author_id=draft.author_id,
                report_id=report_id,
                observation_id=observation_id,
                revision=self.current_revision,
                main_epoch=self._main_epoch,
                revision_epoch=new_revision_epoch,
                status_epoch=state.status_epoch,
                from_status=old_status,
                to_status=UNDER_UTREDNING,
                note=draft.note,
                assessment_ids=draft.assessment_ids,
                logical_time=next_time,
            )
            fingerprint = self._evidence_fingerprint(record)
            if (
                fingerprint in self._evidence_fingerprints
                or fingerprint in batch_fingerprints
            ):
                raise DuplicateEvidenceError("Samma evidensinnehåll får inte spelas om")
            records.append(record)
            batch_fingerprints.add(fingerprint)
            next_time += 1

        revision_record = RevisionRecord(
            logical_time=next_time,
            report_id=report_id,
            observation_id=observation_id,
            from_revision=old_revision,
            to_revision=self.current_revision,
            from_revision_epoch=state.revision_epoch,
            to_revision_epoch=new_revision_epoch,
            actor_id=actor_id,
            motivation=motivation,
        )
        next_time += 1
        history_entry = HistoryEntry(
            logical_time=next_time,
            report_id=report_id,
            observation_id=observation_id,
            from_status=old_status,
            to_status=UNDER_UTREDNING,
            actor_id=actor_id,
            revision=self.current_revision,
            previous_revision=old_revision,
            revision_epoch=new_revision_epoch,
            status_epoch=new_status_epoch,
            evidence_ids=tuple(record.evidence_id for record in records),
            motivation=motivation,
        )

        # All validering är klar. Ingen mutering sker före denna punkt.
        state.evidence.extend(records)
        self._evidence_ids.update(record.evidence_id for record in records)
        self._evidence_fingerprints.update(batch_fingerprints)
        state.revision = self.current_revision
        state.main_epoch = self._main_epoch
        state.revision_epoch = new_revision_epoch
        state.status_epoch = new_status_epoch
        state.status = UNDER_UTREDNING
        state.evidence_mark = len(state.evidence)
        state.revision_history.append(revision_record)
        state.history.append(history_entry)
        self._sequence = history_entry.logical_time
        return self._view(state)

    def transition(
        self,
        report_id: str,
        observation_id: str,
        target_status: str,
        actor_id: str,
        motivation: str,
    ) -> str:
        _text(motivation, "motivation")
        state = self._state(report_id, observation_id)
        actor = self.get_actor(actor_id)
        if target_status not in STATUSES:
            raise ForbiddenTransition(f"Okänd status: {target_status}")
        spec = TRANSITIONS.get((state.status, target_status))
        if spec is None:
            raise ForbiddenTransition(
                f"Otillåten övergång: {state.status} -> {target_status}"
            )
        if actor.actor_id == state.proposer_id:
            raise SelfAttestationError(
                "Förslagsställaren får inte utföra statusövergångar på eget förslag"
            )
        if spec.require_owner and actor.role != ROLE_OWNER:
            raise ForgedApprovalError("Övergången kräver projektägarens beslut")
        if spec.require_reviewer and actor.role not in {ROLE_REVIEWER, ROLE_OWNER}:
            raise ForgedApprovalError("Övergången kräver oberoende granskare")
        main_changed = state.main_epoch != self._main_epoch
        if spec.require_current_revision and (
            state.revision != self.current_revision
            or (main_changed and target_status != UNDER_UTREDNING)
        ):
            raise StaleRevisionError(
                f"Inaktuell main: observation {state.revision}/{state.main_epoch}, "
                f"motor {self.current_revision}/{self._main_epoch}"
            )

        fresh = state.evidence[state.evidence_mark:]
        matching = [
            e for e in fresh
            if e.report_id == report_id
            and e.observation_id == observation_id
            and e.revision == state.revision
            and e.main_epoch == self._main_epoch
            and e.revision_epoch == state.revision_epoch
            and e.status_epoch == state.status_epoch
            and e.from_status == state.status
            and e.to_status == target_status
        ]
        have = {e.kind for e in matching}
        missing = [kind for kind in spec.required_evidence if kind not in have]
        if missing:
            raise MissingEvidence(f"Saknad färsk evidens för övergången: {missing}")
        if target_status in CONFLICT_BLOCKING_TARGETS:
            if self._has_unresolved_conflict(state):
                raise ConflictError(
                    f"Olöst konfliktläge blockerar övergången till {target_status}"
                )
            if self._conflict_pairs(state) and E_CONFLICT not in have:
                raise MissingEvidence(
                    "En färsk konfliktlösning för just denna övergång krävs: "
                    f"{state.status} -> {target_status}"
                )

        new_status_epoch = state.status_epoch + 1
        entry = HistoryEntry(
            logical_time=self._sequence + 1,
            report_id=report_id,
            observation_id=observation_id,
            from_status=state.status,
            to_status=target_status,
            actor_id=actor_id,
            revision=state.revision,
            previous_revision=None,
            revision_epoch=state.revision_epoch,
            status_epoch=new_status_epoch,
            evidence_ids=tuple(e.evidence_id for e in matching),
            motivation=motivation,
        )
        state.status = target_status
        state.status_epoch = new_status_epoch
        state.evidence_mark = len(state.evidence)
        state.history.append(entry)
        self._sequence = entry.logical_time
        return target_status

    # -- härledd läsvy --------------------------------------------------------

    def inbox_view(self, report_id: str) -> dict:
        """Härledd läsvy med explicit revisionsfärskhet och verifieringsprojektion."""
        report = self._report(report_id)
        current_revision = self.current_revision
        rows = []
        for key in sorted(report.observations):
            state = report.observations[key]
            view = self._view(state)
            unresolved = self._has_unresolved_conflict(state)
            freshness = (
                "current"
                if state.revision == current_revision
                and state.main_epoch == self._main_epoch
                else "stale"
            )
            if state.status == VERIFIERAT_GENOMFORD:
                if freshness == "stale":
                    verification_projection = "historical_only"
                elif unresolved:
                    verification_projection = "contested"
                else:
                    verification_projection = "current"
            elif view.verified_revisions:
                verification_projection = "historical_only"
            else:
                verification_projection = "none"
            historical_verified = tuple(
                revision
                for revision in view.verified_revisions
                if not (
                    verification_projection == "current"
                    and revision == state.revision
                )
            )
            rows.append({
                "observation_id": key,
                "status": state.status,
                "label": STATUS_LABELS[state.status],
                "revision": state.revision,
                "current_revision": current_revision,
                "main_epoch": state.main_epoch,
                "current_main_epoch": self._main_epoch,
                "freshness": freshness,
                "original_revision": state.original_revision,
                "revision_epoch": state.revision_epoch,
                "status_epoch": state.status_epoch,
                "evidence_count": len(state.evidence),
                "unresolved_conflict": unresolved,
                "verified_revisions": view.verified_revisions,
                "historical_verified_revisions": historical_verified,
                "currently_verified": verification_projection == "current",
                "verification_projection": verification_projection,
                "disposition_key": f"{report_id}/{key}",
            })
        return {
            "report_id": report.report_id,
            "title": report.title,
            "current_revision": current_revision,
            "current_main_epoch": self._main_epoch,
            "authoritative_source": "github_issue",
            "derived_read_view": True,
            "rows": rows,
        }


# ---------------------------------------------------------------------------
# Tester: 38 behållna R2-fall + 20 R3-fall + 9 nya R4-regressionstester
# ---------------------------------------------------------------------------


class StatusEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.actors = (
            Actor("ai-1", ROLE_PROPOSER),
            Actor("rev-1", ROLE_REVIEWER),
            Actor("robert", ROLE_OWNER),
            Actor("ai-2", ROLE_AI),
        )
        self.engine = StatusEngine(FixtureConfig("revA", self.actors))
        self.engine.create_report("R1", "Syntetisk rapport")
        self._evidence_counter = 0

    def add_obs(
        self, oid: str = "O1", content: str = "Förbättring A", report_id: str = "R1"
    ) -> ObservationView:
        return self.engine.add_observation(
            report_id, Observation(oid, "ai-1", None, content)
        )

    def add_ev(
        self,
        oid: str,
        kind: str,
        author: str,
        target: str,
        note: str = "",
        report_id: str = "R1",
        evidence_id: Optional[str] = None,
        assessment_ids: Tuple[str, ...] = (),
    ) -> EvidenceRecord:
        self._evidence_counter += 1
        pin = self.engine.expected_revision_pin(report_id, oid, target)
        return self.engine.add_evidence(
            report_id,
            oid,
            Evidence(
                evidence_id or f"ev-{self._evidence_counter}",
                kind,
                author,
                note,
                assessment_ids,
                revision_pin=pin,
            ),
            target,
        )

    def go(
        self,
        oid: str,
        target: str,
        actor: str = "robert",
        motivation: str = "Syntetisk testövergång",
        report_id: str = "R1",
    ) -> str:
        return self.engine.transition(report_id, oid, target, actor, motivation)

    def drive_to_under_utredning(self, oid: str = "O1", content: str = "Förbättring A") -> None:
        self.add_obs(oid, content)
        self.add_ev(oid, E_TRIAGE, "rev-1", UNDER_UTREDNING, "Triage")
        self.go(oid, UNDER_UTREDNING, "rev-1", "Triage klar")

    def current_status(self, oid: str) -> Optional[str]:
        try:
            return self.engine.get_observation("R1", oid).status
        except UnknownObservationError:
            return None

    def engine_snapshot(self) -> Tuple[object, ...]:
        """Oberoende ögonblicksbild för atomära avvisningstest."""
        return (
            self.engine.reports,
            self.engine.inbox_view("R1"),
            self.engine.logical_time,
            self.engine.current_revision,
            self.engine.main_epoch,
            tuple(sorted(self.engine._evidence_ids)),
            tuple(sorted(self.engine._evidence_fingerprints)),
            tuple(sorted(self.engine._assessment_ids)),
        )

    def drive_to_godkand(self, oid: str = "O1") -> None:
        status = self.current_status(oid)
        if status is None:
            self.drive_to_under_utredning(oid)
        elif status == INKOMMEN:
            self.add_ev(oid, E_TRIAGE, "rev-1", UNDER_UTREDNING, "Triage")
            self.go(oid, UNDER_UTREDNING, "rev-1", "Triage klar")
        elif status != UNDER_UTREDNING:
            raise StatusError(f"Testhjälpen kan inte nå Godkänd/planerad från {status}")
        self.add_ev(oid, E_REVIEW, "rev-1", GODKAND_PLANERAD, "Granskning")
        self.add_ev(oid, E_OWNER, "robert", GODKAND_PLANERAD, "Godkänn")
        self.add_ev(oid, E_REVISION, "robert", GODKAND_PLANERAD, "Pinkod")
        self.go(oid, GODKAND_PLANERAD, "robert", "Godkänd och planerad")

    def drive_to_implementeras(self, oid: str = "O1") -> None:
        status = self.current_status(oid)
        if status in {None, INKOMMEN, UNDER_UTREDNING}:
            self.drive_to_godkand(oid)
        elif status != GODKAND_PLANERAD:
            raise StatusError(f"Testhjälpen kan inte nå Implementeras från {status}")
        self.add_ev(oid, E_OWNER, "robert", IMPLEMENTERAS, "Starta")
        self.add_ev(oid, E_REVISION, "robert", IMPLEMENTERAS, "Startrevision")
        self.go(oid, IMPLEMENTERAS, "robert", "Implementation startar")

    def drive_to_verified(self, oid: str = "O1") -> None:
        if self.current_status(oid) != IMPLEMENTERAS:
            self.drive_to_implementeras(oid)
        self.add_ev(oid, E_VERIF, "rev-1", VERIFIERAT_GENOMFORD, "Verifierad")
        self.add_ev(oid, E_REVIEW, "rev-1", VERIFIERAT_GENOMFORD, "Slutgranskning")
        self.add_ev(oid, E_OWNER, "robert", VERIFIERAT_GENOMFORD, "Avsluta")
        self.go(oid, VERIFIERAT_GENOMFORD, "robert", "Verifierat avslut")

    def reopen_evidence(
        self,
        prefix: str = "resume",
        review_author: str = "rev-1",
        owner_author: str = "robert",
        include_review: bool = True,
        include_new: bool = True,
        oid: str = "O1",
        report_id: str = "R1",
        revision_pin: Optional[RevisionPin] = None,
    ) -> Tuple[Evidence, ...]:
        # Testhjälpen pinnar vid förberedelsen, aldrig inne i motorn.
        pin = revision_pin or self.engine.expected_revision_pin(
            report_id, oid, UNDER_UTREDNING, for_reopen=True
        )
        drafts: List[Evidence] = []
        if include_new:
            drafts.append(Evidence(
                f"{prefix}-new", E_NEW, "rev-1", "Ny evidens på aktuell main",
                revision_pin=pin,
            ))
        if include_review:
            drafts.append(Evidence(
                f"{prefix}-review", E_REVIEW, review_author,
                "Oberoende granskning av aktuell main", revision_pin=pin,
            ))
        drafts.append(Evidence(
            f"{prefix}-owner", E_OWNER, owner_author, "Uttryckligt ägarbeslut",
            revision_pin=pin,
        ))
        drafts.append(Evidence(
            f"{prefix}-pin", E_REVISION, owner_author, "Aktuell main pinnad",
            revision_pin=pin,
        ))
        return tuple(drafts)

    def reopen_current(
        self,
        oid: str = "O1",
        actor: str = "robert",
        evidence: Optional[Tuple[Evidence, ...]] = None,
        motivation: str = "Uttrycklig återöppning på aktuell main",
        prefix: str = "resume",
    ) -> ObservationView:
        if evidence is None:
            evidence = self.reopen_evidence(prefix, oid=oid)
        return self.engine.reopen_on_current_revision(
            "R1", oid, actor, motivation, evidence
        )

    def resolve(
        self,
        report_id: str,
        observation_id: str,
        actor_id: str,
        note: str = "Ägaren har granskat samtliga refererade bedömningar",
        target_status: str = GODKAND_PLANERAD,
        evidence_id: Optional[str] = None,
        assessment_ids: Optional[Tuple[str, ...]] = None,
    ) -> EvidenceRecord:
        pin = self.engine.expected_revision_pin(
            report_id, observation_id, target_status
        )
        return self.engine.resolve_conflict(
            report_id,
            observation_id,
            actor_id,
            note,
            target_status,
            evidence_id,
            assessment_ids,
            revision_pin=pin,
        )

    def drive_to_disposition(self, oid: str, target: str) -> None:
        if target not in {IDEA_FORKASTAD, REDAN_LOST}:
            raise InvalidInputError("Testhjälpen stödjer endast två dispositioner")
        self.add_obs(oid, f"Text för {oid}")
        if target == REDAN_LOST:
            self.add_ev(oid, E_EXISTING, "rev-1", target, "Befintlig lösning")
        self.add_ev(oid, E_REVIEW, "rev-1", target, "Granskning")
        self.add_ev(oid, E_OWNER, "robert", target, "Disposition")
        self.go(oid, target, "robert", "Disposition beslutad")

    # -- Ursprungliga 20 tester, med samma sakliga krav ----------------------

    def test_01_inkommen_till_under_utredning(self) -> None:
        self.drive_to_under_utredning()
        self.assertEqual(self.engine.get_observation("R1", "O1").status, UNDER_UTREDNING)

    def test_02_direkthopp_till_verifierat_forbjuds(self) -> None:
        self.add_obs()
        with self.assertRaises(ForbiddenTransition):
            self.go("O1", VERIFIERAT_GENOMFORD, "rev-1")

    def test_03_sjalvattest_nekad_vid_overgang(self) -> None:
        self.add_obs()
        self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING)
        with self.assertRaises(SelfAttestationError):
            self.go("O1", UNDER_UTREDNING, "ai-1")

    def test_04_sjalvattest_nekad_vid_evidens(self) -> None:
        self.add_obs()
        with self.assertRaises(SelfAttestationError):
            self.add_ev("O1", E_OWNER, "ai-1", IDEA_FORKASTAD)

    def test_05_otillracklig_evidens_blockerar_godkannande(self) -> None:
        self.drive_to_under_utredning()
        self.add_ev("O1", E_REVIEW, "rev-1", GODKAND_PLANERAD)
        with self.assertRaises(MissingEvidence):
            self.go("O1", GODKAND_PLANERAD)

    def test_06_forfalskat_godkannande_booleskt_falt(self) -> None:
        self.add_obs()
        with self.assertRaises(ForgedApprovalError):
            self.engine.add_fixture_fields("R1", "O1", approved=True)

    def test_07_forfalskat_godkannande_fel_roll(self) -> None:
        self.add_obs()
        with self.assertRaises(ForgedApprovalError):
            self.add_ev("O1", E_OWNER, "rev-1", IDEA_FORKASTAD)

    def test_08_dubblett_forslag_avvisas(self) -> None:
        self.add_obs("O1", "Förbättring A")
        with self.assertRaises(DuplicateProposalError):
            self.add_obs("O2", "förbättring   a")
        self.assertEqual(len(self.engine.get_report("R1").observations), 1)

    def test_09_felaktig_stangning_enbart_merge_och_ci(self) -> None:
        self.drive_to_implementeras()
        self.add_ev("O1", "merge_commit", "rev-1", VERIFIERAT_GENOMFORD, "Merge")
        self.add_ev("O1", "ci_success", "rev-1", VERIFIERAT_GENOMFORD, "CI")
        self.add_ev("O1", E_REVIEW, "rev-1", VERIFIERAT_GENOMFORD, "Granskning")
        self.add_ev("O1", E_OWNER, "robert", VERIFIERAT_GENOMFORD, "Avslut")
        with self.assertRaises(MissingEvidence) as ctx:
            self.go("O1", VERIFIERAT_GENOMFORD)
        self.assertIn(E_VERIF, str(ctx.exception))

    def test_10_korrekt_verifiering_med_oberoende_granskare(self) -> None:
        self.drive_to_verified()
        self.assertEqual(
            self.engine.get_observation("R1", "O1").status, VERIFIERAT_GENOMFORD
        )

    def test_11_ateroppning_vid_ny_evidens(self) -> None:
        self.drive_to_verified()
        self.add_ev("O1", E_NEW, "rev-1", UNDER_UTREDNING, "Ny evidens")
        self.add_ev(oid="O1", kind=E_REVIEW, author="rev-1", target=UNDER_UTREDNING, note="Ny granskning")
        self.add_ev("O1", E_OWNER, "robert", UNDER_UTREDNING, "Öppna igen")
        self.go("O1", UNDER_UTREDNING, "robert", "Återöppning")
        self.assertEqual(self.engine.get_observation("R1", "O1").status, UNDER_UTREDNING)

    def test_12_ateroppning_utan_agarbeslut_nekad(self) -> None:
        self.drive_to_verified()
        self.add_ev("O1", E_NEW, "rev-1", UNDER_UTREDNING, "Ny evidens")
        self.add_ev("O1", E_REVIEW, "rev-1", UNDER_UTREDNING, "Ny granskning")
        with self.assertRaises(MissingEvidence):
            self.go("O1", UNDER_UTREDNING)

    def test_13_inaktuell_revision_blockerar(self) -> None:
        self.add_obs()
        self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING)
        self.engine.fixture_advance_revision("revB")
        with self.assertRaises(StaleRevisionError):
            self.go("O1", UNDER_UTREDNING, "rev-1")

    def test_14_rebase_kraver_ny_evidens(self) -> None:
        self.add_obs()
        self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "Gammal triage")
        self.engine.fixture_advance_revision("revB")
        self.engine.rebase("R1", "O1", "robert", "Pinkod om till revB")
        with self.assertRaises(MissingEvidence):
            self.go("O1", UNDER_UTREDNING, "rev-1")
        self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "Ny triage")
        self.go("O1", UNDER_UTREDNING, "rev-1", "Ny triage klar")
        view = self.engine.get_observation("R1", "O1")
        self.assertEqual(view.status, UNDER_UTREDNING)
        self.assertEqual(view.revision, "revB")

    def test_15_flera_observationer_olika_dispositioner(self) -> None:
        self.drive_to_under_utredning("O1", "Förbättring A")
        self.add_obs("O2", "Förbättring B")
        self.add_ev("O2", E_REVIEW, "rev-1", IDEA_FORKASTAD, "Granskning")
        self.add_ev("O2", E_OWNER, "robert", IDEA_FORKASTAD, "Förkasta")
        self.go("O2", IDEA_FORKASTAD, "robert", "Idén förkastas")
        self.add_obs("O3", "Förbättring C")
        view = self.engine.inbox_view("R1")
        statuses = {row["observation_id"]: row["status"] for row in view["rows"]}
        self.assertEqual(statuses["O1"], UNDER_UTREDNING)
        self.assertEqual(statuses["O2"], IDEA_FORKASTAD)
        self.assertEqual(statuses["O3"], INKOMMEN)
        labels = {row["observation_id"]: row["label"] for row in view["rows"]}
        self.assertEqual(labels["O2"], "status/ide-forkastad")

    def test_16_motstridiga_bedomningar_blockerar(self) -> None:
        self.drive_to_under_utredning()
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-2", "rev-1", "avråder"))
        self.add_ev("O1", E_REVIEW, "rev-1", GODKAND_PLANERAD, "Granskning")
        self.add_ev("O1", E_OWNER, "robert", GODKAND_PLANERAD, "Godkänn")
        self.add_ev("O1", E_REVISION, "robert", GODKAND_PLANERAD, "Revision")
        with self.assertRaises(ConflictError):
            self.go("O1", GODKAND_PLANERAD)
        self.resolve("R1", "O1", "robert", "Ägaren väljer spår B", evidence_id="conflict-1")
        self.go("O1", GODKAND_PLANERAD, "robert", "Konflikt löst")

    def test_17_konfliktlosning_kraver_agare(self) -> None:
        self.drive_to_under_utredning()
        with self.assertRaises(ForgedApprovalError):
            self.resolve("R1", "O1", "ai-2")

    def test_18_redan_lost_kraver_full_evidens(self) -> None:
        self.add_obs()
        self.add_ev("O1", E_EXISTING, "rev-1", REDAN_LOST, "Befintlig lösning")
        with self.assertRaises(MissingEvidence):
            self.go("O1", REDAN_LOST)
        self.add_ev("O1", E_REVIEW, "rev-1", REDAN_LOST, "Granskning")
        self.add_ev("O1", E_OWNER, "robert", REDAN_LOST, "Bekräfta")
        self.go("O1", REDAN_LOST, "robert", "Redan löst")
        self.assertEqual(self.engine.get_observation("R1", "O1").status, REDAN_LOST)

    def test_19_forkastande_kraver_agare(self) -> None:
        self.add_obs()
        self.add_ev("O1", E_REVIEW, "rev-1", IDEA_FORKASTAD, "Granskning")
        self.add_ev("O1", E_OWNER, "robert", IDEA_FORKASTAD, "Förkasta")
        with self.assertRaises(ForgedApprovalError):
            self.go("O1", IDEA_FORKASTAD, "rev-1")

    def test_20_bakaatgang_forbjuden(self) -> None:
        self.drive_to_implementeras()
        with self.assertRaises(ForbiddenTransition):
            self.go("O1", GODKAND_PLANERAD)

    # -- Nya regressionstester ------------------------------------------------

    def test_21_ny_observation_kan_inte_ha_slutstatus_eller_historik(self) -> None:
        with self.assertRaises(TypeError):
            Observation("O1", "ai-1", None, "Innehåll", status=VERIFIERAT_GENOMFORD)  # type: ignore
        with self.assertRaises(TypeError):
            Observation("O1", "ai-1", None, "Innehåll", evidence=())  # type: ignore
        with self.assertRaises(InvalidInputError):
            self.engine.add_observation("R1", object())  # type: ignore
        view = self.add_obs()
        self.assertEqual(view.status, INKOMMEN)
        self.assertEqual(view.evidence, ())
        self.assertEqual(view.history, ())

    def test_22_observations_id_kan_inte_skrivas_over(self) -> None:
        original = self.add_obs("O1", "Originaltext")
        with self.assertRaises(DuplicateObservationError):
            self.add_obs("O1", "Ändrad text")
        with self.assertRaises(DuplicateObservationError):
            self.add_obs("O1", "Originaltext")
        current = self.engine.get_observation("R1", "O1")
        self.assertEqual(current, original)
        self.assertEqual(current.content, "Originaltext")
        self.assertEqual(current.original_revision, "revA")

    def test_23_aktorer_kan_inte_omregistreras(self) -> None:
        with self.assertRaises(ActorRegistrationError):
            self.engine.register_actor(Actor("robert", ROLE_PROPOSER))
        self.assertEqual(self.engine.get_actor("robert").role, ROLE_OWNER)
        with self.assertRaises(InvalidInputError):
            FixtureConfig("revA", (Actor("x", ROLE_OWNER), Actor("x", ROLE_REVIEWER)))
        with self.assertRaises(UnknownActorError):
            self.engine.add_observation("R1", Observation("O1", "mallory", None, "Text"))

    def test_24_generisk_konfliktlosning_kraver_agare(self) -> None:
        self.drive_to_under_utredning()
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-2", "rev-1", "avråder"))
        before = self.engine.get_observation("R1", "O1")
        pin = self.engine.expected_revision_pin("R1", "O1", GODKAND_PLANERAD)
        draft = Evidence(
            "evil-conflict", E_CONFLICT, "ai-2", "Försök",
            ("asm-1", "asm-2"), revision_pin=pin,
        )
        with self.assertRaises(ForgedApprovalError):
            self.engine.add_evidence("R1", "O1", draft, GODKAND_PLANERAD)
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)
        self.assertTrue(self.engine.has_unresolved_conflict("R1", "O1"))

    def test_25_konfliktlosning_maste_bindas_till_granskade_bedomningar(self) -> None:
        self.drive_to_under_utredning()
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-2", "rev-1", "avråder"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-3", "robert", "förordar"))
        before = self.engine.get_observation("R1", "O1")
        with self.assertRaises(ConflictError):
            self.resolve(
                "R1", "O1", "robert", assessment_ids=("asm-1", "asm-2")
            )
        with self.assertRaises(UnknownAssessmentError):
            self.resolve(
                "R1", "O1", "robert", assessment_ids=("asm-1", "asm-2", "saknas")
            )
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)

    def test_26_ny_motstridig_bedomning_aktiverar_konflikt_igen(self) -> None:
        self.drive_to_under_utredning()
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-2", "rev-1", "avråder"))
        self.resolve("R1", "O1", "robert", "Första lösningen", evidence_id="conflict-1")
        self.assertFalse(self.engine.has_unresolved_conflict("R1", "O1"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-3", "rev-1", "förordar"))
        self.assertTrue(self.engine.has_unresolved_conflict("R1", "O1"))
        self.add_ev("O1", E_REVIEW, "rev-1", GODKAND_PLANERAD, "Granskning")
        self.add_ev("O1", E_OWNER, "robert", GODKAND_PLANERAD, "Godkänn")
        self.add_ev("O1", E_REVISION, "robert", GODKAND_PLANERAD, "Revision")
        with self.assertRaises(ConflictError):
            self.go("O1", GODKAND_PLANERAD)
        self.resolve("R1", "O1", "robert", "Andra lösningen", evidence_id="conflict-2")
        self.go("O1", GODKAND_PLANERAD, "robert", "Ny konflikt löst")

    def test_27_evidens_id_och_innehall_kan_inte_ateranvandas(self) -> None:
        self.add_obs()
        self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "Original", evidence_id="shared-id")
        before = self.engine.get_observation("R1", "O1")
        with self.assertRaises(DuplicateEvidenceError):
            self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "Ändrad", evidence_id="shared-id")
        with self.assertRaises(DuplicateEvidenceError):
            self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "Original", evidence_id="nytt-id")
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)

    def test_28_godkannande_binds_till_observation_och_overgang(self) -> None:
        self.drive_to_under_utredning("O1", "Förbättring A")
        self.drive_to_under_utredning("O2", "Förbättring B")
        self.add_ev("O1", E_OWNER, "robert", IDEA_FORKASTAD, "Fel övergång")
        self.add_ev("O1", E_REVIEW, "rev-1", GODKAND_PLANERAD, "Granskning")
        self.add_ev("O1", E_REVISION, "robert", GODKAND_PLANERAD, "Revision")
        with self.assertRaises(MissingEvidence):
            self.go("O1", GODKAND_PLANERAD)
        self.add_ev("O2", E_REVIEW, "rev-1", GODKAND_PLANERAD, "Granskning B")
        self.add_ev("O2", E_REVISION, "robert", GODKAND_PLANERAD, "Revision B")
        with self.assertRaises(MissingEvidence):
            self.go("O2", GODKAND_PLANERAD)
        self.add_ev("O1", E_OWNER, "robert", GODKAND_PLANERAD, "Rätt övergång")
        self.add_ev("O2", E_OWNER, "robert", GODKAND_PLANERAD, "Rätt observation")
        self.go("O1", GODKAND_PLANERAD, "robert", "O1 godkänd")
        self.go("O2", GODKAND_PLANERAD, "robert", "O2 godkänd")

    def test_29_avvisning_lamnar_tillstand_och_klocka_oforandrade(self) -> None:
        self.drive_to_under_utredning()
        before = self.engine.get_observation("R1", "O1")
        before_inbox = self.engine.inbox_view("R1")
        before_time = self.engine.logical_time
        with self.assertRaises(MissingEvidence):
            self.go("O1", GODKAND_PLANERAD)
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)
        self.assertEqual(self.engine.inbox_view("R1"), before_inbox)
        self.assertEqual(self.engine.logical_time, before_time)

    def test_30_rapportavgransning_och_globala_evidens_id(self) -> None:
        self.engine.create_report("R2", "Annan rapport")
        self.add_obs("O1", "Samma text", "R1")
        self.add_obs("O1", "Samma text", "R2")
        record = self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "R1", "R1", "global-id")
        with self.assertRaises(InvalidInputError):
            self.engine.add_evidence("R2", "O1", record, UNDER_UTREDNING)  # type: ignore
        with self.assertRaises(DuplicateEvidenceError):
            self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "R2", "R2", "global-id")
        with self.assertRaises(MissingEvidence):
            self.go("O1", UNDER_UTREDNING, "rev-1", report_id="R2")
        self.assertEqual(self.engine.get_observation("R1", "O1").status, INKOMMEN)
        self.assertEqual(self.engine.get_observation("R2", "O1").status, INKOMMEN)
        self.go("O1", UNDER_UTREDNING, "rev-1", report_id="R1")
        self.assertEqual(self.engine.get_observation("R2", "O1").status, INKOMMEN)
        self.assertEqual(self.engine.inbox_view("R2")["report_id"], "R2")

    def test_31_felaktigt_formaterade_indata_avvisas_utan_mutation(self) -> None:
        self.add_obs()
        before = self.engine.get_report("R1")
        before_time = self.engine.logical_time
        with self.assertRaises(InvalidInputError):
            Observation("", "ai-1", None, "Text")
        with self.assertRaises(InvalidInputError):
            Observation("O2", "ai-1", None, "")
        with self.assertRaises(InvalidInputError):
            self.engine.create_report("R2", "")
        with self.assertRaises(InvalidInputError):
            self.engine.add_evidence("R1", "O1", object(), UNDER_UTREDNING)  # type: ignore
        with self.assertRaises(InvalidInputError):
            self.go("O1", UNDER_UTREDNING, "rev-1", "")
        with self.assertRaises(ForbiddenTransition):
            self.go("O1", "Klart", "rev-1")
        self.assertEqual(self.engine.get_report("R1"), before)
        self.assertEqual(self.engine.logical_time, before_time)

    def test_32_verifiering_overfors_inte_till_ny_revision(self) -> None:
        self.drive_to_verified()
        self.engine.fixture_advance_revision("revB")
        before = self.engine.get_observation("R1", "O1")
        with self.assertRaises(ForbiddenTransition):
            self.engine.rebase("R1", "O1", "robert", "Försök att kringgå återöppning")
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)
        self.assertEqual(before.status, VERIFIERAT_GENOMFORD)
        self.assertEqual(before.revision, "revA")
        self.assertEqual(before.verified_revisions, ("revA",))

        # Återöppning måste först ske uttryckligen med färsk evidens på revA.
        self.engine.fixture_advance_revision("revA")
        self.add_ev("O1", E_NEW, "rev-1", UNDER_UTREDNING, "Ny evidens")
        self.add_ev("O1", E_REVIEW, "rev-1", UNDER_UTREDNING, "Ny granskning")
        self.add_ev("O1", E_OWNER, "robert", UNDER_UTREDNING, "Öppna igen")
        self.go("O1", UNDER_UTREDNING, "robert", "Uttrycklig återöppning")
        self.engine.fixture_advance_revision("revB")
        view = self.engine.rebase("R1", "O1", "robert", "Pinkod om efter återöppning")
        self.assertEqual(view.status, UNDER_UTREDNING)
        self.assertEqual(view.revision, "revB")
        self.assertEqual(view.verified_revisions, ("revA",))
        self.assertEqual(view.revision_history[-1].from_revision, "revA")
        self.assertEqual(view.revision_history[-1].to_revision, "revB")
        with self.assertRaises(MissingEvidence):
            self.go("O1", GODKAND_PLANERAD)

    def test_33_historik_ar_append_only_och_deterministisk(self) -> None:
        def scenario() -> Tuple[HistoryEntry, ...]:
            engine = StatusEngine(FixtureConfig("revA", self.actors))
            engine.create_report("R1", "Syntetisk rapport")
            engine.add_observation("R1", Observation("O1", "ai-1", None, "Text"))
            pin = engine.expected_revision_pin("R1", "O1", UNDER_UTREDNING)
            engine.add_evidence(
                "R1", "O1",
                Evidence(
                    "ev-triage", E_TRIAGE, "rev-1", "Triage", revision_pin=pin
                ),
                UNDER_UTREDNING,
            )
            engine.transition("R1", "O1", UNDER_UTREDNING, "rev-1", "Triage klar")
            return engine.get_observation("R1", "O1").history

        first = scenario()
        second = scenario()
        self.assertEqual(first, second)
        self.assertEqual(len(first), 1)
        entry = first[0]
        self.assertEqual(entry.from_status, INKOMMEN)
        self.assertEqual(entry.to_status, UNDER_UTREDNING)
        self.assertEqual(entry.actor_id, "rev-1")
        self.assertEqual(entry.evidence_ids, ("ev-triage",))
        self.assertEqual(entry.motivation, "Triage klar")
        self.assertGreater(entry.logical_time, 0)
        with self.assertRaises(FrozenInstanceError):
            entry.motivation = "Ändrad"  # type: ignore

    def test_34_revisionstur_och_retur_ateranvander_inte_gammal_evidens(self) -> None:
        self.add_obs()
        self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "Gammal")
        self.engine.fixture_advance_revision("revB")
        self.engine.rebase("R1", "O1", "robert", "Till revB")
        self.engine.fixture_advance_revision("revA")
        self.engine.rebase("R1", "O1", "robert", "Tillbaka till revA")
        with self.assertRaises(MissingEvidence):
            self.go("O1", UNDER_UTREDNING, "rev-1")
        self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "Helt ny")
        self.go("O1", UNDER_UTREDNING, "rev-1", "Ny evidens efter tur och retur")

    def test_35_gamla_godkannanden_ateranvands_inte_efter_ateroppning(self) -> None:
        self.drive_to_godkand()
        self.add_ev("O1", E_NEW, "rev-1", UNDER_UTREDNING, "Ny evidens")
        self.add_ev("O1", E_OWNER, "robert", UNDER_UTREDNING, "Öppna igen")
        self.go("O1", UNDER_UTREDNING, "robert", "Återöppnad")
        with self.assertRaises(MissingEvidence):
            self.go("O1", GODKAND_PLANERAD)
        self.add_ev("O1", E_REVIEW, "rev-1", GODKAND_PLANERAD, "Ny granskning")
        self.add_ev("O1", E_OWNER, "robert", GODKAND_PLANERAD, "Nytt beslut")
        self.add_ev("O1", E_REVISION, "robert", GODKAND_PLANERAD, "Ny pinkod")
        self.go("O1", GODKAND_PLANERAD, "robert", "Nytt godkännande")

    def test_36_bedomnings_id_och_sjalvbedomning_blockeras(self) -> None:
        self.drive_to_under_utredning()
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        before = self.engine.get_observation("R1", "O1")
        with self.assertRaises(DuplicateAssessmentError):
            self.engine.add_assessment("R1", "O1", Assessment("asm-1", "rev-1", "avråder"))
        with self.assertRaises(SelfAttestationError):
            self.engine.add_assessment("R1", "O1", Assessment("asm-2", "ai-1", "förordar"))
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)

    def test_37_inkorg_ar_harledd_och_forandring_av_svaret_paverkar_inte_motor(self) -> None:
        self.add_obs()
        first = self.engine.inbox_view("R1")
        self.assertEqual(first["authoritative_source"], "github_issue")
        self.assertTrue(first["derived_read_view"])
        first["rows"][0]["status"] = "Manipulerad"
        first["rows"].clear()
        second = self.engine.inbox_view("R1")
        self.assertEqual(second["rows"][0]["status"], INKOMMEN)
        self.assertEqual(len(second["rows"]), 1)

    def test_38_agaren_kan_inte_ersatta_oberoende_verifiering(self) -> None:
        self.drive_to_implementeras()
        before = self.engine.get_observation("R1", "O1")
        with self.assertRaises(ForgedApprovalError):
            self.add_ev("O1", E_VERIF, "robert", VERIFIERAT_GENOMFORD, "Egen verifiering")
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)
        self.assertEqual(before.status, IMPLEMENTERAS)


    # -- R3: mainändring, konflikter och revisionsprojektion ------------------

    def test_39_verifierad_kan_ateroppnas_pa_aktuell_main(self) -> None:
        self.drive_to_verified()
        before = self.engine.get_observation("R1", "O1")
        self.engine.fixture_advance_revision("revB")
        view = self.reopen_current()
        self.assertEqual(view.status, UNDER_UTREDNING)
        self.assertEqual(view.revision, "revB")
        self.assertEqual(self.engine.current_revision, "revB")
        self.assertEqual(view.verified_revisions, ("revA",))
        self.assertEqual(len(view.history), len(before.history) + 1)
        last = view.history[-1]
        self.assertEqual(last.from_status, VERIFIERAT_GENOMFORD)
        self.assertEqual(last.to_status, UNDER_UTREDNING)
        self.assertEqual(last.previous_revision, "revA")
        self.assertEqual(len(last.evidence_ids), 4)
        self.assertEqual(view.revision_history[-1].from_revision, "revA")
        self.assertEqual(view.revision_history[-1].to_revision, "revB")
        new_records = view.evidence[len(before.evidence):]
        self.assertEqual(len(new_records), 4)
        self.assertTrue(all(r.revision == "revB" for r in new_records))
        self.assertTrue(all(r.revision_epoch == view.revision_epoch for r in new_records))

    def test_40_forkastad_kan_ateroppnas_pa_aktuell_main(self) -> None:
        self.drive_to_disposition("O1", IDEA_FORKASTAD)
        self.engine.fixture_advance_revision("revB")
        view = self.reopen_current()
        self.assertEqual(view.status, UNDER_UTREDNING)
        self.assertEqual(view.revision, "revB")
        self.assertEqual(view.history[-1].from_status, IDEA_FORKASTAD)
        self.assertEqual(view.history[-1].previous_revision, "revA")

    def test_41_planerad_kan_ateroppnas_pa_aktuell_main(self) -> None:
        self.drive_to_godkand()
        self.engine.fixture_advance_revision("revB")
        view = self.reopen_current()
        self.assertEqual(view.status, UNDER_UTREDNING)
        self.assertEqual(view.revision, "revB")
        self.assertEqual(view.history[-1].from_status, GODKAND_PLANERAD)
        self.assertEqual(view.status_epoch, 3)

    def test_42_pagaende_kan_ateroppnas_pa_aktuell_main(self) -> None:
        self.drive_to_implementeras()
        self.engine.fixture_advance_revision("revB")
        view = self.reopen_current()
        self.assertEqual(view.status, UNDER_UTREDNING)
        self.assertEqual(view.revision, "revB")
        self.assertEqual(view.history[-1].from_status, IMPLEMENTERAS)
        self.assertEqual(self.engine.current_revision, "revB")

    def test_43_redan_lost_kan_ateroppnas_pa_aktuell_main(self) -> None:
        self.drive_to_disposition("O1", REDAN_LOST)
        self.engine.fixture_advance_revision("revB")
        view = self.reopen_current()
        self.assertEqual(view.status, UNDER_UTREDNING)
        self.assertEqual(view.revision, "revB")
        self.assertEqual(view.history[-1].from_status, REDAN_LOST)

    def test_44_ateroppning_kraver_ny_evidens_roller_och_agare_atomart(self) -> None:
        self.drive_to_verified()
        self.engine.fixture_advance_revision("revB")
        before = self.engine.get_observation("R1", "O1")
        before_time = self.engine.logical_time
        with self.assertRaises(MissingEvidence):
            self.reopen_current(
                evidence=self.reopen_evidence("missing", include_review=False)
            )
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)
        self.assertEqual(self.engine.logical_time, before_time)
        with self.assertRaises(ForgedApprovalError):
            self.reopen_current(
                evidence=self.reopen_evidence("bad-review", review_author="robert")
            )
        with self.assertRaises(ForgedApprovalError):
            self.reopen_current(
                evidence=self.reopen_evidence("bad-owner", owner_author="rev-1")
            )
        with self.assertRaises(ForgedApprovalError):
            self.reopen_current(actor="rev-1", prefix="bad-actor")
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)
        self.assertEqual(self.engine.logical_time, before_time)
        self.assertEqual(self.engine.current_revision, "revB")

    def test_45_ateroppning_accepterar_inte_gamla_poster_eller_id(self) -> None:
        self.drive_to_verified()
        before = self.engine.get_observation("R1", "O1")
        before_time = self.engine.logical_time
        self.engine.fixture_advance_revision("revB")
        with self.assertRaises(InvalidInputError):
            self.reopen_current(evidence=before.evidence)  # type: ignore
        bundle = list(self.reopen_evidence("reused"))
        bundle[0] = Evidence(
            before.evidence[0].evidence_id, E_NEW, "rev-1", "Återanvänt ID",
            revision_pin=bundle[0].revision_pin,
        )
        with self.assertRaises(DuplicateEvidenceError):
            self.reopen_current(evidence=tuple(bundle))
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)
        self.assertEqual(self.engine.logical_time, before_time)
        self.assertEqual(self.engine.current_revision, "revB")

    def test_46_ateroppning_pa_samma_revision_avvisas_atomart(self) -> None:
        self.drive_to_verified()
        before = self.engine.get_observation("R1", "O1")
        before_time = self.engine.logical_time
        with self.assertRaises(InvalidInputError):
            self.reopen_current()
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)
        self.assertEqual(self.engine.logical_time, before_time)

    def test_47_ny_konflikt_under_implementation_blockerar_verifiering(self) -> None:
        self.drive_to_implementeras()
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-2", "rev-1", "avråder"))
        self.add_ev("O1", E_VERIF, "rev-1", VERIFIERAT_GENOMFORD, "Verifiering")
        self.add_ev("O1", E_REVIEW, "rev-1", VERIFIERAT_GENOMFORD, "Granskning")
        self.add_ev("O1", E_OWNER, "robert", VERIFIERAT_GENOMFORD, "Avslut")
        before = self.engine.get_observation("R1", "O1")
        before_time = self.engine.logical_time
        with self.assertRaises(ConflictError):
            self.go("O1", VERIFIERAT_GENOMFORD)
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)
        self.assertEqual(self.engine.logical_time, before_time)
        self.resolve(
            "R1", "O1", "robert", target_status=VERIFIERAT_GENOMFORD,
            evidence_id="conflict-close",
        )
        self.go("O1", VERIFIERAT_GENOMFORD, "robert", "Konflikt löst för verifiering")

    def test_48_konfliktlosning_maste_galla_relevant_overgang(self) -> None:
        self.drive_to_implementeras()
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-2", "rev-1", "avråder"))
        self.resolve(
            "R1", "O1", "robert", target_status=UNDER_UTREDNING,
            evidence_id="conflict-investigation",
        )
        self.add_ev("O1", E_VERIF, "rev-1", VERIFIERAT_GENOMFORD, "Verifiering")
        self.add_ev("O1", E_REVIEW, "rev-1", VERIFIERAT_GENOMFORD, "Granskning")
        self.add_ev("O1", E_OWNER, "robert", VERIFIERAT_GENOMFORD, "Avslut")
        with self.assertRaises(MissingEvidence):
            self.go("O1", VERIFIERAT_GENOMFORD)
        self.assertEqual(self.current_status("O1"), IMPLEMENTERAS)
        self.resolve(
            "R1", "O1", "robert", target_status=VERIFIERAT_GENOMFORD,
            evidence_id="conflict-close",
        )
        self.go("O1", VERIFIERAT_GENOMFORD, "robert", "Rätt konfliktlösning")

    def test_49_olost_konflikt_blockerar_forkastande_och_redan_lost(self) -> None:
        self.add_obs("O1", "Förbättring A")
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-2", "rev-1", "avråder"))
        self.add_ev("O1", E_REVIEW, "rev-1", IDEA_FORKASTAD, "Granskning")
        self.add_ev("O1", E_OWNER, "robert", IDEA_FORKASTAD, "Förkasta")
        with self.assertRaises(ConflictError):
            self.go("O1", IDEA_FORKASTAD)
        self.resolve(
            "R1", "O1", "robert", target_status=IDEA_FORKASTAD,
            evidence_id="conflict-idea",
        )
        self.go("O1", IDEA_FORKASTAD, "robert", "Förkastande efter konfliktlösning")

        self.add_obs("O2", "Förbättring B")
        self.engine.add_assessment("R1", "O2", Assessment("asm-3", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O2", Assessment("asm-4", "rev-1", "avråder"))
        self.add_ev("O2", E_EXISTING, "rev-1", REDAN_LOST, "Befintlig lösning")
        self.add_ev("O2", E_REVIEW, "rev-1", REDAN_LOST, "Granskning")
        self.add_ev("O2", E_OWNER, "robert", REDAN_LOST, "Bekräfta")
        with self.assertRaises(ConflictError):
            self.go("O2", REDAN_LOST)
        self.resolve(
            "R1", "O2", "robert", target_status=REDAN_LOST,
            evidence_id="conflict-redan",
        )
        self.go("O2", REDAN_LOST, "robert", "Redan löst efter konfliktlösning")

    def test_50_konflikt_blockerar_inte_utredning(self) -> None:
        self.add_obs()
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-2", "rev-1", "avråder"))
        self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "Utred konflikten")
        self.go("O1", UNDER_UTREDNING, "rev-1", "Utredning tillåts")
        self.assertEqual(self.current_status("O1"), UNDER_UTREDNING)
        self.assertTrue(self.engine.has_unresolved_conflict("R1", "O1"))

    def test_51_stale_projektion_skiljer_historisk_verifiering_fran_main(self) -> None:
        self.drive_to_verified()
        current = self.engine.inbox_view("R1")
        row = current["rows"][0]
        self.assertEqual(current["current_revision"], "revA")
        self.assertEqual(row["current_revision"], "revA")
        self.assertEqual(row["freshness"], "current")
        self.assertEqual(row["verification_projection"], "current")
        self.assertTrue(row["currently_verified"])
        self.assertEqual(row["historical_verified_revisions"], ())

        self.engine.fixture_advance_revision("revB")
        stale = self.engine.inbox_view("R1")
        row = stale["rows"][0]
        self.assertEqual(stale["current_revision"], "revB")
        self.assertEqual(row["current_revision"], "revB")
        self.assertEqual(row["revision"], "revA")
        self.assertEqual(row["freshness"], "stale")
        self.assertEqual(row["verification_projection"], "historical_only")
        self.assertFalse(row["currently_verified"])
        self.assertEqual(row["historical_verified_revisions"], ("revA",))
        self.assertEqual(row["verified_revisions"], ("revA",))

    def test_52_projektion_efter_ateroppning_ar_current_main_men_historisk_verifiering(self) -> None:
        self.drive_to_verified()
        self.engine.fixture_advance_revision("revB")
        self.reopen_current()
        view = self.engine.inbox_view("R1")
        row = view["rows"][0]
        self.assertEqual(view["current_revision"], "revB")
        self.assertEqual(row["revision"], "revB")
        self.assertEqual(row["freshness"], "current")
        self.assertEqual(row["status"], UNDER_UTREDNING)
        self.assertEqual(row["verification_projection"], "historical_only")
        self.assertFalse(row["currently_verified"])
        self.assertEqual(row["historical_verified_revisions"], ("revA",))

    def test_53_ny_konflikt_efter_verifiering_ar_omstridd_och_kan_utredas(self) -> None:
        self.drive_to_verified()
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-2", "rev-1", "avråder"))
        row = self.engine.inbox_view("R1")["rows"][0]
        self.assertTrue(row["unresolved_conflict"])
        self.assertEqual(row["verification_projection"], "contested")
        self.assertFalse(row["currently_verified"])
        self.add_ev("O1", E_NEW, "rev-1", UNDER_UTREDNING, "Ny evidens")
        self.add_ev("O1", E_REVIEW, "rev-1", UNDER_UTREDNING, "Ny granskning")
        self.add_ev("O1", E_OWNER, "robert", UNDER_UTREDNING, "Öppna igen")
        self.go("O1", UNDER_UTREDNING, "robert", "Utred ny konflikt")
        self.assertEqual(self.current_status("O1"), UNDER_UTREDNING)

    def test_54_dubblerade_id_inom_ateroppningspaket_ar_atomiskt_avvisat(self) -> None:
        self.drive_to_verified()
        self.engine.fixture_advance_revision("revB")
        before = self.engine.get_observation("R1", "O1")
        before_time = self.engine.logical_time
        bundle = list(self.reopen_evidence("duplicate"))
        bundle[1] = Evidence(
            bundle[0].evidence_id, E_REVIEW, "rev-1", "Dubblett i paketet",
            revision_pin=bundle[1].revision_pin,
        )
        with self.assertRaises(DuplicateEvidenceError):
            self.reopen_current(evidence=tuple(bundle))
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)
        self.assertEqual(self.engine.logical_time, before_time)
        self.assertEqual(self.engine.current_revision, "revB")

    def test_55_olost_konflikt_blockerar_implementation_start(self) -> None:
        self.drive_to_godkand()
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-2", "rev-1", "avråder"))
        self.add_ev("O1", E_OWNER, "robert", IMPLEMENTERAS, "Starta")
        self.add_ev("O1", E_REVISION, "robert", IMPLEMENTERAS, "Startrevision")
        with self.assertRaises(ConflictError):
            self.go("O1", IMPLEMENTERAS)
        self.resolve(
            "R1", "O1", "robert", target_status=IMPLEMENTERAS,
            evidence_id="conflict-start",
        )
        self.go("O1", IMPLEMENTERAS, "robert", "Start efter konfliktlösning")


    def test_56_main_tur_och_retur_gor_inte_gammal_verifiering_aktuell(self) -> None:
        self.drive_to_verified()
        self.engine.fixture_advance_revision("revB")
        self.engine.fixture_advance_revision("revA")
        view = self.engine.inbox_view("R1")
        row = view["rows"][0]
        self.assertEqual(row["revision"], "revA")
        self.assertEqual(row["current_revision"], "revA")
        self.assertEqual(row["main_epoch"], 0)
        self.assertEqual(row["current_main_epoch"], 2)
        self.assertEqual(row["freshness"], "stale")
        self.assertEqual(row["verification_projection"], "historical_only")
        self.assertFalse(row["currently_verified"])

        # Samma revisionssträng räcker inte; det nya paketet binds till main-generation 2.
        reopened = self.reopen_current(prefix="roundtrip")
        self.assertEqual(reopened.status, UNDER_UTREDNING)
        self.assertEqual(reopened.revision, "revA")
        self.assertEqual(reopened.main_epoch, 2)
        self.assertEqual(reopened.verified_revisions, ("revA",))
        self.assertEqual(self.engine.current_revision, "revA")
        self.assertEqual(self.engine.main_epoch, 2)
        row = self.engine.inbox_view("R1")["rows"][0]
        self.assertEqual(row["freshness"], "current")
        self.assertEqual(row["verification_projection"], "historical_only")
        self.assertFalse(row["currently_verified"])

    def test_57_main_generation_blockerar_gammal_dispositionsevidens(self) -> None:
        self.drive_to_under_utredning()
        self.add_ev("O1", E_REVIEW, "rev-1", GODKAND_PLANERAD, "Gammal granskning")
        self.add_ev("O1", E_OWNER, "robert", GODKAND_PLANERAD, "Gammalt beslut")
        self.add_ev("O1", E_REVISION, "robert", GODKAND_PLANERAD, "Gammal pinkod")
        self.engine.fixture_advance_revision("revB")
        self.engine.fixture_advance_revision("revA")
        before = self.engine.get_observation("R1", "O1")
        before_time = self.engine.logical_time
        with self.assertRaises(StaleRevisionError):
            self.go("O1", GODKAND_PLANERAD)
        self.assertEqual(self.engine.get_observation("R1", "O1"), before)
        self.assertEqual(self.engine.logical_time, before_time)

        # Även om pinnad revision och rebase till samma sträng krävs ny generation.
        rebased = self.engine.rebase("R1", "O1", "robert", "Ny main-generation")
        self.assertEqual(rebased.revision, "revA")
        self.assertEqual(rebased.main_epoch, 2)
        with self.assertRaises(MissingEvidence):
            self.go("O1", GODKAND_PLANERAD)
        self.add_ev("O1", E_REVIEW, "rev-1", GODKAND_PLANERAD, "Ny granskning")
        self.add_ev("O1", E_OWNER, "robert", GODKAND_PLANERAD, "Nytt beslut")
        self.add_ev("O1", E_REVISION, "robert", GODKAND_PLANERAD, "Ny pinkod")
        self.go("O1", GODKAND_PLANERAD, "robert", "Nytt godkännande på aktuell generation")

    def test_58_bedomningsreferenser_ar_endast_tillatna_for_konfliktlosning(self) -> None:
        with self.assertRaises(InvalidInputError):
            Evidence("bad-reference", E_OWNER, "robert", "Fel fält", ("asm-1",))


    # -- R4: förhandspinnad revisions- och generationskontext -----------------

    def test_59_forberett_ateroppningspaket_b_till_c_avvisas_atomiskt(self) -> None:
        self.drive_to_verified()
        self.engine.fixture_advance_revision("revB")
        bundle_b = self.reopen_evidence("delayed-b")
        self.assertEqual(bundle_b[0].revision_pin.revision, "revB")  # type: ignore

        self.engine.fixture_advance_revision("revC")
        before = self.engine_snapshot()
        with self.assertRaises(StaleRevisionError):
            self.reopen_current(evidence=bundle_b)
        self.assertEqual(self.engine_snapshot(), before)

        # Samma ID:n får användas med ett nytt paket som uttryckligen pinnar C.
        bundle_c = self.reopen_evidence("delayed-b")
        view = self.reopen_current(evidence=bundle_c)
        self.assertEqual(view.status, UNDER_UTREDNING)
        self.assertEqual(view.revision, "revC")
        self.assertTrue(all(
            record.revision == "revC"
            and record.main_epoch == self.engine.main_epoch
            for record in view.evidence[-4:]
        ))

    def test_60_saknad_pin_och_fritext_ar_inte_revisionsbevis(self) -> None:
        self.add_obs()
        before = self.engine_snapshot()
        draft = Evidence(
            "missing-pin",
            E_TRIAGE,
            "rev-1",
            "Fritext: revision=revA main_epoch=0 revision_epoch=0",
        )
        with self.assertRaises(MissingEvidence):
            self.engine.add_evidence("R1", "O1", draft, UNDER_UTREDNING)
        self.assertEqual(self.engine_snapshot(), before)
        with self.assertRaises(InvalidInputError):
            Evidence(
                "text-pin", E_TRIAGE, "rev-1", "Inte strukturerad",
                revision_pin="revA",  # type: ignore
            )
        self.assertEqual(self.engine_snapshot(), before)

        pin = self.engine.expected_revision_pin("R1", "O1", UNDER_UTREDNING)
        record = self.engine.add_evidence(
            "R1", "O1", replace(draft, revision_pin=pin), UNDER_UTREDNING
        )
        self.assertEqual(record.evidence_id, "missing-pin")
        self.assertEqual(record.revision, "revA")
        self.assertEqual(record.main_epoch, 0)

    def test_61_felbundna_pins_avvisas_for_alla_kontextfalt(self) -> None:
        self.drive_to_under_utredning("O1", "Förbättring A")
        self.add_obs("O2", "Förbättring B")
        self.engine.create_report("R2", "Annan rapport")
        base = self.engine.expected_revision_pin("R1", "O1", GODKAND_PLANERAD)
        wrong_pins = (
            replace(base, report_id="R2"),
            replace(base, observation_id="O2"),
            replace(base, revision="revX"),
            replace(base, main_epoch=base.main_epoch + 1),
            replace(base, revision_epoch=base.revision_epoch + 1),
            replace(base, status_epoch=base.status_epoch + 1),
            replace(base, from_status=INKOMMEN),
            replace(base, to_status=IDEA_FORKASTAD),
        )
        before = self.engine_snapshot()
        for index, pin in enumerate(wrong_pins):
            with self.subTest(pin=pin):
                draft = Evidence(
                    f"wrong-pin-{index}", E_OWNER, "robert", "Fel kontext",
                    revision_pin=pin,
                )
                with self.assertRaises(StaleRevisionError):
                    self.engine.add_evidence(
                        "R1", "O1", draft, GODKAND_PLANERAD
                    )
                self.assertEqual(self.engine_snapshot(), before)

        # Det första avvisade ID:t är fortfarande ledigt för en korrekt pin.
        record = self.engine.add_evidence(
            "R1",
            "O1",
            Evidence(
                "wrong-pin-0", E_OWNER, "robert", "Korrekt kontext",
                revision_pin=base,
            ),
            GODKAND_PLANERAD,
        )
        self.assertEqual(record.report_id, "R1")
        self.assertEqual(record.observation_id, "O1")
        self.assertEqual(record.to_status, GODKAND_PLANERAD)

    def test_62_fordrojd_normal_evidens_avvisas_even_efter_rebase_till_c(self) -> None:
        self.drive_to_under_utredning()
        self.engine.fixture_advance_revision("revB")
        self.engine.rebase("R1", "O1", "robert", "Till B")
        pin_b = self.engine.expected_revision_pin("R1", "O1", GODKAND_PLANERAD)
        delayed = Evidence(
            "delayed-normal", E_OWNER, "robert", "Beslut förberett på B",
            revision_pin=pin_b,
        )

        self.engine.fixture_advance_revision("revC")
        self.engine.rebase("R1", "O1", "robert", "Till C")
        before = self.engine_snapshot()
        with self.assertRaises(StaleRevisionError):
            self.engine.add_evidence("R1", "O1", delayed, GODKAND_PLANERAD)
        self.assertEqual(self.engine_snapshot(), before)

        pin_c = self.engine.expected_revision_pin("R1", "O1", GODKAND_PLANERAD)
        record = self.engine.add_evidence(
            "R1", "O1", replace(delayed, revision_pin=pin_c), GODKAND_PLANERAD
        )
        self.assertEqual(record.revision, "revC")
        self.assertEqual(record.main_epoch, 2)
        self.assertEqual(record.revision_epoch, 2)

    def test_63_ateroppningspaket_aba_avvisas_trots_samma_revisionsstrang(self) -> None:
        self.drive_to_verified()
        self.engine.fixture_advance_revision("revB")
        self.engine.fixture_advance_revision("revA")
        bundle_old_a = self.reopen_evidence("aba-package")
        self.assertEqual(bundle_old_a[0].revision_pin.main_epoch, 2)  # type: ignore

        self.engine.fixture_advance_revision("revB")
        self.engine.fixture_advance_revision("revA")
        self.assertEqual(self.engine.current_revision, "revA")
        self.assertEqual(self.engine.main_epoch, 4)
        before = self.engine_snapshot()
        with self.assertRaises(StaleRevisionError):
            self.reopen_current(evidence=bundle_old_a)
        self.assertEqual(self.engine_snapshot(), before)

        bundle_current_a = self.reopen_evidence("aba-package")
        view = self.reopen_current(evidence=bundle_current_a)
        self.assertEqual(view.revision, "revA")
        self.assertEqual(view.main_epoch, 4)

    def test_64_registrerad_evidens_ateraktiveras_inte_efter_aba(self) -> None:
        self.add_obs()
        self.add_ev("O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "Gammal triage")
        self.engine.fixture_advance_revision("revB")
        self.engine.fixture_advance_revision("revA")
        before = self.engine_snapshot()
        with self.assertRaises(MissingEvidence):
            self.go("O1", UNDER_UTREDNING, "rev-1")
        self.assertEqual(self.engine_snapshot(), before)

        # Utredning blockeras inte, men kräver evidens pinnad till nuvarande generation.
        self.add_ev(
            "O1", E_TRIAGE, "rev-1", UNDER_UTREDNING, "Färsk triage",
            evidence_id="fresh-after-aba",
        )
        self.go("O1", UNDER_UTREDNING, "rev-1", "Färsk utredning")
        self.assertEqual(self.current_status("O1"), UNDER_UTREDNING)

    def test_65_konfliktlosning_kraver_pin_och_avvisning_lamnar_id_ledigt(self) -> None:
        self.drive_to_under_utredning()
        self.engine.add_assessment("R1", "O1", Assessment("asm-1", "ai-2", "förordar"))
        self.engine.add_assessment("R1", "O1", Assessment("asm-2", "rev-1", "avråder"))
        before = self.engine_snapshot()
        with self.assertRaises(MissingEvidence):
            self.engine.resolve_conflict(
                "R1", "O1", "robert", evidence_id="conflict-pinned"
            )
        self.assertEqual(self.engine_snapshot(), before)

        record = self.resolve(
            "R1", "O1", "robert", evidence_id="conflict-pinned"
        )
        self.assertEqual(record.evidence_id, "conflict-pinned")
        self.assertEqual(record.main_epoch, self.engine.main_epoch)
        self.assertFalse(self.engine.has_unresolved_conflict("R1", "O1"))

    def test_66_en_saknad_eller_fel_pin_stoppar_hela_paketet_atomiskt(self) -> None:
        self.drive_to_verified()
        self.engine.fixture_advance_revision("revB")
        valid = self.reopen_evidence("atomic-pin")
        missing = list(valid)
        missing[2] = replace(missing[2], revision_pin=None)
        before = self.engine_snapshot()
        with self.assertRaises(MissingEvidence):
            self.reopen_current(evidence=tuple(missing))
        self.assertEqual(self.engine_snapshot(), before)

        wrong = list(valid)
        wrong_pin = replace(
            valid[1].revision_pin, observation_id="O2"  # type: ignore
        )
        wrong[1] = replace(wrong[1], revision_pin=wrong_pin)
        with self.assertRaises(StaleRevisionError):
            self.reopen_current(evidence=tuple(wrong))
        self.assertEqual(self.engine_snapshot(), before)

        view = self.reopen_current(evidence=valid)
        self.assertEqual(view.status, UNDER_UTREDNING)
        self.assertEqual(len(view.evidence[-4:]), 4)

    def test_67_revision_pin_validerar_typer_generationer_och_statusar(self) -> None:
        self.add_obs()
        valid = self.engine.expected_revision_pin("R1", "O1", UNDER_UTREDNING)
        before = self.engine_snapshot()
        invalid_factories = (
            lambda: replace(valid, main_epoch=True),
            lambda: replace(valid, revision_epoch=-1),
            lambda: replace(valid, status_epoch=1.5),
            lambda: replace(valid, from_status="Klart"),
            lambda: replace(valid, to_status="Klart"),
        )
        for factory in invalid_factories:
            with self.subTest(factory=factory):
                with self.assertRaises(InvalidInputError):
                    factory()
                self.assertEqual(self.engine_snapshot(), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)