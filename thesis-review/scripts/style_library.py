"""Opt-in, local-only style library: metrics, not prose."""

from discourse import style
from word import load
from profiles import read


def extend(own, samples, discipline, prior=None):
    records = {x["sha256"]: x for x in (prior or {}).get("entries", [])}
    for kind, paths in [("own", own), ("example", samples)]:
        for path in paths:
            record = style(load(path))
            old = records.get(record["sha256"])
            if old and old["kind"] != kind:
                raise ValueError(
                    "A source cannot be both an exemplar and personal work"
                )
            records[record["sha256"]] = dict(record, kind=kind, discipline=discipline)
    if not records:
        raise ValueError("Specify --own or --sample")
    return dict(schema="thesisreview-style-1", entries=list(records.values()))


def read_library(path):
    lib = read(path)
    if lib.get("schema") != "thesisreview-style-1" or not isinstance(
        lib.get("entries"), list
    ):
        raise ValueError("Invalid writing library")
    if len({x["sha256"] for x in lib["entries"]}) != len(lib["entries"]):
        raise ValueError("Duplicate style source")
    return lib
