from dataclasses import replace
import unittest

from scripts.diary_geocoding_g2b_rehearsal import (
    Action, Batch, Case, CaseNumber, Entry, Geometry, Key, Receipt, Review,
    admit, digest, evaluate,
)


def k(source, layer, id, version="v1"):
    return Key("synthetic-" + source, version, layer, id)


C1 = Case(k("diary", "case", "c1"), CaseNumber("synthetic-north", 2026, "001"), "same-hint")
C2 = Case(k("diary", "case", "c2"), CaseNumber("synthetic-south", 2026, "001"), "same-hint")
A1 = Action(k("water", "action", "a1"), "same-hint", "unknown")
A2 = Action(k("water", "action", "a2"), "same-hint", "reported_complete")
G1 = Geometry(k("water", "point", "object1"), A1.key, "action_point", "EPSG:3006")
G2 = Geometry(k("water", "line", "object1"), A1.key, "action_line", "EPSG:3006")
G3 = Geometry(k("water", "reference", "object2"), A2.key, "label_point", "EPSG:4326")
G4 = Geometry(k("water", "polygon", "object3"), A2.key, "uncertain", "unknown")


def assertion(id, case, action, kind="explicit_case_relation"):
    return Receipt(id, case.key, action.key, case.number, kind)


R1 = assertion("r1", C1, A1)
R2 = assertion("r2", C1, A2)
R3 = assertion("r3", C2, A1)


def reviewed(*receipts):
    return tuple(Review("review-" + r.assertion_id, digest(r), "agree") for r in receipts)


BASE = Batch("synthetic-water-diary", 1, "", True, (C1, C2), (A1, A2),
             (G1, G2, G3, G4), (R1, R2, R3), reviewed(R1, R2, R3))
# Frozen oracle: three explicit relations; the coincident C2/A2 hint is not a relation.
EXPECTED_PAIRS = (("c1", "a1"), ("c1", "a2"), ("c2", "a1"))
PIN = "9e83e7d815413469155721d4eed41372823c16f401c0ab7dbf8ced0312fd9781"


class G2b(unittest.TestCase):
    def assert_hold(self, batch, pin=None):
        result = evaluate(batch, digest(batch) if pin is None else pin)
        self.assertEqual((result.decision, result.links), ("HOLD", ()))

    def test_frozen_many_to_many_oracle(self):
        self.assertEqual(digest(BASE), PIN)
        result = evaluate(BASE, PIN)
        self.assertEqual(result.decision, "SYNTHETIC_LINKS_ONLY")
        self.assertEqual(tuple((l.case.object_id, l.action.object_id) for l in result.links),
                         EXPECTED_PAIRS)

    def test_geometry_layer_identity_and_semantics(self):
        links = evaluate(BASE, PIN).links
        self.assertEqual(links[0].geometry_context,
                         ((G2.key, "SITE_METADATA_ONLY"), (G1.key, "SITE_METADATA_ONLY")))
        self.assertEqual(links[1].geometry_context,
                         ((G4.key, "UNCERTAIN"), (G3.key, "REFERENCE_ONLY")))
        self.assertEqual(links[2].geometry_context, links[0].geometry_context)
        self.assertNotIn("status", vars(links[1]))
        self.assertNotIn("coordinates", vars(links[0]))

    def test_coincident_hints_never_link(self):
        batch = replace(BASE, receipts=(), reviews=())
        self.assertEqual(evaluate(batch, digest(batch)).decision, "UNLOCATED")

    def test_explicit_assertion_without_independent_review_holds(self):
        self.assert_hold(replace(BASE, reviews=reviewed(R1, R2)))
        self.assert_hold(replace(BASE, reviews=reviewed(R1, R2, R3) +
                                 (Review("other", digest(R1), "agree"),)))

    def test_wrong_namespace_year_number_or_format(self):
        for number in (C2.number, replace(C1.number, year=2025),
                       replace(C1.number, number="1"), replace(C1.number, number=" 001")):
            r = replace(R1, asserted_number=number)
            with self.subTest(number=number):
                self.assert_hold(replace(BASE, receipts=(r,), reviews=reviewed(r)))

    def test_stale_case_action_and_review_pin(self):
        for r in (replace(R1, case=replace(C1.key, version="v2")),
                  replace(R1, action=replace(A1.key, version="v2"))):
            self.assert_hold(replace(BASE, receipts=(r,), reviews=reviewed(r)))
        edited = replace(R1, assertion_id="r-new")
        self.assert_hold(replace(BASE, receipts=(edited,), reviews=reviewed(R1)))

    def test_duplicate_identity_or_pair(self):
        duplicate_pair = replace(R1, assertion_id="r4")
        for batch in (replace(BASE, cases=(C1, C1)),
                      replace(BASE, cases=(C1, replace(C1, key=C2.key))),
                      replace(BASE, actions=(A1, A1)),
                      replace(BASE, geometries=(G1, G1)),
                      replace(BASE, receipts=(R1, R1), reviews=reviewed(R1)),
                      replace(BASE, receipts=(R1, duplicate_pair),
                              reviews=reviewed(R1, duplicate_pair))):
            self.assert_hold(batch)

    def test_unsupported_receipt_or_reviewer(self):
        for kind in ("same_name", "nearby", "same_date", "same_topic", "common_format"):
            r = replace(R1, kind=kind)
            self.assert_hold(replace(BASE, receipts=(r,), reviews=reviewed(r)))
        for review in (Review("r1", digest(R1), "agree"),
                       Review("other", digest(R1), "disagree"),
                       Review("other", digest(R2), "agree")):
            self.assert_hold(replace(BASE, receipts=(R1,), reviews=(review,)))

    def test_geometry_invalid_or_stale(self):
        for g in (replace(G1, key=replace(G1.key, version="v2")),
                  replace(G1, key=replace(G1.key, source="synthetic-other")),
                  replace(G1, action=replace(A1.key, version="v2")),
                  replace(G1, semantics="action_polygon"),
                  replace(G1, crs="unknown"), replace(G1, crs="EPSG:9999"),
                  replace(G1, semantics="label_point")):
            self.assert_hold(replace(BASE, geometries=(g,)))

    def test_unlocated_geometry_is_not_required_for_relationship(self):
        batch = replace(BASE, geometries=())
        result = evaluate(batch, digest(batch))
        self.assertEqual(result.decision, "SYNTHETIC_LINKS_ONLY")
        self.assertTrue(all(not link.geometry_context for link in result.links))

    def test_coverage_pin_and_types(self):
        self.assert_hold(replace(BASE, complete=False))
        self.assert_hold(replace(BASE, complete=1))
        self.assert_hold(replace(BASE, sequence=True))
        self.assert_hold(replace(BASE, actions=(replace(A1, status="confirmed"), A2)))
        self.assert_hold(replace(BASE, actions=BASE.actions[::-1]), PIN)
        self.assert_hold(BASE, "0" * 64)

    def test_history_partial_and_missing_links_preserve_baseline(self):
        history, result = admit((), BASE, PIN)
        self.assertEqual(len(history), 1)
        self.assertEqual(len(result.links), 3)
        partial = replace(BASE, sequence=2, previous_pin=PIN, complete=False,
                          receipts=(), reviews=())
        unchanged, result = admit(history, partial, digest(partial))
        self.assertIs(unchanged, history)
        self.assertEqual(result.decision, "HOLD")
        missing = replace(partial, complete=True)
        later, result = admit(history, missing, digest(missing))
        self.assertEqual(result.decision, "UNLOCATED")
        self.assertEqual(len(later), 2)
        self.assertEqual(later[0], history[0])
        self.assertEqual(len(later[0].links), 3)

    def test_history_replay_wrong_parent_scope_and_corruption(self):
        history, _ = admit((), BASE, PIN)
        for batch in (BASE, replace(BASE, sequence=3, previous_pin=PIN),
                      replace(BASE, sequence=2, previous_pin="0" * 64),
                      replace(BASE, sequence=2, previous_pin=PIN, scope="synthetic-other")):
            unchanged, result = admit(history, batch, digest(batch))
            self.assertIs(unchanged, history)
            self.assertEqual(result.decision, "HOLD")
        corrupt = (Entry(BASE, PIN, ()),)
        later = replace(BASE, sequence=2, previous_pin=PIN)
        unchanged, result = admit(corrupt, later, digest(later))
        self.assertIs(unchanged, corrupt)
        self.assertEqual(result.decision, "HOLD")

    def test_later_revision_retains_old_observations(self):
        history, _ = admit((), BASE, PIN)
        revised = replace(A1, key=replace(A1.key, version="v2"))
        r = assertion("revision", C1, revised)
        later = replace(BASE, sequence=2, previous_pin=PIN, actions=(revised,),
                        geometries=(), receipts=(r,), reviews=reviewed(r))
        new, result = admit(history, later, digest(later))
        self.assertEqual(result.decision, "SYNTHETIC_LINKS_ONLY")
        self.assertEqual(new[0], history[0])
        self.assertEqual(new[0].batch.actions[0].key.version, "v1")
        self.assertEqual(new[1].batch.actions[0].key.version, "v2")


if __name__ == "__main__":
    unittest.main()
