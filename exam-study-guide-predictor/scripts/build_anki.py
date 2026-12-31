#!/usr/bin/env python3
"""Make flashcards.csv from the whole concept inventory, not only past questions.

    python build_anki.py course.json --out flashcards.csv

Columns: Front, Back, Tags, ID. The ID is the item's stable id. Push with
anki_import.py, or import the file in Anki.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import sys
from pathlib import Path

from coverage_check import effective_priority


def cards(course: dict) -> list[dict]:
    concepts = {c["id"]: c for c in course.get("concepts", [])}
    diagrams = {d["id"]: d for d in course.get("diagrams", [])}
    rows = []
    for i in course.get("items", []):
        ids = [x for x in i.get("concepts", []) if x in concepts]
        if i.get("anki") is False or not ids:
            continue
        back = html.escape(str(i.get("a", "")))
        if i.get("kind") == "draw":
            d = diagrams.get(i.get("diagram") or concepts[ids[0]].get("diagram"), {})
            back = "<br>".join(html.escape(x) for x in ["Check:"] + d.get("checklist", []))
        src = ", ".join(sorted({s for x in ids for s in concepts[x].get("slides", [])}))
        best = max((effective_priority(concepts[x], course) for x in ids),
                   key=["FOUNDATIONAL", "MAJOR", "CRITICAL"].index)
        tags = [course.get("course", {}).get("id", "course"), best.lower(), i.get("kind", "recall")]
        rows.append({"Front": html.escape(str(i["q"])), "Back": f"{back}<br><small>{html.escape(src)}</small>",
                     "Tags": ",".join(t.replace(" ", "_") for t in tags), "ID": i["id"]})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("course", type=Path)
    ap.add_argument("--out", type=Path, default=Path("flashcards.csv"))
    a = ap.parse_args()
    course = json.loads(a.course.read_text(encoding="utf-8"))
    rows = cards(course)
    with a.out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["Front", "Back", "Tags", "ID"], quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)
    used = {r["ID"] for r in rows}
    covered = {x for i in course.get("items", []) if i["id"] in used for x in i["concepts"]}
    total = {c["id"] for c in course.get("concepts", [])}
    print(f"{len(rows)} cards covering {len(covered & total)} of {len(total)} concepts -> {a.out}")
    missing = sorted(total - covered)
    if missing:
        print("concepts with no card: " + ", ".join(missing))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
