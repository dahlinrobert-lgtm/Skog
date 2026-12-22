"""
PM-037-A / RESERVE-RESOURCE-001 / R3: fristående offlineprototyp, status UTKAST.

Endast Python-standardbiblioteket och syntetiska data används. Modulen läser inte
nätverk, GitHub, klocka, filer eller credentials och ändrar inga projektfiler.
R3 åtgärdar tre oberoende granskningsfynd utan att ändra projektarkitekturen.

MODELL
- Observationer är kumulativa ögonblicksbilder för en explicit mätserie, inte
  additiva händelser. En serie identifieras av uppgift, mått, estimated/actual,
  fas, enhet/valuta och prismodell. Endast aktuell observation väljs per serie.
  observed_at och recorded_at är deterministiska logiska versioner, inte klocktid.
- TaskSpec deklarerar vilka serier som förväntas. Frånvaro är därför MISSING,
  inte noll. None betyder okänt värde. Decimal(0) med verified=True är en
  verifierad nolla. Båda bevaras genom aggregeringen.
- Leaf-aggregat visar enskilda mätserier. Derived totals summerar faser först
  när samtliga ingående leaf-aggregat är kompletta. Leaf och derived totals är
  separata vyer och får aldrig adderas till varandra.
- Exakta dubbletter ignoreras. Samma observations-ID med olika innehåll samt
  motstridiga värden eller verifieringsstatus vid samma revision flaggas.
  ID-sortering får aldrig avgöra auktoritativ verifieringsstatus. En konflikt
  som berör en serie gör dess aktuella leaf och samtliga härledda totaler
  ofullständiga; historiken bevaras i observation_views men inte som OK kostnad.
  En nyare overifierad eller okänd observation blockerar också totalen. En
  nyare verifierad observation med annat ID kan ersätta äldre värdehistorik,
  men historiska konfliktflaggor blockerar fortfarande gröna kostnadsbesked.
- Olika enheter och valutor hålls isär. Ingen omräkning eller summering över
  enhetsgränser sker. MIXED_UNITS flaggas över samtliga faser i samma scope,
  och berörda derived totals undertrycks i stället för att se kompletta ut.
- NUMERISKT KONTRAKT: indata är Decimal, heltal eller decimaltext, aldrig float.
  Värdena är ändliga och icke-negativa med högst 28 siffror i koefficienten och
  exponent -12..12. Addition sker exakt via heltal och Decimal-tupler, aldrig
  via den omgivande decimalkontexten. Ingen avrundning sker före jämförelse med
  kostnadstak. Resultatet kan få fler heltalssiffror.
- ID-NAMESPACE: observation_id är globalt över uppgifter och serier. cap_id har
  ett eget globalt namespace över alla uppgifter, valutor och prismodeller;
  forecast_id har ett separat globalt namespace. Exakta dubbletter är tillåtna,
  men avvikande återanvändning flaggas som ID_CONFLICT och blockerar gröna svar.
- För abonnemangskostnad innebär verified=True att både belopp och allokering
  till uppgiften uppges vara verifierade i indata. Detta kan inte kontrolleras
  externt av prototypen. Overifierad allokering ska därför inte markeras verified.
- CostCap och CostForecast representerar redan externt ägargodkända syntetiska
  indata via OwnerApproval. Motorn verifierar inte verkliga godkännanden och
  kan inte skapa dem. Prognos saknas eller är okänd ger okänd projektion, inte
  noll. Utvärdering mot tak är inte ett godkännande.
- CostForecast.based_on_evidence_fingerprint binder prognosen till samtliga
  selekterade observationer som ingår i den aktuella kostnadssammanställningen.
  SHA-256 beräknas över canonical JSON v1 med scope, mätserie, observations-ID,
  uppgift, källa, verifieringsstatus, exakt Decimal-representation samt både
  observed_at och recorded_at. Ordningen canonicaliseras, så omkastad indata ger
  samma fingerprint. Ändrat värde, identitet, serie, revision eller scope ändrar
  fingeravtrycket. based_on_observed_at/based_on_recorded_at behålls som sekundär
  revisionskontroll men är aldrig tillräckliga ensamma. Fingeravtrycksmismatch är
  EVIDENCE_FINGERPRINT_MISMATCH. Äldre revision är STALE_FORECAST, nyare revision
  är FORECAST_REVISION_MISMATCH och saknad bindning är UNBOUND_FORECAST. Samtliga
  blockerar projektion. Alla konfliktflaggor blockerar gröna kostnadsbesked.
- evaluate_cost_caps() utvärderar som standard alla deklarerade uppgifter.
  task_ids=[...] skapar ett uttryckligt avgränsat delresultat. Ett delresultat
  får inte presenteras som globalt. Saknat tak, konflikt eller ofullständig
  evidens kan aldrig ge all_within_cap=True.
- Faktiska tokens måste vara icke-negativa heltal och normaliseras till exponent
  noll. Fraktionella estimated tokens är tillåtna som förväntade värden men hålls
  isär genom Basis.ESTIMATED och blandas aldrig med faktisk förbrukning.

SÄKERHETSSPÄRRAR
recommend_ai_model(), approve_cost() och activate_development_task() kastar
alltid UnsupportedOperationError. Prototypen väljer ingen AI-modell, godkänner
inga kostnader och aktiverar ingen utvecklingsuppgift.

KÖRNING
    python3 -m unittest reserve_resource -v

Testerna använder endast syntetiska data. R3 behåller samtliga 58 R2-testmetoder
och samtliga deras assertioner. 57 testmetoder är AST-identiska. I test 38 har
endast anropsordningen ändrats så att kompilering sker före prognosskapande,
eftersom prognosen nu måste binda det faktiska evidensfingeravtrycket. Testhelpern
RecordingCompiler och ForecastTestHelper tillhandahåller detta fingerprint endast
i tester; produktionsgrinden härleder aldrig en prognosbindning automatiskt.
Test 59..65 är nya R3-regressioner för full evidensbindning, determinism,
verifieringskonflikter och konfliktsäkra aggregat.

FÖRESLAGNA MEN INTE KÖRDA TESTER
- Verifierad valuta- och enhetsomräkning med daterade, godkända omräkningsgrunder.
- Autentiserad identitet och extern verifiering av ägarens godkännande.
- Permanent lagring, restart, transaktionell samtidighet och händelseupprepning.
- Verkliga GitHub-händelser mot separat godkända, befintliga issues.
- Verkliga abonnemangsallokeringar, API-kostnader och produktionsdrift.
- Oberoende granskning av denna kod och av testresultatens reproducerbarhet.
"""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from enum import Enum
from typing import Dict, List, Optional, Sequence, Set, Tuple


# ---------------------------------------------------------------------------
# Domän och validering
# ---------------------------------------------------------------------------


class Metric(str, Enum):
    TIME = "time"
    TOKENS = "tokens"
    COST = "cost"


class Basis(str, Enum):
    ESTIMATED = "estimated"
    ACTUAL = "actual"


class Phase(str, Enum):
    DEVELOPMENT = "development"
    REVIEW = "review"
    REWORK = "rework"
    UNALLOCATED = "unallocated"


class Pricing(str, Enum):
    NOT_APPLICABLE = "not_applicable"
    SUBSCRIPTION = "subscription"
    USAGE_API = "usage_api"


class ValueStatus(str, Enum):
    OK = "ok"
    UNKNOWN = "unknown"
    MISSING = "missing"
    UNVERIFIED = "unverified"
    CONFLICT = "conflict"
    INCOMPLETE = "incomplete"


class CapStatus(str, Enum):
    WITHIN_CAP = "within_cap"
    EXCEEDED = "exceeded"
    UNKNOWN = "unknown"


DUPLICATE_IGNORED = "DUPLICATE_IGNORED"
ID_CONFLICT = "ID_CONFLICT"
CONFLICTING_OBSERVATIONS = "CONFLICTING_OBSERVATIONS"
HISTORICAL_CONFLICT = "HISTORICAL_CONFLICT"
UNVERIFIED_OBSERVATION = "UNVERIFIED_OBSERVATION"
UNVERIFIED_LATEST = "UNVERIFIED_LATEST"
UNDECLARED_SERIES = "UNDECLARED_SERIES"
MIXED_UNITS = "MIXED_UNITS"
MISSING_SERIES = "MISSING_SERIES"
UNKNOWN_VALUE = "UNKNOWN_VALUE"
MISSING_ACTUAL_COST = "MISSING_ACTUAL_COST"
ACTUAL_COST_INCOMPLETE = "ACTUAL_COST_INCOMPLETE"
MISSING_FORECAST = "MISSING_FORECAST"
UNKNOWN_FORECAST = "UNKNOWN_FORECAST"
UNVERIFIED_APPROVAL = "UNVERIFIED_APPROVAL"
CONFLICTING_APPROVALS = "CONFLICTING_APPROVALS"
ACTUAL_CAP_EXCEEDED = "ACTUAL_CAP_EXCEEDED"
PROJECTED_CAP_EXCEEDED = "PROJECTED_CAP_EXCEEDED"
EMPTY_PROJECT = "EMPTY_PROJECT"
MISSING_CAP = "MISSING_CAP"
INCOMPLETE_BUDGET_COVERAGE = "INCOMPLETE_BUDGET_COVERAGE"
STALE_FORECAST = "STALE_FORECAST"
UNBOUND_FORECAST = "UNBOUND_FORECAST"
FORECAST_REVISION_MISMATCH = "FORECAST_REVISION_MISMATCH"
UNDECLARED_COST_RECORD = "UNDECLARED_COST_RECORD"
CONFLICTING_VERIFICATION = "CONFLICTING_VERIFICATION"
EVIDENCE_FINGERPRINT_MISMATCH = "EVIDENCE_FINGERPRINT_MISMATCH"

BLOCKING_COMPILE_FLAGS = frozenset({
    ID_CONFLICT, UNDECLARED_SERIES, MIXED_UNITS, EMPTY_PROJECT,
})
CONFLICT_FLAGS = frozenset({
    ID_CONFLICT,
    CONFLICTING_OBSERVATIONS,
    CONFLICTING_VERIFICATION,
    HISTORICAL_CONFLICT,
})
COST_PRICING = frozenset({Pricing.SUBSCRIPTION, Pricing.USAGE_API})
TIME_UNITS = frozenset({"hour", "minute"})
CURRENCY_RE = re.compile(r"[A-Z]{3}")
EVIDENCE_FINGERPRINT_RE = re.compile(r"[0-9a-f]{64}")
MAX_DECIMAL_DIGITS = 28
MIN_DECIMAL_EXPONENT = -12
MAX_DECIMAL_EXPONENT = 12


class UnsupportedOperationError(RuntimeError):
    """Operationen ligger avsiktligt utanför prototypens befogenheter."""


def _text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{name} måste vara ifylld, trimmad text")
    if len(value) > 128 or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"{name} har ogiltig längd eller kontrolltecken")
    return value


def _nonnegative_int(value: object, name: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} måste vara ett icke-negativt heltal")
    return value


def _decimal(value: object, name: str, allow_none: bool = False) -> Optional[Decimal]:
    if value is None and allow_none:
        return None
    if (
        isinstance(value, bool)
        or value is None
        or not isinstance(value, (Decimal, int, str))
    ):
        raise ValueError(f"{name} måste vara Decimal, heltal eller decimaltext")
    try:
        converted = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{name} måste vara ett decimaltal") from exc
    if not converted.is_finite() or converted < 0:
        raise ValueError(f"{name} måste vara ändligt och icke-negativt")
    parts = converted.as_tuple()
    if (
        len(parts.digits) > MAX_DECIMAL_DIGITS
        or not MIN_DECIMAL_EXPONENT <= parts.exponent <= MAX_DECIMAL_EXPONENT
    ):
        raise ValueError(
            f"{name} överskrider det numeriska kontraktet: högst "
            f"{MAX_DECIMAL_DIGITS} siffrors koefficient och exponent "
            f"{MIN_DECIMAL_EXPONENT}..{MAX_DECIMAL_EXPONENT}"
        )
    if converted == 0:
        return Decimal(0)
    return converted


def _exact_sum(values: Sequence[Decimal]) -> Decimal:
    """Adderar exakt utan avrundning eller beroende av decimalkontexten."""
    items = tuple(values)
    if not items:
        return Decimal(0)
    parts = tuple(value.as_tuple() for value in items)
    exponent = min(part.exponent for part in parts)
    coefficient = 0
    for part in parts:
        digits = int("".join(str(digit) for digit in part.digits))
        if part.sign:
            digits = -digits
        coefficient += digits * 10 ** (part.exponent - exponent)
    result_digits = tuple(int(digit) for digit in str(abs(coefficient)))
    return Decimal((1 if coefficient < 0 else 0, result_digits, exponent))


def _enum(value: object, enum_type: type[Enum], name: str) -> Enum:
    if isinstance(value, enum_type):
        return value
    try:
        return enum_type(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{name} har ogiltigt värde") from exc


def _pricing(value: object) -> Pricing:
    return _enum(value, Pricing, "pricing")  # type: ignore[return-value]


def _currency(value: object) -> str:
    currency = _text(value, "currency").upper()
    if CURRENCY_RE.fullmatch(currency) is None:
        raise ValueError("currency måste vara en tresiffrig ISO-liknande kod")
    return currency


@dataclass(frozen=True)
class SeriesKey:
    metric: Metric
    basis: Basis
    phase: Phase
    unit: str
    pricing: Pricing

    def __post_init__(self) -> None:
        metric = _enum(self.metric, Metric, "metric")
        basis = _enum(self.basis, Basis, "basis")
        phase = _enum(self.phase, Phase, "phase")
        pricing = _pricing(self.pricing)
        object.__setattr__(self, "metric", metric)
        object.__setattr__(self, "basis", basis)
        object.__setattr__(self, "phase", phase)
        object.__setattr__(self, "pricing", pricing)
        if metric == Metric.COST:
            unit = _currency(self.unit)
            if pricing not in COST_PRICING:
                raise ValueError("Kostnad kräver subscription eller usage_api")
        else:
            unit = _text(self.unit, "unit").lower()
            if pricing != Pricing.NOT_APPLICABLE:
                raise ValueError("Tid och tokens kräver pricing=not_applicable")
            if metric == Metric.TIME:
                if unit not in TIME_UNITS:
                    raise ValueError("Tid stöder endast hour eller minute utan omräkning")
                if phase == Phase.UNALLOCATED:
                    raise ValueError("Tid måste fördelas på development, review eller rework")
            elif metric == Metric.TOKENS and unit != "token":
                raise ValueError("Tokens kräver enheten token")
        object.__setattr__(self, "unit", unit)


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    expected_series: Tuple[SeriesKey, ...]

    def __post_init__(self) -> None:
        _text(self.task_id, "task_id")
        if not isinstance(self.expected_series, tuple) or not self.expected_series:
            raise ValueError("expected_series måste vara en icke-tom tupel")
        if any(type(series) is not SeriesKey for series in self.expected_series):
            raise ValueError("expected_series får endast innehålla SeriesKey")
        if len(set(self.expected_series)) != len(self.expected_series):
            raise ValueError("Samma mätserie får inte deklareras två gånger")


@dataclass(frozen=True)
class Observation:
    observation_id: str
    task_id: str
    series: SeriesKey
    value: Optional[Decimal]
    verified: bool
    observed_at: int
    recorded_at: int
    source: str

    def __post_init__(self) -> None:
        _text(self.observation_id, "observation_id")
        _text(self.task_id, "task_id")
        if type(self.series) is not SeriesKey:
            raise ValueError("series måste vara SeriesKey")
        value = _decimal(self.value, "value", allow_none=True)
        if (
            value is not None
            and self.series.metric == Metric.TOKENS
            and self.series.basis == Basis.ACTUAL
        ):
            integer = int(value)
            if value != integer:
                raise ValueError("Faktiska tokens måste vara ett icke-negativt heltal")
            value = Decimal(integer)
        object.__setattr__(self, "value", value)
        if type(self.verified) is not bool:
            raise ValueError("verified måste vara booleskt")
        _nonnegative_int(self.observed_at, "observed_at")
        _nonnegative_int(self.recorded_at, "recorded_at")
        _text(self.source, "source")


@dataclass(frozen=True)
class OwnerApproval:
    """Syntetisk referens till ett redan externt fattat ägarbeslut."""

    reference: str
    owner_id: str
    approved_at: int
    verified: bool

    def __post_init__(self) -> None:
        _text(self.reference, "reference")
        _text(self.owner_id, "owner_id")
        _nonnegative_int(self.approved_at, "approved_at")
        if type(self.verified) is not bool:
            raise ValueError("verified måste vara booleskt")


@dataclass(frozen=True)
class CostCap:
    cap_id: str
    task_id: str
    currency: str
    pricing: Pricing
    amount: Decimal
    approval: OwnerApproval
    observed_at: int
    recorded_at: int

    def __post_init__(self) -> None:
        _text(self.cap_id, "cap_id")
        _text(self.task_id, "task_id")
        object.__setattr__(self, "currency", _currency(self.currency))
        pricing = _pricing(self.pricing)
        if pricing not in COST_PRICING:
            raise ValueError("Kostnadstak kräver subscription eller usage_api")
        object.__setattr__(self, "pricing", pricing)
        object.__setattr__(self, "amount", _decimal(self.amount, "amount"))
        if type(self.approval) is not OwnerApproval:
            raise ValueError("approval måste vara OwnerApproval")
        _nonnegative_int(self.observed_at, "observed_at")
        _nonnegative_int(self.recorded_at, "recorded_at")


@dataclass(frozen=True)
class CostForecast:
    forecast_id: str
    task_id: str
    currency: str
    pricing: Pricing
    remaining_cost: Optional[Decimal]
    approval: OwnerApproval
    observed_at: int
    recorded_at: int
    based_on_observed_at: Optional[int] = None
    based_on_recorded_at: Optional[int] = None
    based_on_evidence_fingerprint: Optional[str] = None

    def __post_init__(self) -> None:
        _text(self.forecast_id, "forecast_id")
        _text(self.task_id, "task_id")
        object.__setattr__(self, "currency", _currency(self.currency))
        pricing = _pricing(self.pricing)
        if pricing not in COST_PRICING:
            raise ValueError("Kostnadsprognos kräver subscription eller usage_api")
        object.__setattr__(self, "pricing", pricing)
        remaining = _decimal(self.remaining_cost, "remaining_cost", allow_none=True)
        object.__setattr__(self, "remaining_cost", remaining)
        if type(self.approval) is not OwnerApproval:
            raise ValueError("approval måste vara OwnerApproval")
        _nonnegative_int(self.observed_at, "observed_at")
        _nonnegative_int(self.recorded_at, "recorded_at")
        if self.based_on_observed_at is not None:
            _nonnegative_int(self.based_on_observed_at, "based_on_observed_at")
        if self.based_on_recorded_at is not None:
            _nonnegative_int(self.based_on_recorded_at, "based_on_recorded_at")
        if self.based_on_evidence_fingerprint is not None:
            if (
                not isinstance(self.based_on_evidence_fingerprint, str)
                or EVIDENCE_FINGERPRINT_RE.fullmatch(
                    self.based_on_evidence_fingerprint
                ) is None
            ):
                raise ValueError(
                    "based_on_evidence_fingerprint måste vara 64 gemena hex-tecken"
                )


# ---------------------------------------------------------------------------
# Oföränderliga resultatvyer
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ObservationView:
    observation: Observation
    selected: bool
    flags: Tuple[str, ...]


@dataclass(frozen=True)
class Aggregate:
    scope: str
    scope_id: str
    metric: Metric
    basis: Basis
    phase: Optional[Phase]
    unit: str
    pricing: Pricing
    value: Optional[Decimal]
    status: ValueStatus
    expected_components: int
    complete_components: int
    observation_ids: Tuple[str, ...]
    flags: Tuple[str, ...]
    evidence_observed_at: Optional[int] = None
    evidence_recorded_at: Optional[int] = None
    evidence_fingerprint: Optional[str] = None
    evidence_observations: Tuple[Observation, ...] = ()

    @property
    def complete(self) -> bool:
        return (
            self.status == ValueStatus.OK
            and self.value is not None
            and self.evidence_fingerprint is not None
            and self.expected_components == self.complete_components
        )


@dataclass(frozen=True)
class CompileResult:
    observation_views: Tuple[ObservationView, ...]
    leaf_aggregates: Tuple[Aggregate, ...]
    derived_totals: Tuple[Aggregate, ...]
    flags: Tuple[str, ...]
    complete: bool

    @property
    def has_conflicts(self) -> bool:
        return any(flag in CONFLICT_FLAGS for flag in self.flags)


@dataclass(frozen=True)
class CapEvaluation:
    cap_id: Optional[str]
    task_id: str
    currency: str
    pricing: Pricing
    cap_amount: Optional[Decimal]
    actual_cost: Optional[Decimal]
    remaining_forecast: Optional[Decimal]
    projected_cost: Optional[Decimal]
    actual_cap_status: CapStatus
    projected_cap_status: CapStatus
    flags: Tuple[str, ...]
    actual_observed_at: Optional[int] = None
    actual_recorded_at: Optional[int] = None
    forecast_based_on_observed_at: Optional[int] = None
    forecast_based_on_recorded_at: Optional[int] = None
    actual_evidence_fingerprint: Optional[str] = None
    forecast_based_on_evidence_fingerprint: Optional[str] = None


@dataclass(frozen=True)
class CostEvaluationResult:
    evaluations: Tuple[CapEvaluation, ...]
    complete: bool
    all_within_cap: Optional[bool]
    flags: Tuple[str, ...]
    scope_task_ids: Tuple[str, ...]
    global_scope: bool


# ---------------------------------------------------------------------------
# Deterministisk sammanställning
# ---------------------------------------------------------------------------


def _series_sort(series: SeriesKey) -> Tuple[str, str, str, str, str]:
    return (
        series.metric.value,
        series.basis.value,
        series.phase.value,
        series.unit,
        series.pricing.value,
    )


def _observation_sort(observation: Observation) -> Tuple[object, ...]:
    return (
        observation.observation_id,
        observation.task_id,
        _series_sort(observation.series),
        observation.observed_at,
        observation.recorded_at,
        observation.source,
        observation.verified,
        observation.value is None,
        str(observation.value),
    )


def _version(record: object) -> Tuple[int, int, str]:
    return (
        getattr(record, "observed_at"),
        getattr(record, "recorded_at"),
        getattr(record, "observation_id", ""),
    )


def _cost_version(record: object, id_attribute: str) -> Tuple[int, int, str]:
    return (
        getattr(record, "observed_at"),
        getattr(record, "recorded_at"),
        getattr(record, id_attribute),
    )


def _aggregate_sort(aggregate: Aggregate) -> Tuple[object, ...]:
    return (
        aggregate.scope,
        aggregate.scope_id,
        aggregate.metric.value,
        aggregate.basis.value,
        aggregate.phase.value if aggregate.phase is not None else "",
        aggregate.unit,
        aggregate.pricing.value,
    )


def _evidence_version(
    components: Sequence[Aggregate],
) -> Tuple[Optional[int], Optional[int]]:
    versions = [
        (component.evidence_observed_at, component.evidence_recorded_at)
        for component in components
        if component.evidence_observed_at is not None
        and component.evidence_recorded_at is not None
    ]
    return max(versions) if versions else (None, None)  # type: ignore[return-value]


def _canonical_decimal(value: Optional[Decimal]) -> Optional[str]:
    if value is None:
        return None
    if value == 0:
        return "0e0"
    parts = value.as_tuple()
    digits = list(parts.digits)
    exponent = parts.exponent
    while len(digits) > 1 and digits[-1] == 0:
        digits.pop()
        exponent += 1
    coefficient = "".join(str(digit) for digit in digits)
    return f"{'-' if parts.sign else ''}{coefficient}e{exponent}"


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _sorted_evidence(
    observations: Sequence[Observation],
) -> Tuple[Observation, ...]:
    return tuple(sorted(observations, key=_observation_sort))


def _series_payload(series: SeriesKey) -> Dict[str, str]:
    return {
        "metric": series.metric.value,
        "basis": series.basis.value,
        "phase": series.phase.value,
        "unit": series.unit,
        "pricing": series.pricing.value,
    }


def _make_evidence_fingerprint(
    scope: str,
    scope_id: str,
    metric: Metric,
    basis: Basis,
    phase: Optional[Phase],
    unit: str,
    pricing: Pricing,
    observations: Sequence[Observation],
) -> str:
    observation_payloads = [
        {
            "scope": scope,
            "scope_id": scope_id,
            "observation_id": observation.observation_id,
            "task_id": observation.task_id,
            "source": observation.source,
            "series": _series_payload(observation.series),
            "value": _canonical_decimal(observation.value),
            "verified": observation.verified,
            "observed_at": observation.observed_at,
            "recorded_at": observation.recorded_at,
        }
        for observation in observations
    ]
    observation_payloads.sort(key=_canonical_json)
    payload = {
        "algorithm": "sha256-canonical-json-v1",
        "scope": scope,
        "scope_id": scope_id,
        "series": {
            "metric": metric.value,
            "basis": basis.value,
            "phase": phase.value if phase is not None else None,
            "unit": unit,
            "pricing": pricing.value,
        },
        "observations": observation_payloads,
    }
    return hashlib.sha256(
        _canonical_json(payload).encode("utf-8")
    ).hexdigest()


class ResourceCompiler:
    """Ren, deterministisk sammanställning utan sidoeffekter."""

    def compile(
        self,
        task_specs: Sequence[TaskSpec],
        observations: Sequence[Observation],
    ) -> CompileResult:
        if not isinstance(task_specs, Sequence) or not isinstance(observations, Sequence):
            raise ValueError("task_specs och observations måste vara sekvenser")
        if any(type(spec) is not TaskSpec for spec in task_specs):
            raise ValueError("task_specs får endast innehålla TaskSpec")
        if any(type(observation) is not Observation for observation in observations):
            raise ValueError("observations får endast innehålla Observation")

        specs = sorted(task_specs, key=lambda spec: spec.task_id)
        task_ids = [spec.task_id for spec in specs]
        if len(set(task_ids)) != len(task_ids):
            raise ValueError("task_id får inte deklareras två gånger")
        expected_by_task = {spec.task_id: set(spec.expected_series) for spec in specs}
        expected_pairs = {
            (spec.task_id, series)
            for spec in specs
            for series in spec.expected_series
        }

        indexed_observations = list(enumerate(observations))
        indexed_observations.sort(key=lambda item: (_observation_sort(item[1]), item[0]))
        view_flags: Dict[int, Set[str]] = {index: set() for index, _ in indexed_observations}
        result_flags: Set[str] = set()
        if not specs:
            result_flags.add(EMPTY_PROJECT)

        # Gruppera ID:n först. Exakta dubbletter är idempotenta, avvikande
        # innehåll under samma ID är en konflikt och aldrig ett nytt mätvärde.
        by_id: Dict[str, List[Tuple[int, Observation]]] = {}
        for index, observation in indexed_observations:
            by_id.setdefault(observation.observation_id, []).append((index, observation))

        first_index_by_id: Dict[str, int] = {}
        unique_candidates: List[Observation] = []
        conflicted_series: Set[Tuple[str, SeriesKey]] = set()
        for observation_id, group in sorted(by_id.items()):
            distinct = {observation for _, observation in group}
            first_index, first_observation = group[0]
            first_index_by_id[observation_id] = first_index
            if len(distinct) != 1:
                result_flags.add(ID_CONFLICT)
                for index, observation in group:
                    view_flags[index].add(ID_CONFLICT)
                    pair = (observation.task_id, observation.series)
                    if pair in expected_pairs:
                        conflicted_series.add(pair)
                continue
            unique_candidates.append(first_observation)
            for index, _ in group[1:]:
                view_flags[index].add(DUPLICATE_IGNORED)
                result_flags.add(DUPLICATE_IGNORED)

        for index, observation in indexed_observations:
            if not observation.verified:
                view_flags[index].add(UNVERIFIED_OBSERVATION)
                result_flags.add(UNVERIFIED_OBSERVATION)
            if (observation.task_id, observation.series) not in expected_pairs:
                view_flags[index].add(UNDECLARED_SERIES)
                result_flags.add(UNDECLARED_SERIES)

        declared_candidates = [
            observation
            for observation in unique_candidates
            if (observation.task_id, observation.series) in expected_pairs
        ]

        # Värde- och verifieringskonflikter flaggas även i historiken. Vid aktuell
        # revision blockerar båda, oavsett ID- eller recorded_at-ordning.
        conflict_times: Dict[Tuple[str, SeriesKey], Set[int]] = {}
        verification_conflict_times: Dict[Tuple[str, SeriesKey], Set[int]] = {}
        by_series_time: Dict[Tuple[str, SeriesKey, int], List[Observation]] = {}
        for observation in declared_candidates:
            key = (
                observation.task_id,
                observation.series,
                observation.observed_at,
            )
            by_series_time.setdefault(key, []).append(observation)
        for (task_id, series, observed_at), group in sorted(
            by_series_time.items(),
            key=lambda item: (item[0][0], _series_sort(item[0][1]), item[0][2]),
        ):
            pair = (task_id, series)
            value_conflict = len({observation.value for observation in group}) > 1
            verification_conflict = len({
                observation.verified for observation in group
            }) > 1
            if not value_conflict and not verification_conflict:
                continue
            if value_conflict:
                result_flags.add(CONFLICTING_OBSERVATIONS)
                conflict_times.setdefault(pair, set()).add(observed_at)
            if verification_conflict:
                result_flags.add(CONFLICTING_VERIFICATION)
                verification_conflict_times.setdefault(pair, set()).add(observed_at)
            for observation in group:
                for index, candidate in indexed_observations:
                    if candidate.observation_id != observation.observation_id:
                        continue
                    if value_conflict:
                        view_flags[index].add(CONFLICTING_OBSERVATIONS)
                    if verification_conflict:
                        view_flags[index].add(CONFLICTING_VERIFICATION)

        task_leaf: Dict[Tuple[str, SeriesKey], Aggregate] = {}
        selected_indices: Set[int] = set()
        for spec in specs:
            for series in sorted(spec.expected_series, key=_series_sort):
                pair = (spec.task_id, series)
                candidates = [
                    observation
                    for observation in declared_candidates
                    if (observation.task_id, observation.series) == pair
                ]
                flags: Set[str] = set()
                selected: Optional[Observation] = None
                value: Optional[Decimal] = None
                if pair in conflicted_series:
                    status = ValueStatus.CONFLICT
                    flags.add(ID_CONFLICT)
                elif not candidates:
                    status = ValueStatus.MISSING
                    flags.add(MISSING_SERIES)
                else:
                    latest = max(candidates, key=_version)
                    current_value_conflict = (
                        latest.observed_at in conflict_times.get(pair, set())
                    )
                    current_verification_conflict = (
                        latest.observed_at
                        in verification_conflict_times.get(pair, set())
                    )
                    current_conflict = (
                        current_value_conflict or current_verification_conflict
                    )
                    if current_value_conflict:
                        flags.add(CONFLICTING_OBSERVATIONS)
                    if current_verification_conflict:
                        flags.add(CONFLICTING_VERIFICATION)
                    if current_conflict:
                        status = ValueStatus.CONFLICT
                    elif not latest.verified:
                        status = ValueStatus.UNVERIFIED
                        flags.add(UNVERIFIED_LATEST)
                    else:
                        selected = latest
                        selected_indices.add(first_index_by_id[latest.observation_id])
                        if latest.value is None:
                            status = ValueStatus.UNKNOWN
                            flags.add(UNKNOWN_VALUE)
                        else:
                            status = ValueStatus.OK
                            value = latest.value
                    earlier_conflicts = [
                        moment
                        for moment in (
                            conflict_times.get(pair, set())
                            | verification_conflict_times.get(pair, set())
                        )
                        if moment < latest.observed_at
                    ]
                    if earlier_conflicts:
                        flags.add(HISTORICAL_CONFLICT)
                result_flags.update(flags)
                evidence_observations = (selected,) if selected is not None else ()
                evidence_fingerprint = (
                    _make_evidence_fingerprint(
                        "task", spec.task_id, series.metric, series.basis,
                        series.phase, series.unit, series.pricing,
                        evidence_observations,
                    )
                    if status == ValueStatus.OK
                    and value is not None
                    and selected is not None
                    else None
                )
                task_leaf[pair] = Aggregate(
                    scope="task",
                    scope_id=spec.task_id,
                    metric=series.metric,
                    basis=series.basis,
                    phase=series.phase,
                    unit=series.unit,
                    pricing=series.pricing,
                    value=value,
                    status=status,
                    expected_components=1,
                    complete_components=(
                        1
                        if status == ValueStatus.OK
                        and value is not None
                        and evidence_fingerprint is not None
                        else 0
                    ),
                    observation_ids=(selected.observation_id,) if selected else (),
                    flags=tuple(sorted(flags)),
                    evidence_observed_at=selected.observed_at if selected else None,
                    evidence_recorded_at=selected.recorded_at if selected else None,
                    evidence_fingerprint=evidence_fingerprint,
                    evidence_observations=evidence_observations,
                )

        observation_views = tuple(
            ObservationView(
                observation=observation,
                selected=index in selected_indices,
                flags=tuple(sorted(view_flags[index])),
            )
            for index, observation in indexed_observations
        )

        # Projektleaf byggs endast från uppgifter som uttryckligen förväntar
        # serien. Övriga uppgifter är inte nollor och räknas inte in.
        project_leaf: Dict[SeriesKey, Aggregate] = {}
        all_expected_series = sorted(
            {series for spec in specs for series in spec.expected_series},
            key=_series_sort,
        )
        for series in all_expected_series:
            components = [
                task_leaf[(spec.task_id, series)]
                for spec in specs
                if series in expected_by_task[spec.task_id]
            ]
            complete_components = sum(component.complete for component in components)
            flags = {
                f"{component.scope_id}:{component.status.value}"
                for component in components
                if not component.complete
            }
            if complete_components == len(components):
                value: Optional[Decimal] = _exact_sum([
                    component.value
                    for component in components
                    if component.value is not None
                ])
                status = ValueStatus.OK
            else:
                value = None
                status = ValueStatus.INCOMPLETE
            evidence_observations = _sorted_evidence([
                observation
                for component in components
                for observation in component.evidence_observations
            ])
            evidence_fingerprint = (
                _make_evidence_fingerprint(
                    "project", "*", series.metric, series.basis, series.phase,
                    series.unit, series.pricing, evidence_observations,
                )
                if status == ValueStatus.OK and value is not None
                else None
            )
            evidence_observed_at, evidence_recorded_at = _evidence_version(components)
            result_flags.update(flags)
            aggregate = Aggregate(
                scope="project",
                scope_id="*",
                metric=series.metric,
                basis=series.basis,
                phase=series.phase,
                unit=series.unit,
                pricing=series.pricing,
                value=value,
                status=status,
                expected_components=len(components),
                complete_components=complete_components,
                observation_ids=tuple(sorted({
                    observation_id
                    for component in components
                    for observation_id in component.observation_ids
                })),
                flags=tuple(sorted(flags)),
                evidence_observed_at=evidence_observed_at,
                evidence_recorded_at=evidence_recorded_at,
                evidence_fingerprint=evidence_fingerprint,
                evidence_observations=evidence_observations,
            )
            project_leaf[series] = aggregate

        leaf_aggregates = sorted(
            list(task_leaf.values()) + list(project_leaf.values()),
            key=_aggregate_sort,
        )
        mixed_unit_groups = self._mixed_unit_groups(specs)
        derived_totals = self._derived_totals(
            leaf_aggregates, result_flags, mixed_unit_groups
        )
        if mixed_unit_groups:
            result_flags.add(MIXED_UNITS)
        complete = (
            bool(specs)
            and bool(task_leaf)
            and all(aggregate.complete for aggregate in task_leaf.values())
            and not (result_flags & BLOCKING_COMPILE_FLAGS)
        )
        return CompileResult(
            observation_views=observation_views,
            leaf_aggregates=tuple(leaf_aggregates),
            derived_totals=tuple(derived_totals),
            flags=tuple(sorted(result_flags)),
            complete=complete,
        )

    @staticmethod
    def _derived_totals(
        leaf_aggregates: Sequence[Aggregate],
        result_flags: Set[str],
        mixed_unit_groups: Set[Tuple[str, str, Metric, Basis, Pricing]],
    ) -> List[Aggregate]:
        groups: Dict[Tuple[str, str, Metric, Basis, str, Pricing], List[Aggregate]] = {}
        for aggregate in leaf_aggregates:
            key = (
                aggregate.scope,
                aggregate.scope_id,
                aggregate.metric,
                aggregate.basis,
                aggregate.unit,
                aggregate.pricing,
            )
            groups.setdefault(key, []).append(aggregate)

        totals: List[Aggregate] = []
        for key in sorted(
            groups,
            key=lambda item: (
                item[0], item[1], item[2].value, item[3].value, item[4], item[5].value
            ),
        ):
            if (key[0], key[1], key[2], key[3], key[5]) in mixed_unit_groups:
                continue
            components = sorted(
                groups[key],
                key=lambda aggregate: aggregate.phase.value if aggregate.phase else "",
            )
            complete_components = sum(component.complete for component in components)
            flags = {
                f"{component.phase.value if component.phase else 'unknown'}:{component.status.value}"
                for component in components
                if not component.complete
            }
            if complete_components == len(components):
                value: Optional[Decimal] = _exact_sum([
                    component.value
                    for component in components
                    if component.value is not None
                ])
                status = ValueStatus.OK
            else:
                value = None
                status = ValueStatus.INCOMPLETE
            evidence_observations = _sorted_evidence([
                observation
                for component in components
                for observation in component.evidence_observations
            ])
            evidence_fingerprint = (
                _make_evidence_fingerprint(
                    key[0], key[1], key[2], key[3], None, key[4], key[5],
                    evidence_observations,
                )
                if status == ValueStatus.OK and value is not None
                else None
            )
            evidence_observed_at, evidence_recorded_at = _evidence_version(components)
            result_flags.update(flags)
            totals.append(Aggregate(
                scope=key[0],
                scope_id=key[1],
                metric=key[2],
                basis=key[3],
                phase=None,
                unit=key[4],
                pricing=key[5],
                value=value,
                status=status,
                expected_components=len(components),
                complete_components=complete_components,
                observation_ids=tuple(sorted({
                    observation_id
                    for component in components
                    for observation_id in component.observation_ids
                })),
                flags=tuple(sorted(flags)),
                evidence_observed_at=evidence_observed_at,
                evidence_recorded_at=evidence_recorded_at,
                evidence_fingerprint=evidence_fingerprint,
                evidence_observations=evidence_observations,
            ))
        return sorted(totals, key=_aggregate_sort)

    @staticmethod
    def _mixed_unit_groups(
        specs: Sequence[TaskSpec],
    ) -> Set[Tuple[str, str, Metric, Basis, Pricing]]:
        groups: Dict[Tuple[str, str, Metric, Basis, Pricing], Set[str]] = {}
        for spec in specs:
            for series in spec.expected_series:
                for scope, scope_id in (("task", spec.task_id), ("project", "*")):
                    key = (
                        scope,
                        scope_id,
                        series.metric,
                        series.basis,
                        series.pricing,
                    )
                    groups.setdefault(key, set()).add(series.unit)
        return {
            key for key, units in groups.items()
            if len(units) > 1
        }


# ---------------------------------------------------------------------------
# Ägargodkända tak och prognoser, endast utvärdering
# ---------------------------------------------------------------------------


def _cost_key(record: object) -> Tuple[str, str, Pricing]:
    return (
        getattr(record, "task_id"),
        getattr(record, "currency"),
        getattr(record, "pricing"),
    )


def _cost_conflict_value(record: object, value_attribute: str) -> Tuple[object, ...]:
    value: Tuple[object, ...] = (
        getattr(record, value_attribute),
        getattr(record, "approval"),
    )
    if value_attribute == "remaining_cost":
        value += (
            getattr(record, "based_on_observed_at"),
            getattr(record, "based_on_recorded_at"),
        )
    return value


def _select_latest_cost_record(
    records: Sequence[object],
    id_attribute: str,
    value_attribute: str,
) -> Tuple[
    Dict[Tuple[str, str, Pricing], Tuple[object, Set[str]]],
    bool,
]:
    grouped: Dict[Tuple[str, str, Pricing], List[object]] = {}
    global_by_id: Dict[str, List[object]] = {}
    for record in records:
        grouped.setdefault(_cost_key(record), []).append(record)
        global_by_id.setdefault(getattr(record, id_attribute), []).append(record)

    conflicted_ids = {
        record_id
        for record_id, group in global_by_id.items()
        if len(set(group)) != 1
    }
    selected: Dict[Tuple[str, str, Pricing], Tuple[object, Set[str]]] = {}
    for key, group in sorted(grouped.items()):
        flags: Set[str] = set()
        by_id: Dict[str, List[object]] = {}
        for record in group:
            by_id.setdefault(getattr(record, id_attribute), []).append(record)
        unique: List[object] = []
        invalid_id = False
        for record_id, id_group in sorted(by_id.items()):
            if record_id in conflicted_ids:
                flags.add(ID_CONFLICT)
                invalid_id = True
            else:
                unique.append(id_group[0])
                if len(id_group) > 1:
                    flags.add(DUPLICATE_IGNORED)
        latest = max(
            group,
            key=lambda record: (
                _cost_version(record, id_attribute),
                repr(record),
            ),
        )
        if not latest.approval.verified:
            flags.add(UNVERIFIED_APPROVAL)
        if invalid_id:
            selected[key] = (latest, flags)
            continue
        conflict_times: Set[int] = set()
        for moment in {record.observed_at for record in unique}:
            at_moment = [
                record for record in unique if record.observed_at == moment
            ]
            if len({
                _cost_conflict_value(record, value_attribute)
                for record in at_moment
            }) > 1:
                conflict_times.add(moment)
        if latest.observed_at in conflict_times:
            flags.add(CONFLICTING_APPROVALS)
        if any(moment < latest.observed_at for moment in conflict_times):
            flags.add(HISTORICAL_CONFLICT)
        selected[key] = (latest, flags)
    return selected, bool(conflicted_ids)


def _cap_status(value: Optional[Decimal], cap: Optional[Decimal]) -> CapStatus:
    if value is None or cap is None:
        return CapStatus.UNKNOWN
    return CapStatus.EXCEEDED if value > cap else CapStatus.WITHIN_CAP


def evaluate_cost_caps(
    compile_result: CompileResult,
    caps: Sequence[CostCap],
    forecasts: Sequence[CostForecast],
    task_ids: Optional[Sequence[str]] = None,
) -> CostEvaluationResult:
    """Utvärderar tak globalt eller i en uttrycklig scope, aldrig godkännande."""
    if type(compile_result) is not CompileResult:
        raise ValueError("compile_result måste vara CompileResult")
    if not isinstance(caps, Sequence) or not isinstance(forecasts, Sequence):
        raise ValueError("caps och forecasts måste vara sekvenser")
    if any(type(cap) is not CostCap for cap in caps):
        raise ValueError("caps får endast innehålla CostCap")
    if any(type(forecast) is not CostForecast for forecast in forecasts):
        raise ValueError("forecasts får endast innehålla CostForecast")

    declared_task_ids = tuple(sorted({
        aggregate.scope_id
        for aggregate in compile_result.leaf_aggregates
        if aggregate.scope == "task"
    }))
    global_scope = task_ids is None
    if task_ids is None:
        scope_task_ids = declared_task_ids
    else:
        if (
            not isinstance(task_ids, Sequence)
            or isinstance(task_ids, (str, bytes))
            or not task_ids
        ):
            raise ValueError("task_ids måste vara en icke-tom sekvens eller None")
        if any(not isinstance(task_id, str) for task_id in task_ids):
            raise ValueError("task_ids får endast innehålla text")
        for task_id in task_ids:
            _text(task_id, "task_id")
        if len(set(task_ids)) != len(task_ids):
            raise ValueError("task_ids får inte innehålla dubbletter")
        unknown = set(task_ids) - set(declared_task_ids)
        if unknown:
            raise ValueError(f"Okända task_ids i scope: {sorted(unknown)}")
        scope_task_ids = tuple(sorted(task_ids))

    selected_caps, cap_id_conflict = _select_latest_cost_record(
        caps, "cap_id", "amount"
    )
    selected_forecasts, forecast_id_conflict = _select_latest_cost_record(
        forecasts, "forecast_id", "remaining_cost"
    )
    records_valid = not (cap_id_conflict or forecast_id_conflict)
    all_flags: Set[str] = set(compile_result.flags)
    if not records_valid:
        all_flags.add(ID_CONFLICT)
    if any(
        key[0] not in declared_task_ids
        for key in tuple(selected_caps) + tuple(selected_forecasts)
    ):
        records_valid = False
        all_flags.add(UNDECLARED_COST_RECORD)

    caps_in_scope = {
        key: value for key, value in selected_caps.items()
        if key[0] in scope_task_ids
    }
    forecasts_in_scope = {
        key: value for key, value in selected_forecasts.items()
        if key[0] in scope_task_ids
    }
    actual_totals = {
        (aggregate.scope_id, aggregate.unit, aggregate.pricing): aggregate
        for aggregate in compile_result.derived_totals
        if aggregate.scope == "task"
        and aggregate.scope_id in scope_task_ids
        and aggregate.metric == Metric.COST
        and aggregate.basis == Basis.ACTUAL
        and aggregate.phase is None
    }
    required_actual_keys = {
        (aggregate.scope_id, aggregate.unit, aggregate.pricing)
        for aggregate in compile_result.leaf_aggregates
        if aggregate.scope == "task"
        and aggregate.scope_id in scope_task_ids
        and aggregate.metric == Metric.COST
        and aggregate.basis == Basis.ACTUAL
    }
    evaluation_keys = (
        required_actual_keys
        | set(caps_in_scope)
        | set(forecasts_in_scope)
    )
    evidence_ok = compile_result.complete and not compile_result.has_conflicts
    coverage_complete = True
    for task_id in scope_task_ids:
        if not any(key[0] == task_id for key in evaluation_keys):
            coverage_complete = False
            all_flags.add(INCOMPLETE_BUDGET_COVERAGE)

    evaluations: List[CapEvaluation] = []
    invalid_record_flags = {
        ID_CONFLICT,
        UNVERIFIED_APPROVAL,
        CONFLICTING_APPROVALS,
        HISTORICAL_CONFLICT,
    }
    for key in sorted(
        evaluation_keys,
        key=lambda item: (item[0], item[1], item[2].value),
    ):
        task_id, currency, pricing = key
        flags: Set[str] = set(compile_result.flags)
        cap: Optional[CostCap] = None
        cap_amount: Optional[Decimal] = None
        cap_entry = caps_in_scope.get(key)
        if cap_entry is None:
            flags.add(MISSING_CAP)
            if key in required_actual_keys:
                coverage_complete = False
                flags.add(INCOMPLETE_BUDGET_COVERAGE)
        else:
            cap, cap_flags = cap_entry
            flags.update(cap_flags)
            if records_valid and not (flags & invalid_record_flags):
                cap_amount = cap.amount

        actual_aggregate = actual_totals.get(key)
        actual_cost: Optional[Decimal] = None
        actual_observed_at: Optional[int] = None
        actual_recorded_at: Optional[int] = None
        actual_evidence_fingerprint: Optional[str] = None
        if not evidence_ok:
            flags.add(ACTUAL_COST_INCOMPLETE)
        elif actual_aggregate is None:
            flags.add(MISSING_ACTUAL_COST)
        elif actual_aggregate.complete:
            actual_cost = actual_aggregate.value
            actual_observed_at = actual_aggregate.evidence_observed_at
            actual_recorded_at = actual_aggregate.evidence_recorded_at
            actual_evidence_fingerprint = actual_aggregate.evidence_fingerprint
        else:
            flags.add(ACTUAL_COST_INCOMPLETE)

        forecast: Optional[CostForecast] = None
        remaining: Optional[Decimal] = None
        forecast_valid = False
        forecast_entry = forecasts_in_scope.get(key)
        if forecast_entry is None:
            flags.add(MISSING_FORECAST)
        else:
            forecast, forecast_flags = forecast_entry
            flags.update(forecast_flags)
            forecast_valid = (
                records_valid
                and evidence_ok
                and not (flags & invalid_record_flags)
            )
            basis = (
                forecast.based_on_observed_at,
                forecast.based_on_recorded_at,
            )
            forecast_fingerprint = forecast.based_on_evidence_fingerprint
            if (
                basis[0] is None
                or basis[1] is None
                or forecast_fingerprint is None
            ):
                flags.add(UNBOUND_FORECAST)
                forecast_valid = False
            elif actual_cost is not None:
                actual_version = (actual_observed_at, actual_recorded_at)
                if (
                    actual_version[0] is None
                    or actual_version[1] is None
                    or actual_evidence_fingerprint is None
                ):
                    flags.add(ACTUAL_COST_INCOMPLETE)
                    forecast_valid = False
                elif basis < actual_version:
                    flags.add(STALE_FORECAST)
                    forecast_valid = False
                elif basis > actual_version:
                    flags.add(FORECAST_REVISION_MISMATCH)
                    forecast_valid = False
                elif forecast_fingerprint != actual_evidence_fingerprint:
                    flags.add(EVIDENCE_FINGERPRINT_MISMATCH)
                    forecast_valid = False
            if forecast_valid:
                remaining = forecast.remaining_cost
                if remaining is None:
                    flags.add(UNKNOWN_FORECAST)

        projected = (
            _exact_sum([actual_cost, remaining])
            if actual_cost is not None and remaining is not None and forecast_valid
            else None
        )
        actual_status = _cap_status(actual_cost, cap_amount)
        projected_status = _cap_status(projected, cap_amount)
        if actual_status == CapStatus.EXCEEDED:
            flags.add(ACTUAL_CAP_EXCEEDED)
        if projected_status == CapStatus.EXCEEDED:
            flags.add(PROJECTED_CAP_EXCEEDED)
        all_flags.update(flags)
        evaluations.append(CapEvaluation(
            cap_id=cap.cap_id if cap is not None else None,
            task_id=task_id,
            currency=currency,
            pricing=pricing,
            cap_amount=cap_amount,
            actual_cost=actual_cost,
            remaining_forecast=remaining if forecast_valid else None,
            projected_cost=projected,
            actual_cap_status=actual_status,
            projected_cap_status=projected_status,
            flags=tuple(sorted(flags)),
            actual_observed_at=actual_observed_at,
            actual_recorded_at=actual_recorded_at,
            forecast_based_on_observed_at=(
                forecast.based_on_observed_at if forecast is not None else None
            ),
            forecast_based_on_recorded_at=(
                forecast.based_on_recorded_at if forecast is not None else None
            ),
            actual_evidence_fingerprint=actual_evidence_fingerprint,
            forecast_based_on_evidence_fingerprint=(
                forecast.based_on_evidence_fingerprint
                if forecast is not None
                else None
            ),
        ))

    evaluations.sort(key=lambda evaluation: (
        evaluation.task_id,
        evaluation.currency,
        evaluation.pricing.value,
        evaluation.cap_id or "",
    ))
    complete = (
        bool(evaluations)
        and evidence_ok
        and records_valid
        and coverage_complete
        and all(
            evaluation.cap_amount is not None
            and evaluation.actual_cost is not None
            and evaluation.projected_cost is not None
            for evaluation in evaluations
        )
    )
    if not coverage_complete:
        all_flags.add(INCOMPLETE_BUDGET_COVERAGE)
    statuses = [
        status
        for evaluation in evaluations
        for status in (evaluation.actual_cap_status, evaluation.projected_cap_status)
    ]
    if any(status == CapStatus.EXCEEDED for status in statuses):
        all_within: Optional[bool] = False
    elif (
        not evaluations
        or not complete
        or any(status == CapStatus.UNKNOWN for status in statuses)
    ):
        all_within = None
    else:
        all_within = True
    return CostEvaluationResult(
        evaluations=tuple(evaluations),
        complete=complete,
        all_within_cap=all_within,
        flags=tuple(sorted(all_flags)),
        scope_task_ids=scope_task_ids,
        global_scope=global_scope,
    )


# ---------------------------------------------------------------------------
# Uttryckliga spärrar: finns ingen verklig operation bakom dessa anrop
# ---------------------------------------------------------------------------


def recommend_ai_model(*args: object, **kwargs: object) -> None:
    raise UnsupportedOperationError(
        "AI-modell får inte rekommenderas eller väljas av denna prototyp"
    )


def approve_cost(*args: object, **kwargs: object) -> None:
    raise UnsupportedOperationError(
        "Prototypen kan inte godkänna kostnader; externt ägarbeslut krävs"
    )


def activate_development_task(*args: object, **kwargs: object) -> None:
    raise UnsupportedOperationError(
        "Prototypen kan inte aktivera någon utvecklingsuppgift"
    )


# ---------------------------------------------------------------------------
# Syntetiska unittest-testfall
# ---------------------------------------------------------------------------


def S(
    metric: Metric = Metric.TIME,
    basis: Basis = Basis.ACTUAL,
    phase: Phase = Phase.DEVELOPMENT,
    unit: Optional[str] = None,
    pricing: Pricing = Pricing.NOT_APPLICABLE,
) -> SeriesKey:
    if unit is None:
        unit = "SEK" if metric == Metric.COST else "token" if metric == Metric.TOKENS else "hour"
    if metric == Metric.COST and pricing == Pricing.NOT_APPLICABLE:
        pricing = Pricing.USAGE_API
    return SeriesKey(metric, basis, phase, unit, pricing)


def O(
    observation_id: str,
    task_id: str,
    series: SeriesKey,
    value: object,
    verified: bool = True,
    observed_at: int = 1,
    recorded_at: int = 1,
    source: str = "synthetic",
) -> Observation:
    return Observation(
        observation_id, task_id, series, value, verified,
        observed_at, recorded_at, source,
    )


def spec(task_id: str, *series: SeriesKey) -> TaskSpec:
    return TaskSpec(task_id, tuple(series))


def leaf(result: CompileResult, task_id: str, series: SeriesKey) -> Aggregate:
    return next(
        aggregate
        for aggregate in result.leaf_aggregates
        if aggregate.scope == "task"
        and aggregate.scope_id == task_id
        and aggregate.metric == series.metric
        and aggregate.basis == series.basis
        and aggregate.phase == series.phase
        and aggregate.unit == series.unit
        and aggregate.pricing == series.pricing
    )


def project_leaf(result: CompileResult, series: SeriesKey) -> Aggregate:
    return next(
        aggregate
        for aggregate in result.leaf_aggregates
        if aggregate.scope == "project"
        and aggregate.metric == series.metric
        and aggregate.basis == series.basis
        and aggregate.phase == series.phase
        and aggregate.unit == series.unit
        and aggregate.pricing == series.pricing
    )


def total(
    result: CompileResult,
    scope: str,
    scope_id: str,
    metric: Metric,
    basis: Basis,
    unit: str,
    pricing: Pricing,
) -> Aggregate:
    return next(
        aggregate
        for aggregate in result.derived_totals
        if aggregate.scope == scope
        and aggregate.scope_id == scope_id
        and aggregate.metric == metric
        and aggregate.basis == basis
        and aggregate.unit == unit
        and aggregate.pricing == pricing
    )


AUTO_FINGERPRINT = object()


class RecordingCompiler:
    """Testadapter som gör senaste kompilat tillgängligt för prognoshelpers."""

    def __init__(self, owner: object) -> None:
        self.owner = owner
        self.delegate = ResourceCompiler()

    def compile(
        self,
        task_specs: Sequence[TaskSpec],
        observations: Sequence[Observation],
    ) -> CompileResult:
        result = self.delegate.compile(task_specs, observations)
        setattr(self.owner, "_last_compile_result", result)
        return result


class ForecastTestHelper:
    def _current_evidence_fingerprint(self, task_id: str) -> Optional[str]:
        result = getattr(self, "_last_compile_result", None)
        if type(result) is not CompileResult:
            return None
        for aggregate in result.derived_totals:
            if (
                aggregate.scope == "task"
                and aggregate.scope_id == task_id
                and aggregate.metric == Metric.COST
                and aggregate.basis == Basis.ACTUAL
                and aggregate.phase is None
                and aggregate.unit == "SEK"
                and aggregate.pricing == Pricing.USAGE_API
            ):
                return aggregate.evidence_fingerprint
        return None

    def _resolve_evidence_fingerprint(
        self,
        task_id: str,
        value: object,
    ) -> Optional[str]:
        if value is AUTO_FINGERPRINT:
            return self._current_evidence_fingerprint(task_id)
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("Testfingerprint måste vara text eller None")
        return value


class ResourceCompilerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.compiler = ResourceCompiler()

    def test_01_verified_zero_and_unknown_are_distinct(self) -> None:
        zero = S(phase=Phase.DEVELOPMENT)
        unknown = S(phase=Phase.REVIEW)
        result = self.compiler.compile(
            [spec("T", zero, unknown)],
            [O("zero", "T", zero, 0), O("unknown", "T", unknown, None)],
        )
        self.assertEqual(leaf(result, "T", zero).value, Decimal("0"))
        self.assertEqual(leaf(result, "T", zero).status, ValueStatus.OK)
        self.assertIsNone(leaf(result, "T", unknown).value)
        self.assertEqual(leaf(result, "T", unknown).status, ValueStatus.UNKNOWN)
        derived = total(result, "task", "T", Metric.TIME, Basis.ACTUAL, "hour", Pricing.NOT_APPLICABLE)
        self.assertIsNone(derived.value)
        self.assertEqual(derived.status, ValueStatus.INCOMPLETE)

    def test_02_estimated_and_actual_time_are_separate(self) -> None:
        estimated = S(basis=Basis.ESTIMATED)
        actual = S(basis=Basis.ACTUAL)
        result = self.compiler.compile(
            [spec("T", estimated, actual)],
            [O("est", "T", estimated, 2), O("act", "T", actual, 3)],
        )
        self.assertEqual(leaf(result, "T", estimated).value, Decimal("2"))
        self.assertEqual(leaf(result, "T", actual).value, Decimal("3"))

    def test_03_estimated_and_actual_tokens_are_separate(self) -> None:
        estimated = S(Metric.TOKENS, Basis.ESTIMATED, Phase.UNALLOCATED)
        actual = S(Metric.TOKENS, Basis.ACTUAL, Phase.UNALLOCATED)
        result = self.compiler.compile(
            [spec("T", estimated, actual)],
            [O("est", "T", estimated, 100), O("act", "T", actual, 120)],
        )
        self.assertEqual(leaf(result, "T", estimated).value, Decimal("100"))
        self.assertEqual(leaf(result, "T", actual).value, Decimal("120"))

    def test_04_estimated_and_actual_cost_are_separate(self) -> None:
        estimated = S(Metric.COST, Basis.ESTIMATED, Phase.UNALLOCATED)
        actual = S(Metric.COST, Basis.ACTUAL, Phase.UNALLOCATED)
        result = self.compiler.compile(
            [spec("T", estimated, actual)],
            [O("est", "T", estimated, "10.25"), O("act", "T", actual, "12.50")],
        )
        self.assertEqual(leaf(result, "T", estimated).value, Decimal("10.25"))
        self.assertEqual(leaf(result, "T", actual).value, Decimal("12.50"))

    def test_05_subscription_and_usage_cost_are_separate(self) -> None:
        subscription = S(Metric.COST, phase=Phase.UNALLOCATED, pricing=Pricing.SUBSCRIPTION)
        usage = S(Metric.COST, phase=Phase.UNALLOCATED, pricing=Pricing.USAGE_API)
        result = self.compiler.compile(
            [spec("T", subscription, usage)],
            [O("sub", "T", subscription, 5), O("api", "T", usage, 7)],
        )
        self.assertEqual(leaf(result, "T", subscription).value, Decimal("5"))
        self.assertEqual(leaf(result, "T", usage).value, Decimal("7"))
        self.assertEqual(len(result.derived_totals), 4)  # task + project, per prismodell

    def test_06_time_phases_sum_only_when_complete(self) -> None:
        development = S(phase=Phase.DEVELOPMENT)
        review = S(phase=Phase.REVIEW)
        rework = S(phase=Phase.REWORK)
        result = self.compiler.compile(
            [spec("T", development, review, rework)],
            [
                O("dev", "T", development, 2),
                O("rev", "T", review, 1),
                O("rew", "T", rework, "0.5"),
            ],
        )
        derived = total(result, "task", "T", Metric.TIME, Basis.ACTUAL, "hour", Pricing.NOT_APPLICABLE)
        self.assertEqual(derived.value, Decimal("3.5"))
        self.assertEqual(derived.expected_components, 3)
        self.assertEqual(derived.complete_components, 3)

    def test_07_missing_phase_makes_total_incomplete(self) -> None:
        development = S(phase=Phase.DEVELOPMENT)
        review = S(phase=Phase.REVIEW)
        rework = S(phase=Phase.REWORK)
        result = self.compiler.compile(
            [spec("T", development, review, rework)],
            [O("dev", "T", development, 2), O("rev", "T", review, 1)],
        )
        self.assertEqual(leaf(result, "T", rework).status, ValueStatus.MISSING)
        derived = total(result, "task", "T", Metric.TIME, Basis.ACTUAL, "hour", Pricing.NOT_APPLICABLE)
        self.assertIsNone(derived.value)
        self.assertNotEqual(derived.value, Decimal("3"))

    def test_08_exact_duplicate_is_ignored(self) -> None:
        series = S()
        observation = O("same", "T", series, 5)
        result = self.compiler.compile([spec("T", series)], [observation, observation])
        self.assertEqual(leaf(result, "T", series).value, Decimal("5"))
        self.assertIn(DUPLICATE_IGNORED, result.flags)
        self.assertEqual(sum(view.selected for view in result.observation_views), 1)
        self.assertTrue(result.complete)

    def test_09_same_id_with_conflicting_payload_is_flagged(self) -> None:
        series = S()
        result = self.compiler.compile(
            [spec("T", series)],
            [O("same", "T", series, 5), O("same", "T", series, 6)],
        )
        self.assertIn(ID_CONFLICT, result.flags)
        self.assertTrue(result.has_conflicts)
        self.assertEqual(leaf(result, "T", series).status, ValueStatus.CONFLICT)
        self.assertFalse(result.complete)

    def test_10_conflicting_verified_values_block_total(self) -> None:
        series = S()
        result = self.compiler.compile(
            [spec("T", series)],
            [O("a", "T", series, 4), O("b", "T", series, 5)],
        )
        self.assertIn(CONFLICTING_OBSERVATIONS, result.flags)
        self.assertEqual(leaf(result, "T", series).status, ValueStatus.CONFLICT)
        self.assertIsNone(total(result, "task", "T", Metric.TIME, Basis.ACTUAL, "hour", Pricing.NOT_APPLICABLE).value)

    def test_11_newer_verified_replaces_older(self) -> None:
        series = S()
        result = self.compiler.compile(
            [spec("T", series)],
            [
                O("old", "T", series, 4, observed_at=1),
                O("new", "T", series, 6, observed_at=2),
            ],
        )
        self.assertEqual(leaf(result, "T", series).value, Decimal("6"))
        self.assertEqual(leaf(result, "T", series).observation_ids, ("new",))

    def test_12_older_observation_cannot_win_by_recorded_at(self) -> None:
        series = S()
        result = self.compiler.compile(
            [spec("T", series)],
            [
                O("old", "T", series, 4, observed_at=1, recorded_at=99),
                O("new", "T", series, 6, observed_at=2, recorded_at=1),
            ],
        )
        self.assertEqual(leaf(result, "T", series).value, Decimal("6"))

    def test_13_newer_unknown_blocks_old_value(self) -> None:
        series = S()
        result = self.compiler.compile(
            [spec("T", series)],
            [
                O("old", "T", series, 5, observed_at=1),
                O("new", "T", series, None, observed_at=2),
            ],
        )
        self.assertEqual(leaf(result, "T", series).status, ValueStatus.UNKNOWN)
        self.assertIsNone(leaf(result, "T", series).value)

    def test_14_newer_unverified_blocks_old_value(self) -> None:
        series = S()
        result = self.compiler.compile(
            [spec("T", series)],
            [
                O("old", "T", series, 5, observed_at=1),
                O("new", "T", series, 7, verified=False, observed_at=2),
            ],
        )
        self.assertEqual(leaf(result, "T", series).status, ValueStatus.UNVERIFIED)
        self.assertIn(UNVERIFIED_LATEST, result.flags)
        self.assertIsNone(leaf(result, "T", series).value)

    def test_15_historical_conflict_is_flagged_but_newer_verified_wins(self) -> None:
        series = S()
        result = self.compiler.compile(
            [spec("T", series)],
            [
                O("a", "T", series, 4, observed_at=1),
                O("b", "T", series, 5, observed_at=1),
                O("new", "T", series, 6, observed_at=2),
            ],
        )
        self.assertEqual(leaf(result, "T", series).value, Decimal("6"))
        self.assertIn(HISTORICAL_CONFLICT, leaf(result, "T", series).flags)
        self.assertTrue(result.has_conflicts)
        self.assertTrue(result.complete)

    def test_16_currencies_are_never_combined(self) -> None:
        sek = S(Metric.COST, phase=Phase.UNALLOCATED, unit="SEK")
        usd = S(Metric.COST, phase=Phase.UNALLOCATED, unit="USD")
        result = self.compiler.compile(
            [spec("T", sek, usd)],
            [O("sek", "T", sek, 10), O("usd", "T", usd, 20)],
        )
        self.assertEqual(leaf(result, "T", sek).value, Decimal("10"))
        self.assertEqual(leaf(result, "T", usd).value, Decimal("20"))
        self.assertIn(MIXED_UNITS, result.flags)
        self.assertFalse(any(aggregate.value == Decimal("30") for aggregate in result.derived_totals))
        self.assertFalse(result.complete)

    def test_17_time_units_are_never_combined(self) -> None:
        hours = S(unit="hour")
        minutes = S(unit="minute")
        result = self.compiler.compile(
            [spec("T", hours, minutes)],
            [O("h", "T", hours, 2), O("m", "T", minutes, 30)],
        )
        self.assertIn(MIXED_UNITS, result.flags)
        self.assertEqual(leaf(result, "T", hours).value, Decimal("2"))
        self.assertEqual(leaf(result, "T", minutes).value, Decimal("30"))
        self.assertFalse(any(aggregate.value == Decimal("32") for aggregate in result.derived_totals))

    def test_18_undeclared_observation_is_excluded_and_flagged(self) -> None:
        development = S(phase=Phase.DEVELOPMENT)
        review = S(phase=Phase.REVIEW)
        result = self.compiler.compile(
            [spec("T", development)],
            [O("dev", "T", development, 2), O("rev", "T", review, 1)],
        )
        self.assertIn(UNDECLARED_SERIES, result.flags)
        self.assertEqual(leaf(result, "T", development).value, Decimal("2"))
        self.assertFalse(result.complete)
        self.assertFalse(any(
            aggregate.scope == "task" and aggregate.phase == Phase.REVIEW
            for aggregate in result.leaf_aggregates
        ))

    def test_19_project_total_is_incomplete_when_any_task_is_incomplete(self) -> None:
        series = S()
        result = self.compiler.compile(
            [spec("A", series), spec("B", series)],
            [O("a", "A", series, 2)],
        )
        aggregate = project_leaf(result, series)
        self.assertIsNone(aggregate.value)
        self.assertEqual(aggregate.status, ValueStatus.INCOMPLETE)
        self.assertEqual(aggregate.expected_components, 2)
        self.assertEqual(aggregate.complete_components, 1)

    def test_20_deterministic_for_repeated_and_shuffled_input(self) -> None:
        development = S(phase=Phase.DEVELOPMENT)
        review = S(phase=Phase.REVIEW)
        specs = [spec("B", development), spec("A", development, review)]
        observations = [
            O("b", "B", development, 2),
            O("a-old", "A", development, 1, observed_at=1),
            O("a-new", "A", development, 3, observed_at=2),
            O("a-rev", "A", review, 0),
            O("a-new", "A", development, 3, observed_at=2),
        ]
        first = self.compiler.compile(specs, observations)
        second = self.compiler.compile(specs, observations)
        shuffled = self.compiler.compile(list(reversed(specs)), list(reversed(observations)))
        self.assertEqual(first, second)
        self.assertEqual(first, shuffled)

    def test_21_individual_observations_and_lineage_are_preserved(self) -> None:
        series = S()
        result = self.compiler.compile(
            [spec("T", series)],
            [
                O("old", "T", series, 1, observed_at=1),
                O("new", "T", series, 2, observed_at=2),
            ],
        )
        self.assertEqual(len(result.observation_views), 2)
        selected = [view.observation.observation_id for view in result.observation_views if view.selected]
        self.assertEqual(selected, ["new"])
        self.assertEqual(leaf(result, "T", series).observation_ids, ("new",))

    def test_22_verified_zero_is_included_in_project_sum(self) -> None:
        series = S()
        result = self.compiler.compile(
            [spec("A", series), spec("B", series)],
            [O("a", "A", series, 0), O("b", "B", series, 2)],
        )
        aggregate = project_leaf(result, series)
        self.assertEqual(aggregate.value, Decimal("2"))
        self.assertEqual(aggregate.complete_components, 2)
        self.assertTrue(aggregate.complete)

    def test_23_invalid_negative_and_nan_values_are_rejected(self) -> None:
        series = S()
        with self.assertRaises(ValueError):
            O("negative", "T", series, -1)
        with self.assertRaises(ValueError):
            O("nan", "T", series, "NaN")
        with self.assertRaises(ValueError):
            O("infinite", "T", series, "Infinity")

    def test_24_invalid_units_and_pricing_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            SeriesKey(Metric.COST, Basis.ACTUAL, Phase.UNALLOCATED, "SEK", Pricing.NOT_APPLICABLE)
        with self.assertRaises(ValueError):
            SeriesKey(Metric.TIME, Basis.ACTUAL, Phase.DEVELOPMENT, "hour", Pricing.USAGE_API)
        with self.assertRaises(ValueError):
            SeriesKey(Metric.COST, Basis.ACTUAL, Phase.UNALLOCATED, "SEK12", Pricing.USAGE_API)
        with self.assertRaises(ValueError):
            SeriesKey(Metric.TIME, Basis.ACTUAL, Phase.UNALLOCATED, "hour", Pricing.NOT_APPLICABLE)

    def test_40_unverified_conflict_blocks_current_total(self) -> None:
        series = S()
        result = self.compiler.compile(
            [spec("T", series)],
            [
                O("verified", "T", series, 5, verified=True, observed_at=1, recorded_at=2),
                O("unverified", "T", series, 6, verified=False, observed_at=1, recorded_at=1),
            ],
        )
        aggregate = leaf(result, "T", series)
        self.assertEqual(aggregate.status, ValueStatus.CONFLICT)
        self.assertIsNone(aggregate.value)
        self.assertIn(CONFLICTING_OBSERVATIONS, result.flags)
        self.assertFalse(result.complete)


class CostEvaluationTests(ForecastTestHelper, unittest.TestCase):
    def setUp(self) -> None:
        self._last_compile_result: Optional[CompileResult] = None
        self.compiler = RecordingCompiler(self)
        self.series = S(Metric.COST, Basis.ACTUAL, Phase.UNALLOCATED, "SEK", Pricing.USAGE_API)
        self.approval = OwnerApproval("owner-1", "robert", 1, True)

    def result_with_actual(self, amount: object = 10) -> CompileResult:
        return self.compiler.compile(
            [spec("T", self.series)],
            [O("actual", "T", self.series, amount)],
        )

    def cap(
        self,
        amount: object = 15,
        verified: bool = True,
        cap_id: str = "cap",
        observed_at: int = 1,
    ) -> CostCap:
        approval = OwnerApproval("owner-1", "robert", 1, verified)
        return CostCap(
            cap_id, "T", "SEK", Pricing.USAGE_API, amount, approval, observed_at, 1
        )

    def forecast(
        self,
        remaining: object = 0,
        verified: bool = True,
        observed_at: int = 1,
        forecast_id: str = "forecast",
        based_on_evidence_fingerprint: object = AUTO_FINGERPRINT,
    ) -> CostForecast:
        approval = OwnerApproval("owner-1", "robert", 1, verified)
        return CostForecast(
            forecast_id, "T", "SEK", Pricing.USAGE_API, remaining,
            approval, observed_at, 1,
            based_on_observed_at=1,
            based_on_recorded_at=1,
            based_on_evidence_fingerprint=self._resolve_evidence_fingerprint(
                "T", based_on_evidence_fingerprint
            ),
        )

    def test_25_cap_evaluates_actual_within_and_exceeded(self) -> None:
        for cap_amount, expected in ((15, CapStatus.WITHIN_CAP), (5, CapStatus.EXCEEDED)):
            with self.subTest(cap_amount=cap_amount):
                evaluation = evaluate_cost_caps(
                    self.result_with_actual(), [self.cap(cap_amount)], [self.forecast(0)]
                ).evaluations[0]
                self.assertEqual(evaluation.actual_cap_status, expected)
                self.assertEqual(evaluation.actual_cost, Decimal("10"))

    def test_26_missing_forecast_is_not_zero(self) -> None:
        result = evaluate_cost_caps(self.result_with_actual(), [self.cap()], [])
        evaluation = result.evaluations[0]
        self.assertEqual(evaluation.actual_cost, Decimal("10"))
        self.assertIsNone(evaluation.remaining_forecast)
        self.assertIsNone(evaluation.projected_cost)
        self.assertEqual(evaluation.projected_cap_status, CapStatus.UNKNOWN)
        self.assertIn(MISSING_FORECAST, result.flags)
        self.assertFalse(result.complete)

    def test_27_verified_zero_forecast_is_used(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(), [self.cap()], [self.forecast(0)]
        )
        evaluation = result.evaluations[0]
        self.assertEqual(evaluation.remaining_forecast, Decimal("0"))
        self.assertEqual(evaluation.projected_cost, Decimal("10"))
        self.assertTrue(result.complete)

    def test_28_forecast_projection_can_exceed_cap(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(), [self.cap(15)], [self.forecast(6)]
        )
        evaluation = result.evaluations[0]
        self.assertEqual(evaluation.actual_cap_status, CapStatus.WITHIN_CAP)
        self.assertEqual(evaluation.projected_cost, Decimal("16"))
        self.assertEqual(evaluation.projected_cap_status, CapStatus.EXCEEDED)
        self.assertFalse(result.all_within_cap)

    def test_29_newer_owner_approved_forecast_wins(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(),
            [self.cap(20)],
            [self.forecast(5, observed_at=1, forecast_id="old"), self.forecast(7, observed_at=2, forecast_id="new")],
        )
        evaluation = result.evaluations[0]
        self.assertEqual(evaluation.remaining_forecast, Decimal("7"))
        self.assertEqual(evaluation.projected_cost, Decimal("17"))
        self.assertNotIn(HISTORICAL_CONFLICT, result.flags)

    def test_30_unverified_approval_blocks_cap_and_forecast(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(),
            [self.cap(verified=False)],
            [self.forecast(2, verified=False)],
        )
        evaluation = result.evaluations[0]
        self.assertIsNone(evaluation.cap_amount)
        self.assertIsNone(evaluation.projected_cost)
        self.assertIn(UNVERIFIED_APPROVAL, result.flags)
        self.assertFalse(result.complete)

    def test_31_newer_unverified_forecast_blocks_older_verified(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(),
            [self.cap(20)],
            [
                self.forecast(2, verified=True, observed_at=1, forecast_id="old"),
                self.forecast(9, verified=False, observed_at=2, forecast_id="new"),
            ],
        )
        evaluation = result.evaluations[0]
        self.assertIsNone(evaluation.remaining_forecast)
        self.assertIsNone(evaluation.projected_cost)
        self.assertIn(UNVERIFIED_APPROVAL, result.flags)

    def test_32_conflicting_forecasts_are_flagged(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(),
            [self.cap(20)],
            [
                self.forecast(2, observed_at=1, forecast_id="a"),
                self.forecast(3, observed_at=1, forecast_id="b"),
            ],
        )
        evaluation = result.evaluations[0]
        self.assertIsNone(evaluation.projected_cost)
        self.assertIn(CONFLICTING_APPROVALS, result.flags)

    def test_33_newer_cap_wins_without_historical_conflict(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(),
            [
                self.cap(20, cap_id="old", observed_at=1),
                self.cap(15, cap_id="new", observed_at=2),
            ],
            [self.forecast(0)],
        )
        evaluation = result.evaluations[0]
        self.assertEqual(evaluation.cap_id, "new")
        self.assertEqual(evaluation.cap_amount, Decimal("15"))
        self.assertNotIn(HISTORICAL_CONFLICT, result.flags)

    def test_34_same_cap_id_conflict_returns_flagged_evaluation(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(),
            [self.cap(15, cap_id="shared"), self.cap(16, cap_id="shared")],
            [self.forecast(0)],
        )
        evaluation = result.evaluations[0]
        self.assertIsNone(evaluation.cap_amount)
        self.assertEqual(evaluation.actual_cap_status, CapStatus.UNKNOWN)
        self.assertIn(ID_CONFLICT, result.flags)
        self.assertFalse(result.complete)

    def test_35_same_forecast_id_conflict_returns_flagged_evaluation(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(),
            [self.cap(20)],
            [
                self.forecast(2, forecast_id="shared"),
                self.forecast(3, forecast_id="shared"),
            ],
        )
        evaluation = result.evaluations[0]
        self.assertIsNone(evaluation.remaining_forecast)
        self.assertIsNone(evaluation.projected_cost)
        self.assertIn(ID_CONFLICT, result.flags)

    def test_36_missing_actual_cost_is_not_zero(self) -> None:
        time_series = S()
        compile_result = self.compiler.compile(
            [spec("T", time_series)], [O("time", "T", time_series, 1)]
        )
        result = evaluate_cost_caps(compile_result, [self.cap()], [self.forecast(0)])
        evaluation = result.evaluations[0]
        self.assertIsNone(evaluation.actual_cost)
        self.assertIsNone(evaluation.projected_cost)
        self.assertIn(MISSING_ACTUAL_COST, result.flags)

    def test_37_unknown_forecast_is_distinct_from_missing_forecast(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(), [self.cap()], [self.forecast(None)]
        )
        evaluation = result.evaluations[0]
        self.assertIsNone(evaluation.remaining_forecast)
        self.assertIsNone(evaluation.projected_cost)
        self.assertIn(UNKNOWN_FORECAST, result.flags)
        self.assertNotIn(MISSING_FORECAST, result.flags)

    def test_38_exact_duplicate_cap_and_forecast_are_ignored(self) -> None:
        compile_result = self.result_with_actual()
        cap = self.cap()
        forecast = self.forecast(0)
        result = evaluate_cost_caps(
            compile_result, [cap, cap], [forecast, forecast]
        )
        self.assertEqual(len(result.evaluations), 1)
        self.assertEqual(result.evaluations[0].projected_cost, Decimal("10"))
        self.assertIn(DUPLICATE_IGNORED, result.flags)
        self.assertTrue(result.complete)

    def test_39_conflicting_caps_are_flagged(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(),
            [self.cap(15, cap_id="a"), self.cap(16, cap_id="b")],
            [self.forecast(0)],
        )
        evaluation = result.evaluations[0]
        self.assertIsNone(evaluation.cap_amount)
        self.assertEqual(evaluation.projected_cap_status, CapStatus.UNKNOWN)
        self.assertIn(CONFLICTING_APPROVALS, result.flags)
        self.assertFalse(result.complete)

    def test_41_unverified_approval_conflict_is_flagged(self) -> None:
        result = evaluate_cost_caps(
            self.result_with_actual(),
            [self.cap(20)],
            [
                self.forecast(3, verified=False, forecast_id="a"),
                self.forecast(2, verified=True, forecast_id="z"),
            ],
        )
        evaluation = result.evaluations[0]
        self.assertIsNone(evaluation.remaining_forecast)
        self.assertIsNone(evaluation.projected_cost)
        self.assertIn(CONFLICTING_APPROVALS, result.flags)

    def test_42_cost_evaluation_is_deterministic(self) -> None:
        compile_result = self.result_with_actual()
        caps = [
            self.cap(20, cap_id="old", observed_at=1),
            self.cap(15, cap_id="new", observed_at=2),
        ]
        forecasts = [
            self.forecast(5, observed_at=1, forecast_id="old"),
            self.forecast(7, observed_at=2, forecast_id="new"),
        ]
        first = evaluate_cost_caps(compile_result, caps, forecasts)
        second = evaluate_cost_caps(compile_result, caps, forecasts)
        shuffled = evaluate_cost_caps(
            compile_result, list(reversed(caps)), list(reversed(forecasts))
        )
        self.assertEqual(first, second)
        self.assertEqual(first, shuffled)
        self.assertEqual(first.evaluations[0].projected_cost, Decimal("17"))


class R2RegressionTests(ForecastTestHelper, unittest.TestCase):
    def setUp(self) -> None:
        self._last_compile_result: Optional[CompileResult] = None
        self.compiler = RecordingCompiler(self)

    def cost_series(self, phase: Phase = Phase.UNALLOCATED) -> SeriesKey:
        return S(
            Metric.COST, Basis.ACTUAL, phase, "SEK", Pricing.USAGE_API
        )

    def compile_costs(
        self,
        amounts: Sequence[Tuple[str, object]],
        observed_at: int = 1,
        recorded_at: int = 1,
    ) -> CompileResult:
        series = self.cost_series()
        return self.compiler.compile(
            [spec(task_id, series) for task_id, _ in amounts],
            [
                O(
                    f"actual-{task_id}", task_id, series, amount,
                    observed_at=observed_at, recorded_at=recorded_at,
                )
                for task_id, amount in amounts
            ],
        )

    def cap(
        self,
        task_id: str,
        cap_id: str,
        amount: object,
        verified: bool = True,
        observed_at: int = 1,
        recorded_at: int = 1,
    ) -> CostCap:
        return CostCap(
            cap_id, task_id, "SEK", Pricing.USAGE_API, amount,
            OwnerApproval(f"owner-cap-{task_id}-{cap_id}", "robert", 1, verified),
            observed_at, recorded_at,
        )

    def forecast(
        self,
        task_id: str,
        forecast_id: str,
        remaining: object,
        observed_at: int = 1,
        based_on_observed_at: Optional[int] = 1,
        based_on_recorded_at: Optional[int] = 1,
        verified: bool = True,
        based_on_evidence_fingerprint: object = AUTO_FINGERPRINT,
    ) -> CostForecast:
        return CostForecast(
            forecast_id, task_id, "SEK", Pricing.USAGE_API, remaining,
            OwnerApproval(
                f"owner-forecast-{task_id}-{forecast_id}", "robert", 1, verified
            ),
            observed_at, 1,
            based_on_observed_at=based_on_observed_at,
            based_on_recorded_at=based_on_recorded_at,
            based_on_evidence_fingerprint=self._resolve_evidence_fingerprint(
                task_id, based_on_evidence_fingerprint
            ),
        )

    def test_44_newer_conflicting_cost_id_blocks_cap(self) -> None:
        series = self.cost_series()
        compiled = self.compiler.compile(
            [spec("T", series)],
            [
                O("old", "T", series, 1, observed_at=1, recorded_at=1),
                O("shared", "T", series, 99, observed_at=5, recorded_at=1),
                O("shared", "T", series, 100, observed_at=5, recorded_at=2),
            ],
        )
        result = evaluate_cost_caps(
            compiled,
            [self.cap("T", "cap", 10)],
            [self.forecast(
                "T", "forecast", 0,
                based_on_observed_at=5, based_on_recorded_at=2,
            )],
        )
        evaluation = result.evaluations[0]
        self.assertIn(ID_CONFLICT, result.flags)
        self.assertIn(ID_CONFLICT, evaluation.flags)
        self.assertIsNone(evaluation.actual_cost)
        self.assertEqual(evaluation.actual_cap_status, CapStatus.UNKNOWN)
        self.assertEqual(evaluation.projected_cap_status, CapStatus.UNKNOWN)
        self.assertIsNone(result.all_within_cap)
        self.assertFalse(result.complete)

    def test_45_global_budget_coverage_and_explicit_subset(self) -> None:
        compiled = self.compile_costs([("A", 2), ("B", 100)])
        caps = [self.cap("A", "cap-a", 10)]
        forecasts = [self.forecast("A", "forecast-a", 0)]
        global_result = evaluate_cost_caps(compiled, caps, forecasts)
        self.assertTrue(global_result.global_scope)
        self.assertEqual(global_result.scope_task_ids, ("A", "B"))
        self.assertEqual(len(global_result.evaluations), 2)
        self.assertIn(MISSING_CAP, global_result.flags)
        self.assertIn(INCOMPLETE_BUDGET_COVERAGE, global_result.flags)
        self.assertIsNone(global_result.all_within_cap)
        self.assertFalse(global_result.complete)

        partial = evaluate_cost_caps(compiled, caps, forecasts, task_ids=["A"])
        self.assertFalse(partial.global_scope)
        self.assertEqual(partial.scope_task_ids, ("A",))
        self.assertEqual(len(partial.evaluations), 1)
        self.assertEqual(partial.evaluations[0].actual_cost, Decimal("2"))
        self.assertEqual(partial.evaluations[0].projected_cost, Decimal("2"))
        self.assertTrue(partial.all_within_cap)
        self.assertTrue(partial.complete)

    def test_46_mixed_time_units_across_phases_are_blocked(self) -> None:
        development = S(
            Metric.TIME, Basis.ACTUAL, Phase.DEVELOPMENT, "hour",
            Pricing.NOT_APPLICABLE,
        )
        review = S(
            Metric.TIME, Basis.ACTUAL, Phase.REVIEW, "minute",
            Pricing.NOT_APPLICABLE,
        )
        result = self.compiler.compile(
            [spec("T", development, review)],
            [O("dev", "T", development, 1), O("rev", "T", review, 30)],
        )
        self.assertIn(MIXED_UNITS, result.flags)
        self.assertFalse(result.complete)
        self.assertEqual(leaf(result, "T", development).value, Decimal("1"))
        self.assertEqual(leaf(result, "T", review).value, Decimal("30"))
        self.assertFalse(any(
            aggregate.scope == "task"
            and aggregate.scope_id == "T"
            and aggregate.metric == Metric.TIME
            and aggregate.basis == Basis.ACTUAL
            and aggregate.phase is None
            for aggregate in result.derived_totals
        ))

    def test_47_cap_id_namespace_is_global_across_tasks(self) -> None:
        compiled = self.compile_costs([("A", 2), ("B", 3)])
        result = evaluate_cost_caps(
            compiled,
            [self.cap("A", "shared", 10), self.cap("B", "shared", 20)],
            [
                self.forecast("A", "forecast-a", 0),
                self.forecast("B", "forecast-b", 0),
            ],
        )
        self.assertIn(ID_CONFLICT, result.flags)
        self.assertEqual(len(result.evaluations), 2)
        self.assertTrue(all(
            evaluation.cap_amount is None for evaluation in result.evaluations
        ))
        self.assertIsNone(result.all_within_cap)
        self.assertFalse(result.complete)

    def test_48_forecast_id_namespace_is_global_across_tasks(self) -> None:
        compiled = self.compile_costs([("A", 2), ("B", 3)])
        result = evaluate_cost_caps(
            compiled,
            [self.cap("A", "cap-a", 10), self.cap("B", "cap-b", 20)],
            [
                self.forecast("A", "shared", 0),
                self.forecast("B", "shared", 0),
            ],
        )
        self.assertIn(ID_CONFLICT, result.flags)
        self.assertEqual(len(result.evaluations), 2)
        self.assertTrue(all(
            evaluation.remaining_forecast is None
            and evaluation.projected_cost is None
            for evaluation in result.evaluations
        ))
        self.assertIsNone(result.all_within_cap)
        self.assertFalse(result.complete)

    def test_49_empty_project_and_missing_observations_are_incomplete(self) -> None:
        empty = self.compiler.compile([], [])
        self.assertFalse(empty.complete)
        self.assertIn(EMPTY_PROJECT, empty.flags)
        self.assertEqual(empty.leaf_aggregates, ())
        with self.assertRaises(ValueError):
            TaskSpec("T", ())
        declared = self.compiler.compile([spec("T", S())], [])
        self.assertFalse(declared.complete)
        self.assertIn(MISSING_SERIES, declared.flags)

    def test_50_decimal_addition_and_cap_gate_ignore_context_precision(self) -> None:
        def run(precision: int) -> Tuple[CompileResult, CostEvaluationResult]:
            with localcontext() as context:
                context.prec = precision
                development = self.cost_series(Phase.DEVELOPMENT)
                review = self.cost_series(Phase.REVIEW)
                compiled = self.compiler.compile(
                    [spec("T", development, review)],
                    [
                        O("dev", "T", development, "1.2345"),
                        O("rev", "T", review, "2.3456"),
                    ],
                )
                evaluated = evaluate_cost_caps(
                    compiled,
                    [self.cap("T", "cap", "3.58005")],
                    [self.forecast("T", "forecast", 0)],
                )
                return compiled, evaluated

        low_compiled, low_evaluated = run(3)
        high_compiled, high_evaluated = run(28)
        for compiled, evaluated in (
            (low_compiled, low_evaluated),
            (high_compiled, high_evaluated),
        ):
            derived = total(
                compiled, "task", "T", Metric.COST, Basis.ACTUAL,
                "SEK", Pricing.USAGE_API,
            )
            self.assertEqual(derived.value, Decimal("3.5801"))
            self.assertEqual(evaluated.evaluations[0].actual_cost, Decimal("3.5801"))
            self.assertEqual(evaluated.evaluations[0].projected_cost, Decimal("3.5801"))
            self.assertEqual(
                evaluated.evaluations[0].actual_cap_status, CapStatus.EXCEEDED
            )
            self.assertFalse(evaluated.all_within_cap)
        self.assertEqual(low_compiled, high_compiled)
        self.assertEqual(low_evaluated, high_evaluated)

    def test_51_decimal_input_contract_is_explicit(self) -> None:
        series = self.cost_series()
        with self.assertRaises(ValueError):
            O("digits", "T", series, "123456789012345678901234567890")
        with self.assertRaises(ValueError):
            O("small-exponent", "T", series, "1e-13")
        with self.assertRaises(ValueError):
            O("large-exponent", "T", series, "1e13")
        with self.assertRaises(ValueError):
            O("float", "T", series, 1.25)
        self.assertEqual(
            O("boundary", "T", series, "1e12").value,
            Decimal("1e12"),
        )

    def test_52_stale_forecast_revision_blocks_projection(self) -> None:
        compiled = self.compile_costs(
            [("T", 10)], observed_at=5, recorded_at=2
        )
        result = evaluate_cost_caps(
            compiled,
            [self.cap("T", "cap", 20)],
            [self.forecast(
                "T", "forecast", 1,
                observed_at=1,
                based_on_observed_at=1,
                based_on_recorded_at=1,
            )],
        )
        evaluation = result.evaluations[0]
        self.assertIn(STALE_FORECAST, result.flags)
        self.assertIsNone(evaluation.remaining_forecast)
        self.assertIsNone(evaluation.projected_cost)
        self.assertEqual(evaluation.projected_cap_status, CapStatus.UNKNOWN)
        self.assertEqual(evaluation.actual_observed_at, 5)
        self.assertEqual(evaluation.actual_recorded_at, 2)
        self.assertIsNone(result.all_within_cap)

    def test_53_future_forecast_basis_is_a_revision_mismatch(self) -> None:
        compiled = self.compile_costs(
            [("T", 10)], observed_at=5, recorded_at=2
        )
        result = evaluate_cost_caps(
            compiled,
            [self.cap("T", "cap", 20)],
            [self.forecast(
                "T", "forecast", 1,
                based_on_observed_at=6,
                based_on_recorded_at=0,
            )],
        )
        self.assertIn(FORECAST_REVISION_MISMATCH, result.flags)
        self.assertIsNone(result.evaluations[0].projected_cost)
        self.assertIsNone(result.all_within_cap)

    def test_54_unbound_forecast_blocks_projection(self) -> None:
        result = evaluate_cost_caps(
            self.compile_costs([("T", 10)]),
            [self.cap("T", "cap", 20)],
            [self.forecast(
                "T", "forecast", 0,
                based_on_observed_at=None,
                based_on_recorded_at=None,
            )],
        )
        self.assertIn(UNBOUND_FORECAST, result.flags)
        self.assertIsNone(result.evaluations[0].remaining_forecast)
        self.assertIsNone(result.evaluations[0].projected_cost)
        self.assertIsNone(result.all_within_cap)
        self.assertFalse(result.complete)

    def test_55_actual_tokens_are_integers_and_estimates_are_separate(self) -> None:
        actual = S(Metric.TOKENS, Basis.ACTUAL, Phase.UNALLOCATED)
        estimated = S(Metric.TOKENS, Basis.ESTIMATED, Phase.UNALLOCATED)
        with self.assertRaises(ValueError):
            O("fraction", "T", actual, "1.5")
        with self.assertRaises(ValueError):
            O("negative", "T", actual, -1)
        actual_observation = O("actual", "T", actual, "2.0")
        self.assertEqual(actual_observation.value, Decimal("2"))
        self.assertEqual(actual_observation.value.as_tuple().exponent, 0)
        result = self.compiler.compile(
            [spec("T", actual, estimated)],
            [actual_observation, O("estimated", "T", estimated, "1.5")],
        )
        self.assertEqual(leaf(result, "T", actual).value, Decimal("2"))
        self.assertEqual(leaf(result, "T", estimated).value, Decimal("1.5"))
        self.assertEqual(
            total(
                result, "task", "T", Metric.TOKENS, Basis.ACTUAL,
                "token", Pricing.NOT_APPLICABLE,
            ).value,
            Decimal("2"),
        )
        self.assertEqual(
            total(
                result, "task", "T", Metric.TOKENS, Basis.ESTIMATED,
                "token", Pricing.NOT_APPLICABLE,
            ).value,
            Decimal("1.5"),
        )

    def test_56_downstream_functions_never_turn_bad_evidence_green(self) -> None:
        missing_forecast = evaluate_cost_caps(
            self.compile_costs([("T", 10)]),
            [self.cap("T", "cap", 15)],
            [],
        )

        development = self.cost_series(Phase.DEVELOPMENT)
        review = self.cost_series(Phase.REVIEW)
        incomplete_compiled = self.compiler.compile(
            [spec("T", development, review)],
            [O("dev", "T", development, 10)],
        )
        incomplete = evaluate_cost_caps(
            incomplete_compiled,
            [self.cap("T", "cap", 15)],
            [self.forecast("T", "forecast", 0)],
        )

        series = self.cost_series()
        conflict_compiled = self.compiler.compile(
            [spec("T", series)],
            [
                O("a", "T", series, 1, observed_at=1),
                O("b", "T", series, 2, observed_at=1),
                O("new", "T", series, 3, observed_at=2),
            ],
        )
        self.assertTrue(conflict_compiled.complete)
        self.assertTrue(conflict_compiled.has_conflicts)
        conflicted = evaluate_cost_caps(
            conflict_compiled,
            [self.cap("T", "cap", 15)],
            [self.forecast(
                "T", "forecast", 0,
                based_on_observed_at=2,
                based_on_recorded_at=1,
            )],
        )
        historical_cap = evaluate_cost_caps(
            self.compile_costs([("T", 10)]),
            [
                self.cap("T", "a", 15, observed_at=1),
                self.cap("T", "b", 16, observed_at=1),
                self.cap("T", "new", 20, observed_at=2),
            ],
            [self.forecast("T", "forecast", 0)],
        )
        self.assertIn(HISTORICAL_CONFLICT, historical_cap.flags)
        for result in (missing_forecast, incomplete, conflicted, historical_cap):
            with self.subTest(flags=result.flags):
                self.assertIsNone(result.all_within_cap)
                self.assertFalse(result.complete)

    def test_57_r2_cost_evaluation_is_deterministic(self) -> None:
        compiled = self.compile_costs([("A", 2), ("B", 3)])
        caps = [self.cap("A", "shared", 10), self.cap("B", "shared", 20)]
        forecasts = [
            self.forecast("A", "forecast-a", 0),
            self.forecast("B", "forecast-b", 0),
        ]
        first = evaluate_cost_caps(compiled, caps, forecasts)
        second = evaluate_cost_caps(compiled, caps, forecasts)
        shuffled = evaluate_cost_caps(
            compiled, list(reversed(caps)), list(reversed(forecasts))
        )
        self.assertEqual(first, second)
        self.assertEqual(first, shuffled)
        self.assertIn(ID_CONFLICT, first.flags)
        self.assertIsNone(first.all_within_cap)

    def test_58_undeclared_cost_records_and_unknown_scope_block_green(self) -> None:
        compiled = self.compile_costs([("A", 2)])
        caps = [self.cap("A", "cap-a", 10), self.cap("Z", "cap-z", 10)]
        forecasts = [
            self.forecast("A", "forecast-a", 0),
            self.forecast("Z", "forecast-z", 0),
        ]
        result = evaluate_cost_caps(compiled, caps, forecasts)
        self.assertIn(UNDECLARED_COST_RECORD, result.flags)
        self.assertIsNone(result.all_within_cap)
        self.assertFalse(result.complete)
        partial = evaluate_cost_caps(compiled, caps, forecasts, task_ids=["A"])
        self.assertFalse(partial.global_scope)
        self.assertIsNone(partial.all_within_cap)
        with self.assertRaises(ValueError):
            evaluate_cost_caps(compiled, caps, forecasts, task_ids=["UNKNOWN"])
        with self.assertRaises(ValueError):
            evaluate_cost_caps(compiled, caps, forecasts, task_ids="A")


class R3RegressionTests(ForecastTestHelper, unittest.TestCase):
    def setUp(self) -> None:
        self._last_compile_result: Optional[CompileResult] = None
        self.compiler = RecordingCompiler(self)

    def cost_series(self, phase: Phase = Phase.UNALLOCATED) -> SeriesKey:
        return S(
            Metric.COST, Basis.ACTUAL, phase, "SEK", Pricing.USAGE_API
        )

    def compile_costs(
        self,
        amounts: Sequence[Tuple[str, object]],
        observed_at: int = 1,
        recorded_at: int = 1,
    ) -> CompileResult:
        series = self.cost_series()
        return self.compiler.compile(
            [spec(task_id, series) for task_id, _ in amounts],
            [
                O(
                    f"actual-{task_id}", task_id, series, amount,
                    observed_at=observed_at, recorded_at=recorded_at,
                )
                for task_id, amount in amounts
            ],
        )

    def cap(self, task_id: str, cap_id: str, amount: object) -> CostCap:
        return CostCap(
            cap_id, task_id, "SEK", Pricing.USAGE_API, amount,
            OwnerApproval(f"owner-cap-{task_id}-{cap_id}", "robert", 1, True),
            1, 1,
        )

    def forecast(
        self,
        task_id: str,
        forecast_id: str,
        remaining: object,
        based_on_observed_at: Optional[int] = 1,
        based_on_recorded_at: Optional[int] = 1,
        based_on_evidence_fingerprint: object = AUTO_FINGERPRINT,
    ) -> CostForecast:
        return CostForecast(
            forecast_id, task_id, "SEK", Pricing.USAGE_API, remaining,
            OwnerApproval(
                f"owner-forecast-{task_id}-{forecast_id}", "robert", 1, True
            ),
            1, 1,
            based_on_observed_at=based_on_observed_at,
            based_on_recorded_at=based_on_recorded_at,
            based_on_evidence_fingerprint=self._resolve_evidence_fingerprint(
                task_id, based_on_evidence_fingerprint
            ),
        )

    def test_59_fingerprint_detects_lower_revision_component_change(self) -> None:
        development = self.cost_series(Phase.DEVELOPMENT)
        review = self.cost_series(Phase.REVIEW)
        development_observation = O(
            "dev", "T", development, 1, observed_at=5, recorded_at=1
        )
        initial = self.compiler.compile(
            [spec("T", development, review)],
            [
                development_observation,
                O("review", "T", review, 1, observed_at=1, recorded_at=1),
            ],
        )
        initial_total = total(
            initial, "task", "T", Metric.COST, Basis.ACTUAL,
            "SEK", Pricing.USAGE_API,
        )
        initial_fingerprint = initial_total.evidence_fingerprint
        self.assertIsNotNone(initial_fingerprint)
        forecast = self.forecast(
            "T", "forecast", 0,
            based_on_observed_at=5,
            based_on_recorded_at=1,
        )
        cap = self.cap("T", "cap", 10)
        initial_evaluation = evaluate_cost_caps(initial, [cap], [forecast])
        self.assertTrue(initial_evaluation.all_within_cap)

        updated = self.compiler.compile(
            [spec("T", development, review)],
            [
                development_observation,
                O("review", "T", review, 2, observed_at=2, recorded_at=1),
            ],
        )
        updated_total = total(
            updated, "task", "T", Metric.COST, Basis.ACTUAL,
            "SEK", Pricing.USAGE_API,
        )
        self.assertEqual(updated_total.value, Decimal("3"))
        self.assertEqual(updated_total.evidence_observed_at, 5)
        self.assertEqual(updated_total.evidence_recorded_at, 1)
        self.assertNotEqual(updated_total.evidence_fingerprint, initial_fingerprint)

        stale = evaluate_cost_caps(updated, [cap], [forecast])
        self.assertIn(EVIDENCE_FINGERPRINT_MISMATCH, stale.flags)
        self.assertEqual(stale.evaluations[0].actual_cost, Decimal("3"))
        self.assertIsNone(stale.evaluations[0].projected_cost)
        self.assertIsNone(stale.all_within_cap)

    def test_60_fingerprint_detects_identity_replacement_at_same_revision(self) -> None:
        series = self.cost_series()
        initial = self.compiler.compile(
            [spec("T", series)],
            [O("old-id", "T", series, 1, observed_at=4, recorded_at=1)],
        )
        forecast = self.forecast(
            "T", "forecast", 0,
            based_on_observed_at=4,
            based_on_recorded_at=1,
        )
        cap = self.cap("T", "cap", 10)
        self.assertTrue(evaluate_cost_caps(initial, [cap], [forecast]).all_within_cap)

        replacement = self.compiler.compile(
            [spec("T", series)],
            [O("new-id", "T", series, 2, observed_at=4, recorded_at=1)],
        )
        initial_total = total(
            initial, "task", "T", Metric.COST, Basis.ACTUAL,
            "SEK", Pricing.USAGE_API,
        )
        replacement_total = total(
            replacement, "task", "T", Metric.COST, Basis.ACTUAL,
            "SEK", Pricing.USAGE_API,
        )
        self.assertEqual(initial_total.evidence_observed_at, 4)
        self.assertEqual(replacement_total.evidence_observed_at, 4)
        self.assertNotEqual(
            initial_total.evidence_fingerprint,
            replacement_total.evidence_fingerprint,
        )
        stale = evaluate_cost_caps(replacement, [cap], [forecast])
        self.assertIn(EVIDENCE_FINGERPRINT_MISMATCH, stale.flags)
        self.assertIsNone(stale.evaluations[0].projected_cost)
        self.assertIsNone(stale.all_within_cap)

    def test_61_fingerprint_and_result_are_deterministic_when_shuffled(self) -> None:
        development = self.cost_series(Phase.DEVELOPMENT)
        review = self.cost_series(Phase.REVIEW)
        specs = [spec("B", development), spec("A", development, review)]
        observations = [
            O("b", "B", development, 2, observed_at=2),
            O("a-dev", "A", development, 1, observed_at=5),
            O("a-rev", "A", review, 3, observed_at=1),
        ]
        first = self.compiler.compile(specs, observations)
        second = self.compiler.compile(
            list(reversed(specs)), list(reversed(observations))
        )
        self.assertEqual(first, second)
        for scope, scope_id in (("task", "A"), ("task", "B"), ("project", "*")):
            with self.subTest(scope=scope, scope_id=scope_id):
                aggregate = total(
                    first, scope, scope_id, Metric.COST, Basis.ACTUAL,
                    "SEK", Pricing.USAGE_API,
                )
                self.assertIsNotNone(aggregate.evidence_fingerprint)
                self.assertEqual(len(aggregate.evidence_fingerprint), 64)

    def test_62_fingerprint_covers_scope_series_and_canonical_decimal(self) -> None:
        development = self.cost_series(Phase.DEVELOPMENT)
        review = self.cost_series(Phase.REVIEW)
        base = self.compiler.compile(
            [spec("A", development)],
            [O("shared", "A", development, "1.0", observed_at=5)],
        )
        other_task = self.compiler.compile(
            [spec("B", development)],
            [O("shared", "B", development, "1.0", observed_at=5)],
        )
        other_series = self.compiler.compile(
            [spec("A", review)],
            [O("shared", "A", review, "1.0", observed_at=5)],
        )
        decimal_variant = self.compiler.compile(
            [spec("A", development)],
            [O("shared", "A", development, "1.00", observed_at=5)],
        )
        base_fingerprint = leaf(base, "A", development).evidence_fingerprint
        self.assertNotEqual(
            base_fingerprint, leaf(other_task, "B", development).evidence_fingerprint
        )
        self.assertNotEqual(
            base_fingerprint, leaf(other_series, "A", review).evidence_fingerprint
        )
        self.assertEqual(
            base_fingerprint, leaf(decimal_variant, "A", development).evidence_fingerprint
        )

    def test_63_verification_conflict_never_uses_id_as_authority(self) -> None:
        series = self.cost_series()
        for verified_id, unverified_id in (("a", "z"), ("z", "a")):
            with self.subTest(verified_id=verified_id, unverified_id=unverified_id):
                compiled = self.compiler.compile(
                    [spec("T", series)],
                    [
                        O(verified_id, "T", series, 7, True, 3, 1),
                        O(unverified_id, "T", series, 7, False, 3, 1),
                    ],
                )
                aggregate = leaf(compiled, "T", series)
                self.assertEqual(aggregate.status, ValueStatus.CONFLICT)
                self.assertIsNone(aggregate.value)
                self.assertIsNone(aggregate.evidence_fingerprint)
                self.assertFalse(aggregate.complete)
                self.assertIn(CONFLICTING_VERIFICATION, compiled.flags)
                self.assertTrue(compiled.has_conflicts)
                self.assertFalse(any(
                    view.selected for view in compiled.observation_views
                ))
                derived = total(
                    compiled, "task", "T", Metric.COST, Basis.ACTUAL,
                    "SEK", Pricing.USAGE_API,
                )
                self.assertIsNone(derived.value)
                self.assertFalse(derived.complete)
                result = evaluate_cost_caps(
                    compiled,
                    [self.cap("T", "cap", 10)],
                    [self.forecast(
                        "T", "forecast", 0,
                        based_on_observed_at=3,
                        based_on_recorded_at=1,
                    )],
                )
                self.assertIsNone(result.all_within_cap)

    def test_64_id_conflict_invalidates_leaf_project_and_derived(self) -> None:
        series = self.cost_series()
        compiled = self.compiler.compile(
            [spec("T", series)],
            [
                O("old", "T", series, 1, observed_at=1, recorded_at=1),
                O("shared", "T", series, 99, observed_at=5, recorded_at=1),
                O("shared", "T", series, 100, observed_at=5, recorded_at=2),
            ],
        )
        task_leaf_aggregate = leaf(compiled, "T", series)
        project_leaf_aggregate = project_leaf(compiled, series)
        aggregates = (
            task_leaf_aggregate,
            project_leaf_aggregate,
            total(
                compiled, "task", "T", Metric.COST, Basis.ACTUAL,
                "SEK", Pricing.USAGE_API,
            ),
            total(
                compiled, "project", "*", Metric.COST, Basis.ACTUAL,
                "SEK", Pricing.USAGE_API,
            ),
        )
        self.assertEqual(task_leaf_aggregate.status, ValueStatus.CONFLICT)
        for aggregate in aggregates:
            with self.subTest(scope=aggregate.scope, phase=aggregate.phase):
                self.assertIsNone(aggregate.value)
                self.assertIsNone(aggregate.evidence_fingerprint)
                self.assertFalse(aggregate.complete)
        old_view = next(
            view for view in compiled.observation_views
            if view.observation.observation_id == "old"
        )
        self.assertEqual(old_view.observation.value, Decimal("1"))
        self.assertFalse(old_view.selected)

    def test_65_fingerprint_is_required_and_mismatch_blocks(self) -> None:
        compiled = self.compile_costs([("T", 10)])
        cap = self.cap("T", "cap", 20)
        unbound = self.forecast(
            "T", "forecast", 0,
            based_on_evidence_fingerprint=None,
        )
        unbound_result = evaluate_cost_caps(compiled, [cap], [unbound])
        self.assertIn(UNBOUND_FORECAST, unbound_result.flags)
        self.assertIsNone(unbound_result.evaluations[0].projected_cost)
        self.assertIsNone(unbound_result.all_within_cap)

        wrong = self.forecast(
            "T", "forecast", 0,
            based_on_evidence_fingerprint="0" * 64,
        )
        wrong_result = evaluate_cost_caps(compiled, [cap], [wrong])
        self.assertIn(EVIDENCE_FINGERPRINT_MISMATCH, wrong_result.flags)
        self.assertIsNone(wrong_result.evaluations[0].projected_cost)
        self.assertIsNone(wrong_result.all_within_cap)
        with self.assertRaises(ValueError):
            self.forecast(
                "T", "forecast", 0,
                based_on_evidence_fingerprint="not-a-sha256",
            )


class GuardrailTests(unittest.TestCase):
    def test_43_model_cost_and_activation_guardrails(self) -> None:
        with self.assertRaises(UnsupportedOperationError):
            recommend_ai_model({"complete": False})
        with self.assertRaises(UnsupportedOperationError):
            approve_cost("T", 100)
        with self.assertRaises(UnsupportedOperationError):
            activate_development_task("T")


if __name__ == "__main__":
    unittest.main(verbosity=2)