import unittest
from scripts import ci_project_manager_checkout as m


def suite(*methods):
    return "".join(f"{n} (fixture.Example.{n}) ... ok\n" for n in methods) + (
        f"\n{m.SEPARATOR}\nRan {len(methods)} tests in 0.001s\n\nOK\n"
    )


def hosted(payload, commands=m.COMMANDS):
    lines = ["##[group]Run " + commands[0], *commands, "shell: /usr/bin/bash -e {0}",
             "env:", "##[endgroup]", *payload.splitlines(), "Post job cleanup."]
    return "\ufeff" + "\n".join("2026-12-20T14:16:07.1234567Z " + line for line in lines) + "\n"


class BaselineTests(unittest.TestCase):
    def test_strict_success_and_suite_boundaries(self):
        a = m.parse_transcript(suite("test_a") + suite("test_b", "test_c"), (1, 2))
        self.assertEqual(a, (("fixture.Example.test_a",), ("fixture.Example.test_b", "fixture.Example.test_c")))

    def test_non_success_outcomes_and_unexpected_output(self):
        normal = suite("test_a")
        for mutation in ("FAIL", "ERROR", "skipped 'fixture'", "expected failure", "unexpected success", "ok extra"):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                m.parse_transcript(normal.replace("... ok", "... " + mutation), (1,))
        with self.assertRaises(ValueError):
            m.parse_transcript("unexpected\n" + normal, (1,))

    def test_count_duplicate_and_identity_mismatch(self):
        for text, counts in ((suite("test_a", "test_a"), (2,)),
                             (suite("test_a"), (2,)),
                             (suite("test_a").replace("Ran 1", "Ran 2"), (1,)),
                             (suite("test_a").replace("Example.test_a", "Example.test_b"), (1,))):
            with self.subTest(text=text), self.assertRaises(ValueError):
                m.parse_transcript(text, counts)

    def test_missing_extra_or_truncated_suite(self):
        a = suite("test_a")
        for text, counts in ((a, (1, 1)), (a+a, (1,)), (a[:-3], (1,))):
            with self.subTest(text=text), self.assertRaises(ValueError):
                m.parse_transcript(text, counts)

    def test_order_and_boundary_change_digest(self):
        a = m.parse_transcript(suite("test_a", "test_b"), (2,))
        b = m.parse_transcript(suite("test_b", "test_a"), (2,))
        c = m.parse_transcript(suite("test_a") + suite("test_b"), (1, 1))
        self.assertEqual(len({m.identity_digest(x) for x in (a, b, c)}), 3)

    def test_hosted_exact_commands_and_bom(self):
        self.assertEqual(m.extract_hosted(hosted(suite("test_a"))), suite("test_a"))
        for commands in (m.COMMANDS[:-1], (*m.COMMANDS, "echo unexpected"), (m.COMMANDS[0], *reversed(m.COMMANDS[1:]))):
            with self.subTest(commands=commands), self.assertRaises(ValueError):
                m.extract_hosted(hosted(suite("test_a"), commands))

    def test_hosted_missing_or_duplicate_step(self):
        log = hosted(suite("test_a"))
        for broken in (log.replace("Post job cleanup.", "missing"), log + log.removeprefix("\ufeff"), "not timestamped"):
            with self.subTest(broken=broken[:30]), self.assertRaises(ValueError):
                m.extract_hosted(broken)

    def test_frozen_identity_rejects_equal_count_replacement(self):
        fake = "".join(suite(*(f"test_{i}" for i in range(n))) for n in m.COUNTS)
        with self.assertRaisesRegex(ValueError, "ordered suite identities"):
            m.verify_baseline(fake)
