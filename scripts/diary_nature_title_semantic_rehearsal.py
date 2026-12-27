"""D2.4 development-only title triage; no source access or activation."""
import re

from scripts import diary_nature_title_taxonomy_rehearsal as base
from scripts import diary_nature_title_holdout_rehearsal as frozen

VERSION = "synthetic-d2.4-v1"
# Bounded action/context combinations, not general Swedish stemming.
RESTORE = r"återställ(?:ning|ande|a)|återskap(?:ande|a)|restaurer(?:ing|a)"
PAIRS = (
    ("burn", r"bränning(?:en|ar)?|eldning(?:en)?", r"brandberoende|naturvårdssyfte"),
    ("wetland", RESTORE + r"|proppning|dikesproppning", r"myr(?:en|ar)?|kärr(?:et)?|våtmark(?:en|er)?|sumpskog(?:en|ar)?"),
    ("watercourse", RESTORE + r"|återöppnande|återföring", r"bäckmiljö(?:n)?|sidofår(?:a|or)|lekgrus|lekbottn(?:ar|arna)"),
    ("forest_care", r"friställning|kapning|friläggning", r"grova lövträd|grova ekar|gamla ekar"),
    ("habitat_care", r"återskapande|skapande|slåtter", r"sandblottor|död ved|hävdgynnade"),
    ("area_protection", r"utvidgning|bildande", r"naturreservatets gränser"),
    ("area_protection", r"långsiktigt områdesskydd", r"hotad rikkärrsmiljö|värdefull naturmiljö"),
)
# Forest and habitat terms alone are weak; require ecological purpose
# for these otherwise potentially conventional actions.
PURPOSE = {
    "forest_care": r"vedlevande|bevara (?:gamla|grova) (?:ekar|lövträd)|gynna (?:gamla|grova) (?:ekar|lövträd)|naturvårdssyfte",
    "habitat_care": r"vildbin|hotade|hävdgynnade|insekter|naturvårdssyfte",
}
EXTRA_WEAK = (
    ("wetland_context", r"torvmarkens vattenhushållning|sumpskog(?:en|ar)?"),
    ("area_context", r"naturreservatets|strandmiljö(?:n)?"),
    ("general_care", r"grova ekar|grova lövträd|sandblottor|död ved|hävdgynnade"),
)
EXTRA_CAUTION = (
    ("negative_or_uncertain", r"skjuts upp|avstår|ställa in|inställning|struken|åtgärd ännu okänd|åtgärdsförslag|planeras inte"),
    ("administrative_only_or_context", r"informationsblad|exempel|protokoll|redovisning|kostnader|förvaltning"),
)
EXTRA_ORDINARY = r"dricksvattenledning(?:en|ar)?|brofundament(?:et)?|exploatering|kraftledningsgata"
MAX_SPAN = 96


def spans(text, pattern):
    return tuple(re.finditer(r"(?<!\w)(?:" + pattern + r")(?!\w)", text))


def semantic_hits(text):
    matches = []
    for clause in re.split(r"[,;:.!?]|\s+(?:och|samt|eller|men)\s+", text):
        for topic, action, context in PAIRS:
            for a in spans(clause, action):
                for c in spans(clause, context):
                    left, right = min(a.start(), c.start()), max(a.end(), c.end())
                    if right - left > MAX_SPAN:
                        continue
                    if topic in PURPOSE:
                        if not any(max(right, p.end()) - min(left, p.start()) <= MAX_SPAN
                                   for p in spans(clause, PURPOSE[topic])):
                            continue
                    matches.append((topic, clause[left:right]))
    return tuple(dict.fromkeys(matches))


def classify(title):
    def result(disposition, tags=(), matches=(), reasons=()):
        return base.Result(disposition, tags, matches, reasons, version=VERSION)

    try:
        text = base.normalize(title)
    except ValueError:
        return result("REVIEW", reasons=("invalid_title",))
    strong = base.hits(text, base.STRONG)
    semantic = semantic_hits(text)
    weak = base.hits(text, base.WEAK + EXTRA_WEAK)
    water = base.hits(text, (("water_context", base.WATER),))
    caution = base.hits(text, base.CAUTION + EXTRA_CAUTION)
    ordinary = base.hits(text, (("conventional_water_work", base.CONVENTIONAL + "|" + EXTRA_ORDINARY),))
    tags = tuple(sorted({tag for tag, _ in strong + semantic + weak + water}))
    matches = tuple(dict.fromkeys(strong + semantic + weak + water + caution + ordinary))
    if caution and (strong or semantic or weak or water):
        return result("REVIEW", tags, matches, tuple(sorted({tag for tag, _ in caution})))
    if strong or semantic:
        if ordinary:
            return result("REVIEW", tags, matches, ("mixed_work_context",))
        return result("CANDIDATE", tags, matches,
                      ("specific_nature_topic",) if strong else ("bounded_action_context",))
    if weak:
        return result("REVIEW", tags, matches, ("broad_nature_context",))
    if water and not ordinary:
        return result("REVIEW", tags, matches, ("water_purpose_unknown",))
    return result("NO_SIGNAL", tags, matches, ("conventional_water_context_only",) if water else
                  ("no_specific_nature_signal",))


def development_report():
    """Former holdout consulted in development; never independent validation."""
    cases = frozen.load_frozen()
    result = {}
    result[base.VERSION] = _measure(cases, base.classify)
    result[VERSION] = _measure(cases, classify)
    return result


def _measure(cases, classifier):
    matrix = {g: dict.fromkeys(frozen.DISPOSITIONS, 0) for g in frozen.DISPOSITIONS}
    differences = []
    exact = paraphrases = 0
    for row in cases:
        pred = classifier(row["title"])
        if any((pred.action_confirmed, pred.legal_status_confirmed,
                pred.location_confirmed, pred.notification_allowed)):
            raise ValueError("authority drift")
        matrix[row["gold"]][pred.disposition] += 1
        if row["gold"] != pred.disposition:
            differences.append(row["id"])
        if row["gold"] == "CANDIDATE":
            exact += set(pred.tags) & frozen.TOPICS == set(row["topics"])
            paraphrases += row["stratum"] == "paraphrase" and pred.disposition == "CANDIDATE"
    return {"matrix": matrix, "disagreements": differences, "exact_positive_topics": exact,
            "paraphrase_candidates": paraphrases}
