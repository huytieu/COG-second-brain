#!/usr/bin/env python3
"""Probabilistic Pivot Tournament: best-of-N selection in O(N*k) comparisons.

The arithmetic and pairing schedule mirror `llm_verifier.pivot_tournament`
from llm-as-a-verifier/TurboAgent (Apache-2.0). Written as pure stdlib on
purpose: a selection should not need a Python environment beyond Python 3.

The script never calls a model. It decides WHICH pairs to judge and does the
aggregation. The judging itself is one fresh-context judge per pair (a second
model or a fresh-context reviewer), dispatched by the lead. There are two
phases, because the pivots are chosen from the first phase's results:

    plan      -> ring pairs to judge          (phase A)
    pivots    -> pivot set + pivot-round pairs (phase B, needs phase A scores)
    select    -> winner, ranking, scores      (needs all scores)
    converged -> should we even bother        (run before phase A)
    reward    -> turn a judge's grade spread into a reward in [0, 1]

Scores file is JSON: [{"a": 0, "b": 2, "ra": 0.81, "rb": 0.62}, ...]
where `ra` is the reward for the candidate that sat in slot A. Rewards are
expectations over the judge's weighted grades, in [0, 1].
"""

import argparse
import difflib
import itertools
import json
import math
import os
import random
import re
import sys


# --------------------------------------------------------------- schedule

def ring_cycle(n, seed):
    """The n directed adjacent pairs of a random Hamiltonian cycle.

    This is the bias control: every candidate appears exactly once in slot A
    and exactly once in slot B, so a judge's position preference adds the
    same constant to everyone and cancels.
    """
    if n <= 1:
        return []
    perm = list(range(n))
    random.Random(seed).shuffle(perm)
    return [(perm[t], perm[(t + 1) % n]) for t in range(n)]


def pivot_round_pairs(n, pivots):
    """Every non-pivot vs every pivot, plus pivot vs pivot. Non-pivots take
    slot A; within the pivot set the lower index takes slot A."""
    pivot_set = set(pivots)
    non_pivots = [i for i in range(n) if i not in pivot_set]
    pairs = [(i, p) for i in non_pivots for p in pivots]
    pairs += list(itertools.combinations(sorted(pivots), 2))
    return pairs


def cost(n, k):
    k = min(k, n)
    return n + k * (n - k) + (k * (k - 1)) // 2


def balanced_pairs(n):
    """Every ordered pair. Each candidate meets each other candidate once in
    slot A and once in slot B, so opponent sets are uniform and the whole
    ordering is meaningful, not just the argmax. Costs n(n-1)."""
    return [(i, j) for i in range(n) for j in range(n) if i != j]


# --------------------------------------------------------------- scoring

def bradley_terry(ra, rb):
    """p(a beats b) on rewards in [0, 1]. A narrow win counts for less than
    a blowout, which is the point of scoring rather than voting."""
    return 1.0 / (1.0 + math.exp(-(ra - rb)))


def accumulate(pairs, lookup, w, c):
    for a, b in pairs:
        hit = lookup.get((a, b))
        if hit is None:
            continue
        p = bradley_terry(*hit)
        w[a] += p
        c[a] += 1
        w[b] += 1.0 - p
        c[b] += 1


def mean_preference(n, pairs, lookup):
    w, c = [0.0] * n, [0] * n
    accumulate(pairs, lookup, w, c)
    return [w[i] / c[i] if c[i] else 0.0 for i in range(n)]


def select_pivots(scores, k):
    k = min(k, len(scores))
    order = sorted(range(len(scores)), key=lambda i: (-scores[i], i))
    return sorted(order[:k])


def load_scores(path):
    if not path or not os.path.exists(path):
        return {}, []
    with open(path) as f:
        rows = json.load(f)
    lookup = {}
    for r in rows:
        lookup[(int(r["a"]), int(r["b"]))] = (float(r["ra"]), float(r["rb"]))
    return lookup, rows


def require(lookup, pairs, phase):
    missing = [p for p in pairs if p not in lookup]
    if missing:
        pretty = ", ".join(f"{a}v{b}" for a, b in missing)
        sys.exit(f"error: {len(missing)} {phase} pair(s) unjudged: {pretty}")


# --------------------------------------------------------------- commands

def cmd_plan(a):
    if getattr(a, "balanced", False):
        pairs = balanced_pairs(a.n)
        emit(a, {
            "phase": "balanced",
            "n": a.n,
            "pairs": [{"slot_a": x, "slot_b": y} for x, y in pairs],
            "total_cost_estimate": len(pairs),
            "note": ("Balanced round robin: every candidate meets every "
                     "other in both slots, so the full ranking is "
                     "trustworthy. One phase, no pivots. Judge all pairs, "
                     "then `select --balanced`."),
        })
        return
    pairs = ring_cycle(a.n, a.seed)
    emit(a, {
        "phase": "ring",
        "n": a.n,
        "pairs": [{"slot_a": x, "slot_b": y} for x, y in pairs],
        "total_cost_estimate": cost(a.n, a.pivots),
        "note": ("Judge each pair with a fresh-context judge. Every "
                 "candidate sits in slot A once and slot B once."),
    })


def cmd_pivots(a):
    ring = ring_cycle(a.n, a.seed)
    lookup, _ = load_scores(a.scores)
    require(lookup, ring, "ring")
    ring_scores = mean_preference(a.n, ring, lookup)
    pivots = select_pivots(ring_scores, a.pivots)
    pairs = [p for p in pivot_round_pairs(a.n, pivots) if p not in lookup]
    emit(a, {
        "phase": "pivot",
        "pivots": pivots,
        "ring_scores": [round(s, 4) for s in ring_scores],
        "pairs": [{"slot_a": x, "slot_b": y} for x, y in pairs],
        "already_judged": len(pivot_round_pairs(a.n, pivots)) - len(pairs),
    })


def cmd_select(a):
    if getattr(a, "balanced", False):
        pairs = balanced_pairs(a.n)
        lookup, _ = load_scores(a.scores)
        require(lookup, pairs, "balanced")
        scores = mean_preference(a.n, pairs, lookup)
        ranking = sorted(range(a.n), key=lambda i: (-scores[i], i))
        top = [i for i in range(a.n) if abs(scores[i] - max(scores)) < 1e-9]
        emit(a, {
            "winner": ranking[0],
            "ranking": ranking,
            "scores": [round(s, 4) for s in scores],
            "comparisons": len(pairs),
            "tied_at_top": top if len(top) > 1 else [],
            "warning": ("every candidate scored identically. The judge is "
                        "saturating: widen the criteria or ask for weighted "
                        "grades.") if len(top) == a.n and a.n > 1 else None,
        })
        return
    ring = ring_cycle(a.n, a.seed)
    lookup, rows = load_scores(a.scores)
    require(lookup, ring, "ring")
    ring_scores = mean_preference(a.n, ring, lookup)
    pivots = select_pivots(ring_scores, a.pivots)
    pr = pivot_round_pairs(a.n, pivots)
    require(lookup, pr, "pivot-round")

    scores = mean_preference(a.n, ring + pr, lookup)
    ranking = sorted(range(a.n), key=lambda i: (-scores[i], i))
    top = [i for i in range(a.n) if abs(scores[i] - max(scores)) < 1e-9]
    emit(a, {
        "winner": ranking[0],
        # PPT is a selector, not a ranker. Pivots are compared against
        # everyone; non-pivots are only compared against pivots and their
        # two ring neighbours, so mean preference is taken over unequal
        # opponent sets. The argmax is what the schedule guarantees. The
        # tail order is indicative only -- verified against a synthetic
        # ground truth where the true 2nd place landed 4th.
        "ranking_indicative": ranking,
        "ranking_caveat": ("only `winner` is meaningful. Positions below it "
                           "come from unequal opponent sets and no value of "
                           "--pivots fixes that, because the ring pass "
                           "overlaps the pivot rounds. Use `plan --balanced` "
                           "if you need a real ordering."),
        "scores": [round(s, 4) for s in scores],
        "pivots": pivots,
        "comparisons": len(set(ring + pr)),
        "tied_at_top": top if len(top) > 1 else [],
        "warning": ("every candidate scored identically, so the winner is "
                    "just the lowest index. The judge is saturating: widen "
                    "the criteria or ask for weighted grades.")
        if len(top) == a.n and a.n > 1 else None,
    })


def _normalize(text):
    return re.sub(r"\s+", " ", text.strip().lower())


def cmd_converged(a):
    paths = sorted(a.files)
    texts = []
    for p in paths:
        with open(p) as f:
            texts.append(_normalize(f.read()))

    n = len(texts)
    best_i, best_group = 0, []
    for i in range(n):
        group = [j for j in range(n)
                 if difflib.SequenceMatcher(None, texts[i], texts[j])
                 .ratio() >= a.threshold]
        if len(group) > len(best_group):
            best_i, best_group = i, group

    converged = len(best_group) > n / 2
    emit(a, {
        "converged": converged,
        "n": n,
        "agreeing": best_group,
        "representative": best_i,
        "representative_path": paths[best_i] if paths else None,
        "threshold": a.threshold,
        "note": ("A strict majority agree above the similarity threshold, so "
                 "a tournament cannot change the answer. Take the "
                 "representative and skip to the gate.") if converged else
                ("No majority agrees. Run the tournament."),
    })


GRADES = "ABCDEFGHIJKLMNOPQRST"


def grade_value(letter):
    """A maps to 1.0 and T maps to 0.0, in 20 even steps."""
    letter = letter.strip().upper()
    if letter not in GRADES:
        raise ValueError("grade must be a letter A-T: %r" % letter)
    return (len(GRADES) - GRADES.index(letter) - 1) / (len(GRADES) - 1)


def parse_dist(text):
    """Parse 'A:0.6, B:0.3' into [(letter, weight)]."""
    pairs = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        letter, _, weight = part.partition(":")
        pairs.append((letter.strip().upper(), float(weight)))
    return pairs


def expected_reward(dist_text, fallback_letter=None):
    """Expectation of grade value over the judge's weights. Falls back to the
    single letter only when the spread is unusable."""
    try:
        pairs = parse_dist(dist_text or "")
        total = sum(w for _, w in pairs)
        if pairs and total > 0 and all(w >= 0 for _, w in pairs):
            return sum(grade_value(l) * w for l, w in pairs) / total
    except ValueError:
        pass
    if fallback_letter:
        return grade_value(fallback_letter)
    raise ValueError("no usable grade spread and no fallback letter")


def cmd_reward(a):
    try:
        r = expected_reward(a.dist, a.letter)
    except ValueError as e:
        sys.exit("error: %s" % e)
    emit(a, {"reward": round(r, 4)})


def emit(a, payload):
    if a.json:
        print(json.dumps(payload, indent=2))
        return
    for key, value in payload.items():
        if value is None or value == []:
            continue
        if key == "pairs":
            print("pairs to judge (slot_a vs slot_b):")
            for p in value:
                print(f"  {p['slot_a']} vs {p['slot_b']}")
        else:
            print(f"{key}: {value}")


def main():
    ap = argparse.ArgumentParser(
        prog="tournament.py",
        description="Pivot-tournament pairing schedule and aggregation. "
                    "Calls no model.")
    ap.add_argument("--json", action="store_true", default=False,
                    help="machine-readable output (either side of the subcommand)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, scores=False):
        # --json accepted before OR after the subcommand; argparse only
        # honors a top-level flag in the leading position, and
        # `plan -n 3 --json` is the order everyone actually types.
        p.add_argument("--json", action="store_true", dest="json",
                       default=None, help=argparse.SUPPRESS)
        p.add_argument("-n", type=int, required=True, help="candidate count")
        p.add_argument("--pivots", type=int, default=2, help="k (default 2)")
        p.add_argument("--seed", type=int, default=0, help="ring seed")
        if scores:
            p.add_argument("--scores", required=True, help="scores JSON path")

    p_plan = sub.add_parser("plan", help="phase A: ring pairs to judge")
    common(p_plan)
    p_plan.add_argument("--balanced", action="store_true",
                        help="full round robin, both slots: n(n-1) calls, "
                             "trustworthy ranking instead of just a winner")
    common(sub.add_parser("pivots", help="phase B: pivots + their pairs"), True)
    p_sel = sub.add_parser("select", help="winner, ranking, scores")
    common(p_sel, True)
    p_sel.add_argument("--balanced", action="store_true",
                       help="aggregate a balanced round robin")

    c = sub.add_parser("converged", help="skip the tournament if they agree")
    c.add_argument("--json", action="store_true", dest="json", default=None,
                   help=argparse.SUPPRESS)
    c.add_argument("files", nargs="+", help="candidate files, any order")
    c.add_argument("--threshold", type=float, default=0.93,
                   help="similarity ratio counting as agreement (default .93)")

    r = sub.add_parser("reward", help="grade spread to reward in [0, 1]")
    r.add_argument("--json", action="store_true", dest="json", default=None,
                   help=argparse.SUPPRESS)
    r.add_argument("--dist", default="",
                   help="the judge's spread, for example 'A:0.6,B:0.3,C:0.1'")
    r.add_argument("--letter", default=None,
                   help="single-letter fallback when --dist is unusable")

    argv = sys.argv[1:]
    a = ap.parse_args(argv)
    if a.json is None:
        a.json = False
    a.json = a.json or "--json" in argv
    {"plan": cmd_plan, "pivots": cmd_pivots,
     "select": cmd_select, "converged": cmd_converged,
     "reward": cmd_reward}[a.cmd](a)


if __name__ == "__main__":
    main()
