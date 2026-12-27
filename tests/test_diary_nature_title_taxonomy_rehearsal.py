"""Hand-authored synthetic Swedish title challenge; no real diary rows."""
import unittest
from scripts.diary_nature_title_taxonomy_rehearsal import (
    classify, evaluate, literal_proxy, EXISTING, PROPOSED,
)

# Gold intent: explicit nature-care topic / manual review / no clear signal.
# Includes deliberately unsupported paraphrases; no retuning against this set
# is asserted to be statistically independent.
CASES = (
    ("P01", "Anmälan om naturvårdsbränning", "CANDIDATE"),
    ("P02", "Samråd inför NATURVÅRDSBRÄNNINGEN", "CANDIDATE"),
    ("P03", "Naturvårds-bränningar under kommande säsong", "CANDIDATE"),
    ("P04", "Ansökan om återvätning av torvmark", "CANDIDATE"),
    ("P05", "Vattenverksamhet – våtmarksrestaurering", "CANDIDATE"),
    ("P06", "Restaurering av våtmarker", "CANDIDATE"),
    ("P07", "Anmälan om dikespluggning", "CANDIDATE"),
    ("P08", "Restaurering av vattendrag", "CANDIDATE"),
    ("P09", "Vattendragsrestaureringen", "CANDIDATE"),
    ("P10", "Återställning av flottleder", "CANDIDATE"),
    ("P11", "Naturvårdsgallring i lövskog", "CANDIDATE"),
    ("P12", "Samråd om naturvårdsröjningar", "CANDIDATE"),
    ("P13", "Frihuggning av gamla ekar", "CANDIDATE"),
    ("P14", "Biotopvård längs ån", "CANDIDATE"),
    ("P15", "Bildande av naturreservat", "CANDIDATE"),
    ("P16", "Utvidgning av naturreservatet", "CANDIDATE"),
    ("P17", "Inrättande av biotopskyddsområde", "CANDIDATE"),
    ("P18", "Tecknande av naturvårdsavtal", "CANDIDATE"),
    ("P19", "Naturvårdsgallring och frihuggning", "CANDIDATE"),
    ("P20", "Återvätning och restaurering av vattendrag", "CANDIDATE"),
    ("P21", "Anmälan om återskapande av sumpskog", "CANDIDATE"),
    ("P22", "Återföring av lekgrus för öring", "CANDIDATE"),
    ("P23", "Restaurera en tidigare utdikad myr", "CANDIDATE"),
    ("P24", "Beslut om naturvårdsbränning", "CANDIDATE"),
    ("R01", "Vattenverksamhet", "REVIEW"),
    ("R02", "Naturvårdsåtgärder", "REVIEW"),
    ("R03", "Skötselåtgärder i naturreservatet", "REVIEW"),
    ("R04", "Biotopskydd", "REVIEW"),
    ("R05", "Naturvårdsavtal", "REVIEW"),
    ("R06", "Dispens i naturreservat för tävling", "REVIEW"),
    ("R07", "Våtmarksanläggning", "REVIEW"),
    ("R08", "Fiskväg vid damm", "REVIEW"),
    ("R09", "Ingen naturvårdsbränning planeras", "REVIEW"),
    ("R10", "Avslag på ansökan om återvätning", "REVIEW"),
    ("R11", "Återkallad anmälan om dikespluggning", "REVIEW"),
    ("R12", "Utbildning om naturvårdsbränning", "REVIEW"),
    ("R13", "Utredning om eventuell våtmarksrestaurering", "REVIEW"),
    ("R14", "Muddring och restaurering av vattendrag", "REVIEW"),
    ("R15", "Vattenverksamhet för trumma i vattendrag", "REVIEW"),
    ("R16", "Upphandling av naturvårdsgallring", "REVIEW"),
    ("R17", "Naturvårdsbränning utan kemiska tillsatser", "REVIEW"),
    ("R18", "Tillsyn av naturvårdsbränning", "REVIEW"),
    ("N01", "Vattenverksamhet för brygga", "NO_SIGNAL"),
    ("N02", "Anmälan om vattenverksamhet för muddring", "NO_SIGNAL"),
    ("N03", "Vattenverksamhet för vattenuttag", "NO_SIGNAL"),
    ("N04", "Vattenverksamhet för kulvert", "NO_SIGNAL"),
    ("N05", "Vattenverksamhet för byte av ledning", "NO_SIGNAL"),
    ("N06", "Vattenverksamhet för markavvattning", "NO_SIGNAL"),
    ("N07", "Vattenverksamhet för dikesrensning", "NO_SIGNAL"),
    ("N08", "Anmälan om skogsbilväg", "NO_SIGNAL"),
    ("N09", "Ansökan om bygglov för förråd", "NO_SIGNAL"),
    ("N10", "Klagomål om buller", "NO_SIGNAL"),
    ("N11", "Gallring av produktionsskog", "NO_SIGNAL"),
    ("N12", "Uppföljning av vägbyggnad", "NO_SIGNAL"),
    ("N13", "Naturvårdsbränningsstatistik", "NO_SIGNAL"),
    ("N14", "Restaurering av byggnadsfasad", "NO_SIGNAL"),
    ("N15", "Skötsel av gräsmatta", "NO_SIGNAL"),
    ("N16", "Anmälan om skogsavverkning", "NO_SIGNAL"),
)


class TitleTaxonomyTests(unittest.TestCase):
    def test_exact_matrix_and_known_misses(self):
        result = evaluate(CASES)
        self.assertEqual(result["cases"], 58)
        self.assertEqual(result["matrix"], {
            "CANDIDATE": {"CANDIDATE": 21, "REVIEW": 0, "NO_SIGNAL": 3},
            "REVIEW": {"CANDIDATE": 0, "REVIEW": 18, "NO_SIGNAL": 0},
            "NO_SIGNAL": {"CANDIDATE": 0, "REVIEW": 0, "NO_SIGNAL": 16}})
        self.assertEqual(result["disagreements"], [
            ("P21", "CANDIDATE", "NO_SIGNAL"), ("P22", "CANDIDATE", "NO_SIGNAL"),
            ("P23", "CANDIDATE", "NO_SIGNAL")])

    def test_multi_topic_and_water_context(self):
        r = classify("Vattenverksamhet – återvätning och restaurering av vattendrag")
        self.assertEqual(r.disposition, "CANDIDATE")
        self.assertTrue({"wetland", "watercourse", "water_context"} <= set(r.tags))

    def test_case_and_unicode(self):
        self.assertEqual(classify("A\u030aterva\u0308tning").disposition, "CANDIDATE")
        self.assertEqual(classify("NATURVÅRDS‑BRÄNNINGAR").disposition, "CANDIDATE")
        self.assertEqual(classify("  restaurering\u00a0 av vattendrag  ").disposition, "CANDIDATE")

    def test_negation_and_mixed_context_abstain(self):
        for title in ("Inte återvätning", "Ej naturvårdsbränning", "Återvätning och kulvert",
                      "Avslag på naturvårdsröjning", "Eventuell frihuggning"):
            with self.subTest(title=title):
                self.assertEqual(classify(title).disposition, "REVIEW")

    def test_signal_is_not_action_or_authority(self):
        for _, title, _ in CASES:
            result = classify(title)
            self.assertEqual(result.evidence_level, "title_only")
            self.assertFalse(any((result.action_confirmed, result.legal_status_confirmed,
                                  result.location_confirmed, result.notification_allowed)))

    def test_unknown_not_cancellation(self):
        self.assertEqual(classify("Återskapande av sumpskog").disposition, "NO_SIGNAL")
        self.assertEqual(classify("Vattenverksamhet").disposition, "REVIEW")
        self.assertEqual(classify("Vattenverksamhet för brygga").disposition, "NO_SIGNAL")

    def test_invalid_fails_to_review(self):
        for title in (None, b"nature", "", " "*12, "x"*513, "åter\u200bvätning", "åter\n vätning"):
            with self.subTest(title=title):
                result = classify(title)
                self.assertEqual(result.disposition,"REVIEW")
                self.assertEqual(result.reasons,("invalid_title",))

    def test_retrieval_proxy_separate(self):
        self.assertEqual(literal_proxy("Vattenverksamhet för brygga", EXISTING), ("vattenverksamhet",))
        self.assertEqual(literal_proxy("Frihuggning av gamla ekar", EXISTING), ())
        self.assertEqual(literal_proxy("Frihuggning av gamla ekar", EXISTING+PROPOSED), ("frihuggning",))
        self.assertEqual(literal_proxy("Naturvårds-bränningar", EXISTING), ())
        r = evaluate(CASES)
        self.assertEqual((r["baseline_literal_hits"], r["expanded_literal_hits"]), (18, 41))
        self.assertEqual((r["baseline_positive_hits"], r["expanded_positive_hits"]), (4, 17))

    def test_stable_and_explainable(self):
        title = "Naturvårdsgallring och frihuggning"
        self.assertEqual(classify(title), classify(title))
        self.assertEqual(classify(title).matches,
                         (("forest_care","naturvårdsgallring"),("forest_care","frihuggning")))

    def test_existing_ab_scope_not_overwritten(self):
        from scripts.classify_lansstyrelsen_action_leads import classify_case
        original = classify_case({"case":{"title":"Vattenverksamhet för trumma"}})
        self.assertIn("B",original["categories"])
        self.assertEqual(classify("Vattenverksamhet för trumma").disposition,"NO_SIGNAL")


if __name__ == "__main__":
    unittest.main()
