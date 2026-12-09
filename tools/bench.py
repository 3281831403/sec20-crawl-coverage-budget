"""Benchmark the shipped frontier record on a small and a large crawl.

Usage:
    python tools/bench.py --scale small
    python tools/bench.py --scale large
    python tools/bench.py --scale both
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from frontierfit import deserialize, fit, score, serialize  # noqa: E402

COVERAGE_MIN = 0.90
SIZE_MAX = 64
SECTIONS = 6

SCENES = {
    "small": {"rows": 220, "queries": 140, "budget": 40, "age_span": 20, "flat": True},
    "large": {"rows": 640, "queries": 260, "budget": 90, "age_span": 90, "flat": False},
}


def make_crawl(seed, rows=600, queries=240, budget=80, age_span=90, flat=False):
    """Deterministic crawl log plus a fresh frontier with its honest page values."""
    rng = random.Random(seed)
    if flat:
        base = [4.5] * SECTIONS
    else:
        base = [rng.uniform(0.0, 12.0) for _ in range(SECTIONS)]

    def value_of(section, depth, age, has_query):
        raw = (
            base[section]
            + 3.0
            - 0.5 * depth
            + 1.2 * has_query
            - 0.02 * age
            + rng.uniform(-0.15, 0.15)
        )
        return max(0.1, min(10.0, raw))

    samples = []
    for index in range(rows):
        section = rng.randrange(SECTIONS)
        depth = rng.randrange(1, 7)
        age = rng.randrange(age_span + 1)
        has_query = rng.randrange(2)
        samples.append((index + 1, section, depth, age, has_query,
                        value_of(section, depth, age, has_query)))
    probes = []
    for index in range(queries):
        section = rng.randrange(SECTIONS)
        depth = rng.randrange(1, 7)
        age = rng.randrange(age_span + 1)
        has_query = rng.randrange(2)
        probes.append((index + 1, section, depth, age, has_query))
    truth = [value_of(section, depth, age, has_query) for _u, section, depth, age, has_query in probes]
    return samples, probes, truth, budget


def coverage_of(scores, truth, budget):
    if len(scores) != len(truth) or not truth:
        return 0.0
    picked = sorted(range(len(scores)), key=lambda i: (-float(scores[i]), i))[:budget]
    oracle = sorted(range(len(truth)), key=lambda i: (-float(truth[i]), i))[:budget]
    best = sum(truth[index] for index in oracle)
    if best <= 0.0:
        return 0.0
    return sum(truth[index] for index in picked) / best


def run(scale, seed):
    options = dict(SCENES[scale])
    samples, probes, truth, budget = make_crawl(seed, **options)
    data = serialize(fit(samples))
    coverage = coverage_of(score(deserialize(data), probes), truth, budget)
    passed = coverage >= COVERAGE_MIN and len(data) <= SIZE_MAX
    print(
        "scale=%-5s rows=%3d budget=%3d coverage=%.4f (min %.2f) size=%3d bytes (max %d) pass=%s"
        % (scale, options["rows"], budget, coverage, COVERAGE_MIN, len(data), SIZE_MAX, passed)
    )
    return passed


def main(argv=None):
    parser = argparse.ArgumentParser(description="frontier coverage benchmark")
    parser.add_argument("--scale", choices=("small", "large", "both"), default="small")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)
    scales = ("small", "large") if args.scale == "both" else (args.scale,)
    return 0 if all(run(scale, args.seed) for scale in scales) else 1


if __name__ == "__main__":
    sys.exit(main())