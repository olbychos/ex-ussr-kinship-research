#!/usr/bin/env python3
"""Review a saved Nyshporka text search (`nysh search ... --json`). Offline, never runs Nyshporka."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

if __package__:
    from .gedcom_sources import clean_output
    from .research_common import bounded_file_bytes, configure_utf8_stdio, fingerprint
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from gedcom_sources import clean_output
    from research_common import bounded_file_bytes, configure_utf8_stdio, fingerprint

MAX_BYTES = 32 * 1024 * 1024
# Nyshporka warnings that make a short or empty result weaker than it looks.
LIMITING = {"no_denominator", "stale_catalog", "source_unavailable", "no_registry_yet", "case_dir_unknown",
            "outside_pack_scope", "searched_by_older_model", "search_stopped", "partial_index",
            "case_not_read", "bad_query"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value, message):
    require(isinstance(value, str) and value.strip(), message)
    return value.strip()


def load(path):
    raw = bounded_file_bytes(path, MAX_BYTES)
    require(raw is not None, "Missing input file")
    data = json.loads(raw.decode("utf-8-sig"))
    require(isinstance(data, dict) and data.get("v") == 1 and isinstance(data.get("ok"), bool),
            "Expected a Nyshporka response saved with --json")
    # A refusal contains no hits. Reading it as zero would report an unsearched book as empty.
    require(data["ok"], "Nyshporka refused this search. It is not an empty result")
    require(isinstance(data.get("data"), dict) and isinstance(data["data"].get("hits"), list), "Missing hits")
    return data


def count(value):
    require(value is None or (type(value) is int and value >= 0), "Invalid count")
    return value


def review(envelope):
    data = envelope["data"]
    source = data.get("coverage")
    # Records, pages and "all" use other denominators and hit fields.
    require(isinstance(source, dict) and "runs" in source, "Only text search is supported (--where decode)")
    warnings = envelope.get("warnings") or []
    require(isinstance(warnings, list) and all(isinstance(w, dict) and isinstance(w.get("code"), str)
                                               for w in warnings), "Invalid warnings")
    shown = len(data["hits"])
    total = count(data.get("total"))
    result = {"runs": count(source.get("runs")), "pages": count(source.get("pages")),
              "unindexed": count(source.get("unindexed")), "threshold": source.get("thresh"),
              "scope": source.get("scope"), "reference": source.get("shifra") or "",
              "spellings": source.get("stems") or [], "shown": shown, "total": total,
              "warnings": [w["code"] for w in warnings], "complete": False}
    flags = sorted({w["code"] for w in warnings} & LIMITING)
    if (envelope.get("stale") or {}).get("is"):
        flags.append("stale")
    if result["unindexed"] and "partial_index" not in flags:
        flags.append("partial_index")
    if not result["runs"] or not result["pages"]:
        flags.append("nothing-searched")
    if total is None or total > shown:
        flags.append("possibly-truncated")
    result["flags"] = flags
    return result


def candidates(hits, reference):
    items = []
    for hit in hits:
        require(isinstance(hit, dict), "Invalid hit")
        run, page = text(hit.get("name"), "Missing run name"), text(hit.get("page"), "Missing page")
        line = hit.get("line_no")
        require(type(line) is int and line > 0, "Invalid line number")
        score = hit.get("score")
        require(type(score) in (int, float) and math.isfinite(score), "Invalid score")
        own = hit.get("shifra") or ""
        require(isinstance(own, str), "Invalid archival reference")
        # Keep the reference Nyshporka attached to the hit. The option only fills a gap.
        cited = own.strip() or reference
        require(cited, "A hit has no archival reference. Supply a checked one with --reference")
        context = hit.get("context") or {}
        items.append({"id": fingerprint([cited, run, page, line]),
                      "source_title": f"Nyshporka candidate | {cited} | {page}",
                      "archival_reference": f"{cited}, {page}", "source_type": "index",
                      "independence_group": "register-" + fingerprint(cited),
                      "summary": "Machine-read candidate. Verify the whole act, role and original scan before use.",
                      "snapshot": {"run": run, "page": page, "line_no": line, "score": score,
                                   "matched": hit.get("matched") or "", "line": hit.get("line") or "",
                                   "before": context.get("before") or [], "after": context.get("after") or [],
                                   "spelling": hit.get("stem") or "", "second_reading": hit.get("alt")}})
    return items


def run(args):
    envelope = load(args.hits)
    coverage = review(envelope)
    items = candidates(envelope["data"]["hits"], args.reference.strip())
    if args.manual:
        return {"source": "manual", "source_or_domain": "Nyshporka (local text search)",
                "query": {"q": args.query, "reference": args.reference}, "items": items, "coverage": coverage}
    return {"coverage": coverage, "candidates": items}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hits", type=Path, required=True, help="saved output of nysh search ... --json")
    parser.add_argument("--query", required=True, help="the surname or word searched, for the log")
    parser.add_argument("--reference", default="", help="checked archival reference for hits that lack one")
    parser.add_argument("--manual", action="store_true", help="prepare register_search.py input for review")
    args = parser.parse_args(argv)
    if not args.query.strip():
        parser.error("Empty query")
    try:
        result = run(args)
        require(clean_output(result) == result, "Remove credentials from source data")
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as error:
        reason = str(error) if type(error) is ValueError else "Check the file and its format"
        print(f"{reason}. No result exported.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    configure_utf8_stdio()
    sys.exit(main())
