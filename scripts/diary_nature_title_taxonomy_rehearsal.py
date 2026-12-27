"""D2.1 offline synthetic title taxonomy. No source I/O or activation."""
from dataclasses import dataclass
import re
import unicodedata

VERSION = "synthetic-d2.1-v1"
EXISTING = ("naturvårdsbränning", "vattenverksamhet")
PROPOSED = ("återvätning", "våtmarksrestaurering", "dikespluggning",
            "restaurering av vattendrag", "biotopvård", "naturvårdsgallring",
            "naturvårdsröjning", "frihuggning", "biotopskydd", "naturreservat",
            "naturvårdsavtal", "naturvårdsåtgärd", "skötselåtgärd")
# Explicit bounded Swedish forms; not a general Swedish stemmer.
STRONG = (
    ("burn", r"naturvårds[- ]?bränning(?:en|ar|arna)?"),
    ("wetland", r"återvätning(?:en|ar|arna)?|våtmarks[- ]?restaurering(?:en|ar|arna)?|restaurering av våtmark(?:en|er|erna)?|dikespluggning(?:en|ar|arna)?"),
    ("watercourse", r"restaurering av vattendrag(?:et|en)?|vattendragsrestaurering(?:en|ar|arna)?|återställning av flottled(?:en|er|erna)?"),
    ("forest_care", r"naturvårds[- ]?(?:gallring|röjning)(?:en|ar|arna)?|frihuggning(?:en|ar|arna)?"),
    ("habitat_care", r"biotopvård(?:en|sarbete)?"),
    ("area_protection", r"(?:bildande|utvidgning) av naturreservat(?:et|s)?|(?:bildande|inrättande) av biotopskydd(?:sområde(?:t|n)?)?|(?:tecknande|ingående) av naturvårdsavtal(?:et|en)?"),
)
WEAK = (
    ("wetland_context", r"våtmark(?:en|er|erna)?|våtmarksanläggning(?:en|ar|arna)?"),
    ("watercourse_context", r"vattendrag(?:et|en)?|fiskväg(?:en|ar|arna)?|vandringshinder"),
    ("area_context", r"naturreservat(?:et|s)?|biotopskydd(?:sområde(?:t|n)?)?|naturvårdsavtal(?:et|en)?"),
    ("general_care", r"naturvårdsåtgärd(?:en|er|erna)?|skötselåtgärd(?:en|er|erna)?"),
)
WATER = r"vattenverksamhet(?:en|er|erna)?|arbete i vatten|vattenområde(?:t|n)?"
CAUTION = (("negative_or_uncertain", r"inte|ej|utan|ingen|inget|inga|avslag|avslås|förbud|avbruten|inställd|återkallad|återkallelse|upphävd|nekad|möjlig|eventuell|utredning|alternativ"),
           ("administrative_only_or_context", r"utbildning|kurs|föreläsning|konferens|upphandling|faktura|budget|statistik|inventering|rapport|sammanställning|dispens|tillsyn|överklagande|klagomål|remiss|bidrag"))
# Distinguish clearly conventional works from ambiguous bare water titles.
CONVENTIONAL = r"muddring|vattenuttag|kulvert(?:en|ar)?|trumma(?:n|or)?|ledning(?:en|ar)?|brygga(?:n|or)?|dikesrensning|markavvattning|schaktning|bro(?:n|ar)?"


@dataclass(frozen=True)
class Result:
    disposition: str
    tags: tuple[str, ...]
    matches: tuple[tuple[str, str], ...]
    reasons: tuple[str, ...]
    version: str = VERSION
    evidence_level: str = "title_only"
    action_confirmed: bool = False
    legal_status_confirmed: bool = False
    location_confirmed: bool = False
    notification_allowed: bool = False


def normalize(title):
    if type(title) is not str or not 1 <= len(title) <= 512:
        raise ValueError("title size/type")
    if any(unicodedata.category(c).startswith("C") for c in title):
        raise ValueError("control or invisible character")
    value = " ".join(unicodedata.normalize("NFC", title).casefold().split())
    if not value or len(value) > 512:
        raise ValueError("empty or normalized length")
    # Normalize common hyphen variants for matching, not the original receipt.
    return value.replace("‐", "-").replace("‑", "-").replace("–", "-")


def hits(text, table):
    return tuple((tag, match.group()) for tag, pattern in table
                 for match in re.finditer(r"(?<!\w)(?:" + pattern + r")(?!\w)", text))


def classify(title):
    try:
        text = normalize(title)
    except ValueError:
        return Result("REVIEW", (), (), ("invalid_title",))
    strong, weak = hits(text, STRONG), hits(text, WEAK)
    water = hits(text, (("water_context", WATER),))
    caution = hits(text, CAUTION)
    ordinary = hits(text, (("conventional_water_work", CONVENTIONAL),))
    matches = strong + weak + water + caution + ordinary
    tags = tuple(sorted({tag for tag, _ in strong + weak + water}))
    if caution and (strong or weak or water):
        return Result("REVIEW", tags, matches, tuple(sorted({tag for tag, _ in caution})))
    if strong:
        # A specific restoration topic plus conventional work is ambiguous;
        # do not decide whether the conventional work serves restoration.
        if ordinary:
            return Result("REVIEW", tags, matches, ("mixed_work_context",))
        return Result("CANDIDATE", tags, matches, ("specific_nature_topic",))
    if weak:
        return Result("REVIEW", tags, matches, ("broad_nature_context",))
    if water and not ordinary:
        return Result("REVIEW", tags, matches, ("water_purpose_unknown",))
    if water:
        return Result("NO_SIGNAL", tags, matches, ("conventional_water_context_only",))
    return Result("NO_SIGNAL", tags, matches, ("no_specific_nature_signal",))


def literal_proxy(title, phrases):
    """Local normalized substring proxy, not the provider's retrieval semantics."""
    try:
        text = normalize(title)
    except ValueError:
        return ()
    return tuple(term for term in phrases if normalize(term) in text)


def evaluate(cases):
    """Gold labels authored for synthetic challenge only; no real accuracy claim."""
    matrix = {g: {p: 0 for p in ("CANDIDATE", "REVIEW", "NO_SIGNAL")}
              for g in ("CANDIDATE", "REVIEW", "NO_SIGNAL")}
    baseline_hits = expansion_hits = positives = baseline_positive = expanded_positive = 0
    misses = []
    for case_id, title, gold in cases:
        pred = classify(title).disposition
        matrix[gold][pred] += 1
        old = bool(literal_proxy(title, EXISTING))
        new = bool(literal_proxy(title, EXISTING + PROPOSED))
        baseline_hits += old
        expansion_hits += new
        positives += gold == "CANDIDATE"
        baseline_positive += old and gold == "CANDIDATE"
        expanded_positive += new and gold == "CANDIDATE"
        if gold != pred:
            misses.append((case_id, gold, pred))
    return {"matrix": matrix, "cases": len(cases), "positive_titles": positives,
            "baseline_literal_hits": baseline_hits, "expanded_literal_hits": expansion_hits,
            "baseline_positive_hits": baseline_positive, "expanded_positive_hits": expanded_positive,
            "disagreements": misses}
