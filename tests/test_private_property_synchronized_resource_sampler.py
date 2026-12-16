"""Offline sampler contracts, including fail-closed missing/invalid evidence."""
import tempfile
from queue import Queue
from threading import Event
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.private_property_synchronized_resource_sampler import (
    IncompleteSampling, MAX_SAMPLE_GAP_NS, MAX_TREE_RESTARTS, allocated_tree, paired_sample,
    proc_identity, proc_rss, validate_samples, monitor, TransientTreeMutation,
)


def sample(timestamp, a=100, b=200, disk=300, span=100):
    return dict(timestamp_ns=timestamp, pair_span_ns=span,
                builder_rss_bytes=a, serving_rss_bytes=b,
                combined_rss_bytes=a+b, allocated_file_bytes=disk, file_count=2, tree_restarts=0)


class SynchronizedSamplerTests(unittest.TestCase):
    def test_valid_same_interval_peak_not_sum_of_separate_peaks(self):
        observations = [sample(1000, 100, 800, 200),
                        sample(2000, 900, 100, 600),
                        sample(3000, 400, 400, 900)]
        result = validate_samples(observations, expected_identities=((31, 1), (32, 2)))
        self.assertEqual(result["max_observed_combined_rss_bytes"], 1000)
        self.assertEqual(result["max_observed_allocated_file_bytes"], 900)
        self.assertNotEqual(result["max_observed_combined_rss_bytes"], 1700)
        self.assertEqual(result["sample_count"], 3)

    def test_missing_empty_and_single_sample_fail_closed(self):
        for observations in ([], [sample(100)]):
            with self.assertRaises(IncompleteSampling):
                validate_samples(observations, expected_identities=((1, 1), (2, 2)))

    def test_missing_or_malformed_measurements_fail_closed(self):
        for invalid in (
            dict(sample(100), builder_rss_bytes=None),
            dict(sample(100), serving_rss_bytes=-1),
            dict(sample(100), combined_rss_bytes=999),
            dict(sample(100), timestamp_ns=True),
            dict(sample(100), pair_span_ns=250_000_001),
            dict(sample(100), file_count="2"),
            dict(sample(100), tree_restarts=MAX_TREE_RESTARTS+1),
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaises(IncompleteSampling):
                    validate_samples([invalid, sample(200)],
                                     expected_identities=((1, 1), (2, 2)))

    def test_reordered_and_gap_fail_closed(self):
        for second in (100, 99, 101+MAX_SAMPLE_GAP_NS):
            with self.assertRaises(IncompleteSampling):
                validate_samples([sample(100), sample(second)],
                                 expected_identities=((1, 1), (2, 2)))

    def test_pid_reuse_or_exit_rejected_before_claim(self):
        with self.assertRaises(IncompleteSampling):
            paired_sample(Path("."), ((101, 2), (102, 3)),
                          identity_reader=lambda pid: (pid, 999),
                          rss_reader=lambda pid: 10,
                          tree_reader=lambda root: (100, 2),
                          clock=lambda: 1)

    def test_exit_mid_sample_rejected(self):
        calls = {}
        def reader(pid):
            calls[pid] = calls.get(pid, 0) + 1
            return (pid, 1 if calls[pid] == 1 else 2)
        with self.assertRaises(IncompleteSampling):
            paired_sample(".", ((31, 1), (32, 1)),
                          identity_reader=reader, rss_reader=lambda pid: 10,
                          tree_reader=lambda root: (1, 1),
                          clock=lambda: 1)

    def test_valid_pair_and_nonzero_span(self):
        times = iter((1, 10))
        result = paired_sample(".", ((31, 1), (32, 1)),
                               identity_reader=lambda pid: (pid, 1),
                               rss_reader=lambda pid: {31: 30, 32: 40}[pid],
                               tree_reader=lambda root: (900, 3),
                               clock=lambda: next(times))
        self.assertEqual(result["combined_rss_bytes"], 70)
        self.assertEqual(result["allocated_file_bytes"], 900)

    def test_tree_counts_entire_root_once_and_no_symlinks(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"one").write_bytes(b"x"*8192)
            (root/"child").mkdir()
            (root/"child"/"two").write_bytes(b"y")
            allocated, count = allocated_tree(root)
            self.assertEqual(count, 2)
            self.assertGreaterEqual(allocated, 8192)
            (root/"child"/"link").symlink_to(root/"one")
            with self.assertRaises(IncompleteSampling):
                allocated_tree(root)

    def test_transient_walk_restarts_entire_census_within_pair_bound(self):
        for elapsed in (100, 250_000_001):
            with self.subTest(elapsed=elapsed):
                times = iter((0, 1, 2, 3, 4, elapsed))
                with patch(__name__ + ".allocated_tree", side_effect=[
                    TransientTreeMutation("filesystem entry vanished during walk"),
                    TransientTreeMutation("filesystem entry vanished during walk"), (900, 3)
                ]) as tree:
                    measure = lambda: paired_sample(".", ((31, 1), (32, 1)),
                        identity_reader=lambda pid: (pid, 1), rss_reader=lambda pid: 40,
                        tree_reader=tree, clock=lambda: next(times), pause=lambda _: None)
                    if elapsed > 250_000_000:
                        with self.assertRaises(IncompleteSampling):
                            measure()
                    else:
                        result = measure()
                        self.assertEqual(result["allocated_file_bytes"], 900)
                        self.assertEqual(result["tree_restarts"], 2)
                        self.assertEqual(validate_samples([result, sample(200)],
                            expected_identities=((31, 1), (32, 1)))["whole_tree_restarts"], 2)
                    self.assertEqual(tree.call_count, 3)

    def test_repeated_disappearance_or_other_walk_error_fails_closed(self):
        for exc, calls in ((TransientTreeMutation("filesystem entry vanished during walk"), MAX_TREE_RESTARTS+1),
                           (IncompleteSampling("unsupported synthetic artifact"), 1)):
            with self.subTest(calls=calls):
                with patch(__name__ + ".allocated_tree", side_effect=exc) as tree:
                    with self.assertRaises(IncompleteSampling):
                        paired_sample(".", ((31, 1), (32, 1)),
                            identity_reader=lambda pid: (pid, 1), rss_reader=lambda pid: 40,
                            tree_reader=tree)
                    self.assertEqual(tree.call_count, calls)

    def test_rewalk_cannot_start_after_pair_deadline(self):
        times = iter((0, 250_000_001))
        with patch(__name__ + ".allocated_tree",
                   side_effect=TransientTreeMutation("filesystem entry vanished during walk")) as tree:
            with self.assertRaisesRegex(IncompleteSampling, "pair span"):
                paired_sample(".", ((31, 1), (32, 1)),
                    identity_reader=lambda pid: (pid, 1), rss_reader=lambda pid: 40,
                    tree_reader=tree, clock=lambda: next(times), pause=lambda _: None)
            self.assertEqual(tree.call_count, 1)

    def test_monitor_initial_and_final_samples_even_when_stop_is_immediate(self):
        pids, output, startup = Queue(), Queue(), Queue()
        pids.put(("builder", (31, 1)))
        pids.put(("serving", (32, 1)))
        stop = Event()
        stop.set()
        with patch("scripts.private_property_synchronized_resource_sampler.paired_sample",
                   side_effect=[sample(100), sample(200)]) as observation:
            monitor(".", pids, stop, output, startup)
        self.assertEqual(startup.get_nowait(), {"ok": True})
        result = output.get_nowait()
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["sample_count"], 2)
        self.assertEqual(observation.call_count, 2)

    def test_monitor_start_failure_has_only_fixed_reason_and_no_verdict(self):
        for error, reason in ((IncompleteSampling("missing or invalid RSS"), "missing or invalid RSS"),
                              (IncompleteSampling("private arbitrary detail"), "unclassified monitor failure")):
            pids, output, startup = Queue(), Queue(), Queue()
            pids.put(("builder", (31, 1)))
            pids.put(("serving", (32, 1)))
            with patch("scripts.private_property_synchronized_resource_sampler.paired_sample",
                       side_effect=error):
                monitor(".", pids, Event(), output, startup)
            self.assertEqual(startup.get_nowait(), {"ok": False, "reason": reason})
            self.assertEqual(output.get_nowait(), {"ok": False, "reason": reason})

    def test_walk_disappearance_is_typed_but_other_os_errors_are_not(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch("os.walk", return_value=[(folder, [], ["vanished"])]):
                with self.assertRaises(TransientTreeMutation):
                    allocated_tree(root)
            with patch("os.walk", side_effect=PermissionError("private path")):
                with self.assertRaises(IncompleteSampling) as caught:
                    allocated_tree(root)
                self.assertNotIsInstance(caught.exception, TransientTreeMutation)

    def test_bad_stat_or_missing_rss(self):
        with patch("pathlib.Path.read_text", return_value="invalid"):
            with self.assertRaises(IncompleteSampling):
                proc_identity(100)
            with self.assertRaises(IncompleteSampling):
                proc_rss(100)
        with self.assertRaises(IncompleteSampling):
            proc_identity(0)


if __name__ == "__main__":
    unittest.main()

