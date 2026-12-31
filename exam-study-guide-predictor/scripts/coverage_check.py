#!/usr/bin/env python3
"""Check a course inventory (course.json) against the original sources (sources.json).

    python coverage_check.py course.json --sources inventory/sources.json
        [--report coverage.md]

Exit code 1 means the guide may not claim full coverage. The checks are
structural: passing them does not prove the explanations are complete or right.
The schema is in references/learning-and-coverage.md.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

PRIORITIES = ["FOUNDATIONAL", "MAJOR", "CRITICAL"]
RECOGNITION = {"mcq", "tf"}
PRODUCTION = {"written", "drawn"}
# a real paper, or what earlier students remember of one
HISTORY = {"past_exam", "recalled_exam"}
LEVELS = ("overview", "intuitive", "scientific", "exam")


def stage_of(item: dict) -> str:
    """What answering this item can demonstrate."""
    if item.get("kind") in RECOGNITION:
        return "recognition"
    if item.get("kind") in ("draw", "label"):
        return "drawn" if item["kind"] == "draw" else "recall"
    if item.get("production") in ("recognition", "recall", "written", "drawn"):
        return item["production"]
    return "written" if item.get("kind") == "essay" else "recall"


def priority_floor(concept: dict, course: dict) -> str:
    """The lowest priority a concept may have. Past papers can raise it, never lower it."""
    topic = next((t for t in course.get("topics", []) if t["id"] == concept.get("topic")), {})
    n_slides = len(set(topic.get("slides", [])) | set(concept.get("slides", [])))
    dims = concept.get("importance", {})
    high = dims.get("scientific") == "high" or dims.get("foundational") == "high"
    dependents = sum(concept["id"] in c.get("prerequisites", []) for c in course.get("concepts", []))
    evidence = concept.get("evidence", [])
    strong = any(e.get("kind") in HISTORY | {"lecturer"} for e in evidence)
    drawable = bool(concept.get("diagram"))
    if (high and (strong or n_slides >= 4 or dependents >= 3)) or (strong and n_slides >= 4):
        return "CRITICAL"
    if high or strong or drawable or n_slides >= 3 or dependents >= 2:
        return "MAJOR"
    return "FOUNDATIONAL"


def effective_priority(concept: dict, course: dict) -> str:
    floor = priority_floor(concept, course)
    given = concept.get("priority")
    if given in PRIORITIES and PRIORITIES.index(given) > PRIORITIES.index(floor):
        return given
    return floor


def check(course: dict, sources: dict, base: Path = Path(".")) -> tuple[list, list, dict]:
    errors: list[tuple[str, str]] = []
    warnings: list[tuple[str, str]] = []
    err = lambda code, msg: errors.append((code, msg))
    warn = lambda code, msg: warnings.append((code, msg))

    topics = course.get("topics", [])
    concepts = course.get("concepts", [])
    items = course.get("items", [])
    diagrams = course.get("diagrams", [])
    for label, rows in (("topic", topics), ("concept", concepts), ("item", items), ("diagram", diagrams)):
        for key, n in Counter(r.get("id") for r in rows).items():
            if not key:
                err("no-id", f"a {label} has no id")
            elif n > 1:
                err("duplicate-id", f"{label} id {key} used {n} times")

    topic_ids = {t.get("id") for t in topics}
    concept_ids = {c.get("id") for c in concepts}
    diagram_by_id = {d.get("id"): d for d in diagrams}

    # --- slides: every original slide must be accounted for ---
    source_slides = {s["id"]: s for s in sources.get("slides", [])}
    if not source_slides:
        err("no-sources", "sources.json lists no slides; coverage cannot be claimed")
    reviewed = {s["id"]: s for s in course.get("slides", [])}
    used = defaultdict(list)
    for c in concepts:
        for s in c.get("slides", []):
            used[s].append(c["id"])
            if s not in source_slides:
                err("bad-slide-ref", f"{c['id']} cites {s}, which is not in the sources")
    inspected = manual = 0
    for sid, src in source_slides.items():
        r = reviewed.get(sid)
        if not r:
            err("unmapped-slide", f"{sid} is not in the inventory")
            manual += 1
            continue
        classes = set(r.get("classes", []))
        if not r.get("reviewed") or not classes:
            err("unreviewed-slide", f"{sid} has not been inspected and classified")
            manual += 1
            continue
        if "unresolved" in classes:
            warn("unresolved-slide", f"{sid} is unresolved: {r.get('note', 'no reason given')}")
            manual += 1
            continue
        inspected += 1
        if classes - {"admin", "duplicate"} and "duplicate" not in classes and not used[sid]:
            err("slide-without-concept", f"{sid} has content but no concept cites it")
        if "duplicate" in classes and not used.get(r.get("duplicate_of")):
            err("bad-duplicate", f"{sid} is marked duplicate but duplicate_of is not a slide that a concept cites")
        if classes == {"admin"} and len(src.get("text", "")) > 300:
            warn("long-admin-slide", f"{sid} has a lot of text but is classed as administrative")
        if "has_figure" in src.get("flags", []) or "image_only" in src.get("flags", []):
            if "admin" not in classes and "duplicate" not in classes:
                drawn = any(sid in d.get("slides", []) for d in diagrams)
                if not drawn and not r.get("no_diagram_reason"):
                    err("figure-without-decision", f"{sid} has a figure: add a diagram entry or no_diagram_reason")
    for o in sources.get("other_sources", []):
        status = course.get("source_status", {}).get(o["file"], o["status"])
        if status != "inspected":
            warn("source-not-inspected", f"{o['file']}: {status}")

    # --- topics: teaching layers ---
    by_topic = defaultdict(list)
    for c in concepts:
        by_topic[c.get("topic")].append(c)
    for t in topics:
        for level in LEVELS:
            if not str(t.get(level, "")).strip():
                err("missing-explanation", f"topic {t['id']} has no '{level}' level")
        words = len(re.findall(r"\w+", " ".join(str(t.get(k, "")) for k in LEVELS)))
        n_slides = len(t.get("slides", []))
        if n_slides >= 3 and (len(by_topic[t["id"]]) < 2 or words < 25 * n_slides):
            err("thin-topic", f"topic {t['id']} spans {n_slides} slides but has {len(by_topic[t['id']])} "
                              f"concept(s) and {words} words")

    # --- concepts ---
    items_for = defaultdict(list)
    for i in items:
        for cid in i.get("concepts", []):
            items_for[cid].append(i)
            if cid not in concept_ids:
                err("orphan-item", f"item {i['id']} points at unknown concept {cid}")
        if not i.get("concepts"):
            err("orphan-item", f"item {i['id']} has no concept")
        answered = str(i.get("a", "")).strip() or (i.get("kind") == "draw" and i.get("diagram"))
        if not str(i.get("q", "")).strip() or not answered:
            err("empty-answer", f"item {i['id']} has an empty question or answer")
        if i.get("marks") and i.get("marks_source") not in ("official", "lecturer", "inferred", "practice"):
            err("unlabelled-marks", f"item {i['id']} gives marks without marks_source")
        if i.get("marks_source") == "official" and not i.get("marks_ref"):
            err("unsupported-official", f"item {i['id']} claims official marks without marks_ref")
        if i.get("answer_source") == "student" and i.get("verified") is not True:
            err("unverified-student-answer", f"item {i['id']} uses a student's note as the answer key")
    for c in concepts:
        cid = c["id"]
        if c.get("topic") not in topic_ids:
            err("bad-topic-ref", f"{cid} has unknown topic {c.get('topic')}")
        if not c.get("slides"):
            err("no-source", f"{cid} cites no slide (mark outside material as enrichment, not a concept)")
        if not str(c.get("definition", "")).strip():
            err("no-definition", f"{cid} has no definition")
        if not c.get("keywords"):
            err("no-keywords", f"{cid} has no essential keywords")
        for p in c.get("prerequisites", []):
            if p not in concept_ids:
                err("bad-prerequisite", f"{cid} needs unknown concept {p}")
        mine = items_for[cid]
        if any(i.get("origin") in HISTORY for i in mine) and not any(e.get("kind") in HISTORY for e in c.get("evidence", [])):
            err("history-not-recorded", f"{cid} has a question that came before but no past_exam/recalled_exam evidence")
        stages = {stage_of(i) for i in mine}
        priority = effective_priority(c, course)
        if c.get("priority") in PRIORITIES and c["priority"] != priority:
            err("priority-below-floor", f"{cid} is {c['priority']} but its evidence requires at least {priority}")
        elif c.get("priority") and c["priority"] not in PRIORITIES:
            err("bad-priority", f"{cid}: use {', '.join(PRIORITIES)}")
        if not mine:
            err("no-retrieval", f"{cid} has no retrieval item")
        elif not stages - {"recognition"}:
            err("recognition-only", f"{cid} is only tested by MCQ/true-false")
        if priority != "FOUNDATIONAL" and not stages & PRODUCTION:
            err("no-production", f"{cid} ({priority}) has no written or drawing item")
        if c.get("diagram"):
            d = diagram_by_id.get(c["diagram"])
            if not d:
                err("bad-diagram-ref", f"{cid} points at unknown diagram {c['diagram']}")
            if "drawn" not in stages:
                err("no-drawing-item", f"{cid} is drawable but has no 'draw' item")
        if c.get("verification") == "conflict":
            k = c.get("conflict", {})
            if not all(k.get(x) for x in ("lecture", "write", "accurate")):
                err("incomplete-conflict", f"{cid}: a conflict needs lecture, write and accurate")

    for d in diagrams:
        for need in ("labels", "checklist", "mistakes"):
            if not d.get(need):
                err("incomplete-diagram", f"diagram {d['id']} has no {need}")
        image = d.get("image")
        if not image and not d.get("svg"):
            err("missing-image", f"diagram {d['id']} has neither the lecture figure nor an SVG")
        elif image and not image.startswith("data:") and not (base / image).is_file():
            err("missing-image", f"diagram {d['id']}: {image} not found")

    anki_covered = {cid for i in items if i.get("anki") is not False for cid in i.get("concepts", [])}
    for cid in sorted(concept_ids - anki_covered - {None}):
        err("not-in-anki", f"{cid} has no flashcard")
    for q, n in Counter(re.sub(r"\W+", " ", str(i.get("q", "")).lower()).strip() for i in items).items():
        if q and n > 1:
            warn("duplicate-question", f"'{q[:60]}' appears {n} times")

    history = {c["id"] for c in concepts if any(e.get("kind") in HISTORY for e in c.get("evidence", []))}
    stats = {
        "slides_total": len(source_slides), "slides_inspected": inspected, "slides_manual_review": manual,
        "concepts": len(concepts),
        "concepts_explained": sum(bool(c.get("definition")) and c.get("topic") in topic_ids for c in concepts),
        "diagrams": len(diagrams), "items": len(items), "anki_concepts": len(anki_covered & concept_ids),
        "with_history": len(history), "without_history": len(concept_ids) - len(history),
        "full_coverage": not errors and manual == 0 and bool(source_slides),
    }
    return errors, warnings, stats


def matrix(course: dict, sources: dict) -> str:
    rows = ["| Slide | Classes | Concepts | Questions | Diagram |", "|---|---|---|---|---|"]
    reviewed = {s["id"]: s for s in course.get("slides", [])}
    for s in sources.get("slides", []):
        cs = [c["id"] for c in course.get("concepts", []) if s["id"] in c.get("slides", [])]
        qs = sum(bool(set(i.get("concepts", [])) & set(cs)) for i in course.get("items", []))
        ds = [d["id"] for d in course.get("diagrams", []) if s["id"] in d.get("slides", [])]
        cls = ",".join(reviewed.get(s["id"], {}).get("classes", [])) or "**not reviewed**"
        rows.append(f"| {s['id']} | {cls} | {', '.join(cs) or '-'} | {qs} | {', '.join(ds) or '-'} |")
    return "\n".join(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("course", type=Path)
    ap.add_argument("--sources", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    a = ap.parse_args()
    course = json.loads(a.course.read_text(encoding="utf-8"))
    sources = json.loads(a.sources.read_text(encoding="utf-8"))
    errors, warnings, stats = check(course, sources, a.course.parent)
    lines = ["# Coverage report", "", f"Full coverage may be claimed: {'yes, structurally' if stats['full_coverage'] else 'NO'}", ""]
    lines += [f"- {k}: {v}" for k, v in stats.items()]
    for title, rows in (("Errors", errors), ("Warnings", warnings)):
        lines += ["", f"## {title} ({len(rows)})"]
        grouped = defaultdict(list)
        for code, msg in rows:
            grouped[code].append(msg)
        for code, msgs in grouped.items():
            lines.append(f"### {code} ({len(msgs)})")
            lines += [f"- {m}" for m in msgs[:15]] + ([f"- ... and {len(msgs) - 15} more"] if len(msgs) > 15 else [])
    text = "\n".join(lines)
    if a.report:
        a.report.write_text(text + "\n\n## Coverage matrix\n\n" + matrix(course, sources) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(text)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
