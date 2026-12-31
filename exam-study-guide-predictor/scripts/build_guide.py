#!/usr/bin/env python3
"""Build the study guide HTML from the concept inventory (the single source of truth).

    python build_guide.py course.json --sources inventory/sources.json --out guide.html

Runs coverage_check first. With errors it refuses to build unless --draft is
given; a draft carries a visible "coverage incomplete" warning.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import re
import sys
from pathlib import Path

from coverage_check import check, effective_priority
from restructure_guide import restructure

ASSETS = Path(__file__).resolve().parent.parent / "assets"
TAG = {"CRITICAL": "t-hot", "MAJOR": "t-must", "FOUNDATIONAL": "t-extra"}
EXTRA_CSS = """
.answer{width:100%;font:inherit;padding:8px;border-radius:6px;border:1px solid var(--line);background:var(--bg);color:var(--fg)}
.paper{display:block;margin:6px 0;font-size:0.9rem}
.svgbox svg{max-width:100%;height:auto;background:#fff}
input[type=number]{font:inherit;width:6rem;margin-right:8px}
.stat .btn{display:block;margin-top:8px}
.concept{border-top:1px dashed var(--line);padding:8px 0}
select{font:inherit;max-width:100%}
"""


def e(text) -> str:
    return html.escape(str(text or ""))


def paras(text) -> str:
    return "".join(f"<p>{e(p)}</p>" for p in str(text or "").split("\n") if p.strip())


def embed(path: str, base: Path) -> str:
    if not path or path.startswith("data:"):
        return path
    p = base / path
    mime = "png" if p.suffix.lower() == ".png" else "jpeg"
    return f"data:image/{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def section(sid: str, title: str, body: str) -> str:
    return f'<h2 id="{sid}">{e(title)}</h2>\n{body}\n'


def concept_block(c: dict, course: dict) -> str:
    priority = effective_priority(c, course)
    evidence = "; ".join(f"{x.get('kind', '').replace('_', ' ')}: {x.get('ref', '')}" for x in c.get("evidence", []))
    out = (f'<div class="concept" id="c-{e(c["id"])}"><p><b>{e(c["name"])}</b> '
           f'<span class="tag {TAG[priority]}">{priority}</span> '
           f'<span class="tag t-key">{e(", ".join(c.get("slides", [])))}</span></p>'
           f'{paras(c.get("definition"))}<p><b>Keywords:</b> {e("; ".join(c.get("keywords", [])))}</p>')
    if evidence:
        out += f'<p class="lede">Exam evidence: {e(evidence)}</p>'
    else:
        out += '<p class="lede">No past question in what was sent. It can still come.</p>'
    if c.get("conflict"):
        k = c["conflict"]
        out += (f'<div class="box b-trap"><h4>Source conflict</h4><p><b>The lecture says:</b> {e(k.get("lecture"))}</p>'
                f'<p><b>Write in the exam:</b> {e(k.get("write"))}</p><p><b>Accurate science:</b> {e(k.get("accurate"))}'
                f' {e(k.get("ref"))}</p></div>')
    return out + "</div>"


def topic_block(t: dict, course: dict, base: Path) -> str:
    out = f'<h3 id="t-{e(t["id"])}">{e(t["name"])}</h3>'
    out += f'<div class="box b-must"><h4>Big picture</h4>{paras(t.get("overview"))}</div>'
    out += f'<h4>In plain words</h4>{paras(t.get("intuitive"))}<h4>The science</h4>{paras(t.get("scientific"))}'
    for card in t.get("cards", []):  # the real slide, then what it means for the exam
        labels = "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in card.get("labels", {}).items())
        out += (f'<figure class="fig"><img src="{embed(card.get("image", ""), base)}" alt="{e(card.get("alt") or card.get("angle"))}">'
                f'<figcaption><span class="src">{e(card.get("slide"))}</span>{e(card.get("angle"))}'
                f'<dl class="labels">{labels}</dl></figcaption></figure>')
    table = t.get("compare")
    if table:
        head = "".join(f"<th>{e(x)}</th>" for x in table.get("head", []))
        rows = "".join("<tr>" + "".join(f"<td>{e(x)}</td>" for x in r) + "</tr>" for r in table.get("rows", []))
        out += f'<div class="tbl"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
    if t.get("traps"):
        out += '<div class="box b-trap"><h4>Trap</h4><ul>' + "".join(f"<li>{e(x)}</li>" for x in t["traps"]) + "</ul></div>"
    out += f'<div class="box b-key"><h4>Exam-ready answer (practice wording)</h4>{paras(t.get("exam"))}</div>'
    if t.get("deeper"):
        out += f'<details class="extra"><summary>Optional: go deeper (not required)</summary><div class="in">{paras(t["deeper"])}</div></details>'
    mine = [c for c in course["concepts"] if c.get("topic") == t["id"]]
    out += "".join(concept_block(c, course) for c in mine)
    if mine:
        ids = " ".join(c["id"] for c in mine)
        out += f'<p><button class="btn" type="button" data-seen="{e(ids)}">I have read this topic</button></p>'
    return out


def build(course: dict, sources: dict, base: Path, draft: bool = False) -> str:
    errors, warnings, stats = check(course, sources, base)
    if errors and not draft:
        raise SystemExit(f"coverage_check found {len(errors)} errors; fix them or pass --draft")
    info = course["course"]
    concepts = [dict(c, priority=effective_priority(c, course)) for c in course.get("concepts", [])]
    diagrams = [dict(d, image=embed(d.get("image", ""), base)) for d in course.get("diagrams", [])]
    items = [i for i in course.get("items", []) if i.get("concepts")]
    course = dict(course, items=items)
    data = {"course": info, "concepts": concepts, "items": course.get("items", []), "diagrams": diagrams, "stats": stats}

    css = re.search(r"<style>(.*?)</style>", (ASSETS / "guide-template.html").read_text(encoding="utf-8"), re.S)[1]
    warning = ""
    if not stats["full_coverage"]:
        warning = (f'<div class="box b-trap"><h4>Coverage is incomplete</h4><p>{stats["slides_manual_review"]} of '
                   f'{stats["slides_total"]} slides are not yet reviewed and {len(errors)} checks fail. '
                   f'Do not assume anything missing here is unimportant.</p></div>')

    sec = []
    confirmed = (info.get("exam") or {}).get("confirmed", [])
    brief = "".join(f"<li><b>{e(x.get('date'))}</b>: {e(x.get('text'))} <span class='tag t-key'>{e(x.get('source'))}</span></li>"
                    for x in sorted(confirmed, key=lambda x: str(x.get("date")), reverse=True))
    quotes = "".join(f'<div class="box b-key"><p>{e(x.get("quote"))}</p><p>{e(x.get("translation"))}</p>'
                     f'<span class="tag t-key">{e(x.get("source"))} · {e(x.get("date"))} · {e(x.get("status"))}</span></div>'
                     for x in course.get("purple", []))
    sec.append(section("brief", "Exam brief", f"<ul>{brief or '<li>No confirmed format was supplied.</li>'}</ul>" + quotes +
                       "<p class='lede'>The newest statement wins. Everything in the lectures can be asked.</p>"
                       "<p class='lede'><b>Past and predicted questions are only a sample</b>: what people remembered and passed on. "
                       "A topic with none can still come this year.</p>"))
    filters = "".join(f'<button class="btn" type="button" data-filter="{k}">{k}</button>' for k in
                      ["never_studied", "never_tested", "never_written", "never_drawn", "wrong", "high_low",
                       "quiet_important", "unasked", "unresolved"])
    sec.append(section("dashboard", "Coverage and readiness",
                       '<div id="tiles" class="grid2"></div>'
                       f'<div class="qtools">{filters}</div><div id="filtered"></div>'
                       '<div class="qtools"><button class="btn" type="button" id="export">Export progress</button>'
                       '<label class="btn">Import progress<input type="file" id="import" accept="application/json" hidden></label>'
                       '<span class="score" id="io-msg"></span></div>'))
    sec.append(section("plan", "Plan from where you are now",
                       '<p><label>Waking study hours really left <input type="number" id="plan-hours" min="0" step="0.5" value="4"></label>'
                       '<label>Session minutes <input type="number" id="plan-session" min="10" max="50" value="25"></label> '
                       '<button class="btn" type="button" id="plan-make">Make my plan</button></p><div id="plan-out"></div>'))

    lectures = sorted({int(t.get("lecture", 0)) for t in course.get("topics", [])})
    for n in lectures:
        topics = [t for t in course["topics"] if int(t.get("lecture", 0)) == n]
        sec.append(section(f"l{n}", f"Lecture {n}", "".join(topic_block(t, course, base) for t in topics)))

    if diagrams:
        body = ""
        for d in diagrams:
            ids = " ".join(i["id"] for i in course["items"] if i.get("kind") in ("draw", "label")
                           and (i.get("diagram") or "") == d["id"])
            fig = f'<img src="{d["image"]}" alt="{e(d.get("title"))}">' if d.get("image") else d.get("svg", "")
            used = " ".join(c["id"] for c in concepts if c.get("diagram") == d["id"])
            # closed by default: looking at the figure counts as having seen the answer
            body += (f'<h3>{e(d.get("title", d["id"]))}</h3><details class="extra" data-peek="{e(used)}">'
                     f'<summary>Study the lecture figure (then wait before drawing)</summary><figure class="fig">'
                     f'<div class="svgbox">{fig}</div><figcaption><b>Labels:</b> {e("; ".join(d.get("labels", [])))}'
                     f'</figcaption></figure></details><h4>Draw it from memory</h4><div data-items="{e(ids)}"></div>')
        sec.append(section("visuals", "Figures and drawings", body))

    body = "".join(f'<h3>{e(t["name"])}</h3><div data-items="{e(ids)}"></div>' for t in course.get("topics", [])
                   if (ids := " ".join(i["id"] for i in course["items"] if i["concepts"][0] in
                                       {c["id"] for c in concepts if c["topic"] == t["id"]}
                                       and i.get("kind") not in ("draw", "label"))))
    sec.append(section("bank", "Recall and written practice", body or "<p>No questions yet.</p>"))

    def listed(key, empty):
        rows = course.get(key, [])
        return ("<ul>" + "".join(
            f'<li>{e(r.get("text"))} <a href="#c-{e(r.get("concept"))}">{e(r.get("concept"))}</a></li>' for r in rows)
            + "</ul>") if rows else f"<p>{empty}</p>"

    sec.append(section("easy", "Easy-to-miss concepts and unexpected questions",
                       listed("easy_to_miss", "Not written yet.")))
    sec.append(section("surprise", "Where this guide could still be caught out",
                       listed("vulnerabilities", "The examiner review has not been done.")))
    sec.append(section("mock", "Mock exams",
                       '<div class="qtools">' + "".join(
                           f'<button class="btn" type="button" data-mock="{k}">{t}</button>' for k, t in
                           [("A", "A · Past-exam style"), ("B", "B · Whole syllabus"),
                            ("C", "C · Surprise"), ("D", "D · My weak spots")])
                       + '</div><div id="mock-cards"></div>'))
    sec.append(section("mistakes", "My mistakes and delayed retests",
                       '<div id="mistakes-list"></div><p><button class="btn" type="button" id="retest">Retest what is due</button></p>'
                       '<div id="retest-cards"></div>'))
    sec.append(section("later", "Read after the exam",
                       '<p class="lede">Park interesting questions here and go back to the plan.</p>'
                       '<input id="later-text" class="answer" aria-label="Question to read after the exam">'
                       '<p><button class="btn" type="button" id="later-add">Park it</button></p><ul id="later-list"></ul>'))
    if errors or warnings:
        rows = "".join(f"<li><b>{e(c)}</b>: {e(m)}</li>" for c, m in (errors + warnings)[:200])
        sec.append(section("skipped", "Open coverage problems", f"<ul>{rows}</ul>"))

    chips = "".join(f'<a href="#{m[1]}">{m[2]}</a>' for m in re.finditer(r'<h2 id="([^"]+)">(.*?)</h2>', "".join(sec)))
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    js = "\n".join((ASSETS / f).read_text(encoding="utf-8") for f in ("study-engine.js", "study-ui.js"))
    doc = (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
           f'<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>{e(info.get("title"))}</title>\n'
           f"<style>{css}{EXTRA_CSS}</style>\n</head>\n<body>\n"
           f'<nav class="chips" aria-label="Sections"><div class="in">{chips}</div></nav>\n<div class="wrap">\n'
           f'<header class="top"><h1>{e(info.get("title"))}</h1>{warning}</header>\n'
           + "".join(sec)
           + f'<footer>Built from the course inventory. Progress is stored in this browser; export it to keep a copy.</footer>\n</div>\n'
           f'<div id="lb" hidden><img alt=""></div>\n'
           f'<script type="application/json" id="course-data">{payload}</script>\n<script>\n{js}\n</script>\n</body>\n</html>\n')
    return restructure(doc)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("course", type=Path)
    ap.add_argument("--sources", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("guide.html"))
    ap.add_argument("--draft", action="store_true", help="build despite coverage errors, with a warning")
    a = ap.parse_args()
    course = json.loads(a.course.read_text(encoding="utf-8"))
    sources = json.loads(a.sources.read_text(encoding="utf-8"))
    a.out.write_text(build(course, sources, a.course.parent, a.draft), encoding="utf-8")
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
