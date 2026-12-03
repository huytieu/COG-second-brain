#!/usr/bin/env python3
"""Hermetic tests for tournament.py. Run: python3 test_tournament.py"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "tournament.py")
sys.path.insert(0, HERE)
import tournament as t  # noqa: E402


def run(*args):
    return subprocess.run([sys.executable, SCRIPT] + list(args),
                          capture_output=True, text=True)


def rows_for(pairs, quality):
    """Judge rows where reward equals the candidate's quality in [0, 1]."""
    return [{"a": a, "b": b, "ra": quality[a], "rb": quality[b]}
            for a, b in pairs]


class ScheduleTests(unittest.TestCase):
    def test_ring_puts_each_candidate_in_each_slot_once(self):
        for n in (2, 3, 5, 8):
            pairs = t.ring_cycle(n, seed=7)
            self.assertEqual(sorted(a for a, _ in pairs), list(range(n)))
            self.assertEqual(sorted(b for _, b in pairs), list(range(n)))

    def test_cost_matches_pair_count(self):
        n, k = 5, 2
        ring = t.ring_cycle(n, 0)
        pivots = [0, 1]
        extra = t.pivot_round_pairs(n, pivots)
        self.assertEqual(t.cost(n, k), n + len(extra))
        self.assertEqual(len(ring), n)

    def test_balanced_pairs_cover_both_slots(self):
        pairs = t.balanced_pairs(4)
        self.assertEqual(len(pairs), 12)
        self.assertIn((0, 1), pairs)
        self.assertIn((1, 0), pairs)


class RewardTests(unittest.TestCase):
    def test_grade_endpoints(self):
        self.assertEqual(t.grade_value("A"), 1.0)
        self.assertEqual(t.grade_value("T"), 0.0)

    def test_spread_separates_near_equals(self):
        sure = t.expected_reward("A:1.0")
        hedged = t.expected_reward("A:0.6,B:0.4")
        self.assertGreater(sure, hedged)

    def test_fallback_letter(self):
        self.assertEqual(t.expected_reward("junk", "A"), 1.0)

    def test_no_fallback_raises(self):
        with self.assertRaises(ValueError):
            t.expected_reward("junk")


class SelectionTests(unittest.TestCase):
    def test_select_finds_best_candidate(self):
        n = 5
        quality = [0.3, 0.9, 0.5, 0.2, 0.6]
        ring = t.ring_cycle(n, 0)
        scores = rows_for(ring, quality)
        lookup = {(r["a"], r["b"]): (r["ra"], r["rb"]) for r in scores}
        ring_scores = t.mean_preference(n, ring, lookup)
        pivots = t.select_pivots(ring_scores, 2)
        scores += rows_for(t.pivot_round_pairs(n, pivots), quality)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "scores.json")
            with open(path, "w") as f:
                json.dump(scores, f)
            r = run("select", "-n", str(n), "--scores", path, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["winner"], 1)

    def test_missing_rows_are_a_hard_error(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "scores.json")
            with open(path, "w") as f:
                json.dump([], f)
            r = run("select", "-n", "3", "--scores", path)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("unjudged", r.stderr)

    def test_balanced_ranking_recovers_order(self):
        n = 4
        quality = [0.2, 0.8, 0.5, 0.65]
        scores = rows_for(t.balanced_pairs(n), quality)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "scores.json")
            with open(path, "w") as f:
                json.dump(scores, f)
            r = run("select", "-n", str(n), "--scores", path,
                    "--balanced", "--json")
        self.assertEqual(json.loads(r.stdout)["ranking"], [1, 3, 2, 0])

    def test_saturated_judge_warns(self):
        n = 3
        scores = rows_for(t.balanced_pairs(n), [1.0, 1.0, 1.0])
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "scores.json")
            with open(path, "w") as f:
                json.dump(scores, f)
            r = run("select", "-n", str(n), "--scores", path,
                    "--balanced", "--json")
        self.assertIn("saturating", json.loads(r.stdout)["warning"])


class CliTests(unittest.TestCase):
    def test_help(self):
        r = run("--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("reward", r.stdout)

    def test_plan_json(self):
        r = run("plan", "-n", "3", "--json")
        data = json.loads(r.stdout)
        self.assertEqual(len(data["pairs"]), 3)

    def test_converged(self):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for i, text in enumerate(["same text here", "same text here",
                                      "totally different words"]):
                p = os.path.join(d, "c%d.md" % i)
                with open(p, "w") as f:
                    f.write(text)
                paths.append(p)
            r = run("converged", "--json", *paths)
        self.assertTrue(json.loads(r.stdout)["converged"])

    def test_reward_cli(self):
        r = run("reward", "--dist", "A:1.0", "--json")
        self.assertEqual(json.loads(r.stdout)["reward"], 1.0)


if __name__ == "__main__":
    unittest.main()
