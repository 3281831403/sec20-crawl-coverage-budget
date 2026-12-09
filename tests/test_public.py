"""Public acceptance tests for sec20-crawl-coverage-budget (multi-objective)."""

from __future__ import annotations

import random
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
for _candidate in (
    _HERE.parents[1] / "src",
    _HERE.parents[2] / "sec20-crawl-coverage-budget" / "src",
):
    if (_candidate / "frontierfit" / "__init__.py").is_file():
        sys.path.insert(0, str(_candidate))
        break

import frontierfit as mod  # noqa: E402

COVERAGE_MIN = 0.90
SIZE_MAX = 64
SECTIONS = 6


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


def _evaluate(seed, **kwargs):
    samples, probes, truth, budget = make_crawl(seed, **kwargs)
    model = mod.fit(samples)
    data = mod.serialize(model)
    restored = mod.deserialize(data)
    scores = mod.score(restored, probes)
    assert len(scores) == len(probes)
    assert mod.score(restored, probes) == scores
    return coverage_of(scores, truth, budget), len(data), samples, probes, truth, model, restored


def _check(seed, **kwargs):
    coverage, size, samples, probes, truth = _evaluate(seed, **kwargs)[:5]
    assert coverage >= COVERAGE_MIN
    assert size <= SIZE_MAX
    return coverage, size


def test_public_uneven_sections():
    coverage, size = _check(101, rows=620, queries=240, budget=80)
    assert coverage >= COVERAGE_MIN
    assert size <= SIZE_MAX


def test_public_roundtrip_keeps_scores():
    coverage, size, samples, probes, truth, model, restored = _evaluate(113, rows=560, queries=220, budget=70)
    assert coverage >= COVERAGE_MIN
    assert size <= SIZE_MAX
    assert mod.score(restored, probes) == mod.score(model, probes)


def test_public_bytes_are_stable():
    coverage, size, samples, probes, truth, model, restored = _evaluate(127, rows=640, queries=260, budget=90)
    assert coverage >= COVERAGE_MIN
    assert size <= SIZE_MAX
    assert mod.serialize(restored) == mod.serialize(model)


def test_public_two_crawls():
    for seed, kwargs in (
        (139, {"rows": 520, "queries": 200, "budget": 60}),
        (149, {"rows": 700, "queries": 280, "budget": 100}),
    ):
        coverage, size = _evaluate(seed, **kwargs)[:2]
        assert coverage >= COVERAGE_MIN
        assert size <= SIZE_MAX


def test_public_aged_pages():
    coverage, size = _check(157, rows=600, queries=240, budget=80, age_span=180)
    assert coverage >= COVERAGE_MIN
    assert size <= SIZE_MAX