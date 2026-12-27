"""Development regression and adversarial checks, not a held-out evaluation."""
import unittest

from scripts import diary_nature_title_semantic_rehearsal as model
from scripts import diary_nature_title_taxonomy_rehearsal as base
from tests.test_diary_nature_title_taxonomy_rehearsal import CASES


class SemanticTests(unittest.TestCase):
    def test_development_regression(self):
        report = model.development_report()
        self.assertEqual(report[base.VERSION]["matrix"]["CANDIDATE"],
                         {"CANDIDATE": 18, "REVIEW": 2, "NO_SIGNAL": 14})
        new = report[model.VERSION]
        self.assertEqual(new["matrix"], {
            "CANDIDATE": {"CANDIDATE": 33, "REVIEW": 1, "NO_SIGNAL": 0},
            "REVIEW": {"CANDIDATE": 0, "REVIEW": 24, "NO_SIGNAL": 0},
            "NO_SIGNAL": {"CANDIDATE": 0, "REVIEW": 0, "NO_SIGNAL": 18},
        })
        self.assertEqual(new["disagreements"], ["H05"])
        self.assertEqual(new["paraphrase_candidates"], 14)
        self.assertEqual(new["exact_positive_topics"], 33)

    def test_original_development_cases(self):
        for case, title, gold in CASES:
            with self.subTest(case=case):
                self.assertEqual(model.classify(title).disposition, gold)

    def test_caution_title_wide(self):
        for title in ("Återställning av myren; arbetet skjuts upp",
                      "Protokoll: återföring av lekgrus för öring",
                      "Naturvårdsbränning utan skada på väg",
                      "Dikespluggning samt exploatering",
                      "Avstår från återöppnande av sidofåror"):
            self.assertEqual(model.classify(title).disposition, "REVIEW", title)

    def test_no_cross_clause_composition(self):
        for title in ("Återställning av byggnadsfasad; myren inventeras",
                      "Kapning av grova ekar och återskapande av sandblottor för insekter",
                      "Slåtter av gräsmatta; hävdgynnade arter noterades",
                      "Kapning av grova ekar för att bevara väg",
                      "Bränning av avfall och brandberoende arter noterades"):
            pred = model.classify(title)
            self.assertNotIn("forest_care", pred.tags)
            self.assertNotIn("burn", pred.tags)
            if "sandblottor" not in title:
                self.assertNotEqual(pred.disposition, "CANDIDATE")

    def test_bounded_span(self):
        title = "Återställning av " + "x " * 60 + "myren"
        self.assertNotEqual(model.classify(title).disposition, "CANDIDATE")

    def test_ordinary_work(self):
        for title in ("Vattenverksamhet för omläggning av dricksvattenledning",
                      "Gallring av produktionsskog",
                      "Restaurering av byggnadsfasad"):
            self.assertEqual(model.classify(title).disposition, "NO_SIGNAL")

    def test_multitag_explicit(self):
        pred = model.classify("Dikespluggning och naturvårdsbränning")
        self.assertTrue({"wetland", "burn"} <= set(pred.tags))
        self.assertEqual(pred.disposition, "CANDIDATE")

    def test_unicode_and_invalid(self):
        self.assertEqual(model.classify("NATURVA\u030aRDS–BRA\u0308NNING").disposition, "CANDIDATE")
        for value in (None, "", " ", "a" * 513, "återvätning\u200b"):
            self.assertEqual(model.classify(value).reasons, ("invalid_title",))

    def test_no_authority(self):
        for row in model.frozen.load_frozen():
            pred = model.classify(row["title"])
            self.assertEqual(pred.version, model.VERSION)
            self.assertEqual(pred.evidence_level, "title_only")
            self.assertFalse(any((pred.action_confirmed, pred.legal_status_confirmed,
                                  pred.location_confirmed, pred.notification_allowed)))
