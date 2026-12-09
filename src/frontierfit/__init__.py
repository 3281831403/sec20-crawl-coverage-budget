"""Frontier scores from a hand-tuned rule of thumb.

The rule prefers shallow links and pages with query parameters and never looks
at which part of the site a link belongs to, so the frontier spends its budget
on whichever sections happen to be shallow.
"""

from __future__ import annotations

import struct

HEADER = b"FR1"


def fit(samples):
    _ = samples
    return {"version": 1}


def score(model, queries):
    out = []
    for _url, _section, depth, _age, has_query in queries:
        out.append(10.0 - 0.5 * float(depth) + 1.2 * float(has_query))
    return out


def serialize(model):
    return HEADER + struct.pack(">B", model["version"])


def deserialize(data):
    data = bytes(data)
    if len(data) != len(HEADER) + 1 or not data.startswith(HEADER):
        raise ValueError("bad frontier record")
    return {"version": data[len(HEADER)]}