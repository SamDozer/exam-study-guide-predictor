"""Restructure a study-guide HTML made by the exam-study-guide-predictor skill.

Keeps every piece of content. Adds:
  - part dividers that group the sections (Plan & Scope / The Lectures /
    Review & Traps / Practice & Exam Day)
  - one card per section, with a number badge and a title / subtitle split
  - ids on every h3, a sticky sidebar table of contents on wide screens
  - the reading layer (reading_layer.py): built-in fonts, Arabic, larger text,
    text-size and light/dark buttons
  - scroll-spy highlighting (sidebar + chip bar), a reading-progress bar
    and a back-to-top button

Usage (PowerShell):
  py restructure_guide.py guide.html                 # in place, saves guide.before-restructure.html once
  py restructure_guide.py guide.html -o new.html     # write to another file
  py restructure_guide.py a.html b.html c.html       # several guides at once

From a build script:
  from restructure_guide import restructure
  html_text = restructure(html_text)

Standard library only. Running it twice on the same file does nothing the second time.
"""
from __future__ import annotations

import argparse
import html as htmllib
import re
import shutil
from pathlib import Path

from reading_layer import MARKER as READING_MARKER, apply as reading_layer

# Section id -> part. Any id not listed is treated as lecture content.
# Edit these sets if a guide uses other section ids.
PART_OF = {
    "plan": {"plan", "brief", "dashboard", "cues", "blueprint", "purple", "links", "emphasis", "repeated", "scope", "exam"},
    "review": {"visuals", "easy", "surprise", "compare", "traps", "manual", "errors", "audit"},
    "practice": {"mock", "mistakes", "later", "pred", "bank", "quiz", "drill", "last30", "skipped", "improve"},
}
PART_INFO = {
    "plan": ("Plan &amp; Scope", "What to study, when, and what the exam looks like"),
    "lectures": ("The Lectures", "The course material, lecture by lecture"),
    "review": ("Review &amp; Traps", "Comparisons, swap traps and how to answer"),
    "practice": ("Practice &amp; Exam Day", "Practice questions, last-minute sheet and audit"),
}
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
MARKER = 'class="shell"'

H2 = re.compile(r'<h2 id="([^"]+)">(.*?)</h2>', re.S)
H3 = re.compile(r'<h3( id="[^"]+")?>(.*?)</h3>', re.S)
TAGSPAN = re.compile(r'\s*<span class="(?:src-tag|tag[^"]*)">.*?</span>', re.S)
SEP_COMMENT = re.compile(r"\s*<!-- =+ -->\s*$")

CSS = r"""
/* ---- structure layer (restructure_guide.py) ---- */
.progress{position:fixed;top:0;left:0;height:3px;width:0;background:var(--giemsa);z-index:60;transition:width .1s linear}
.part{display:grid;grid-template-columns:auto 1fr;gap:2px 14px;align-items:center;margin:64px 0 18px;padding:18px 0 14px;border-top:2px solid var(--fg);scroll-margin-top:68px}
.part-k{grid-row:span 2;font-family:var(--f-display);font-size:44px;line-height:1;color:var(--giemsa);font-weight:700}
.part-t{font-family:var(--f-mono);font-size:13px;letter-spacing:.12em;text-transform:uppercase;font-weight:700}
.part-d{font-size:14px;color:var(--muted)}
section.sec{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:6px 22px 18px;margin:18px 0}
section.sec>h2:first-child{margin-top:14px}
section.sec h2{display:grid;grid-template-columns:auto 1fr;column-gap:12px;align-items:start}
.sec-num{font-family:var(--f-mono);font-size:13px;font-weight:700;color:var(--giemsa);background:var(--giemsa-bg);border-radius:999px;min-width:32px;height:28px;display:inline-grid;place-items:center;padding:0 8px;margin-top:2px}
.sec-title{display:block}
.sec-sub{display:block;font-family:var(--f-body);font-size:15px;font-weight:400;color:var(--muted);line-height:1.45;margin-top:4px}
section.sec h3{padding-top:14px;border-top:1px dashed var(--line)}
section.sec h2+h3,section.sec h2+p+h3{border-top:none;padding-top:0}
.to-top{position:fixed;right:18px;bottom:18px;z-index:40;width:42px;height:42px;border-radius:50%;border:1px solid var(--line);background:var(--surface);color:var(--fg);font-size:18px;box-shadow:0 4px 14px rgba(0,0,0,.12);opacity:0;pointer-events:none;transition:opacity .2s}
.to-top.show{opacity:1;pointer-events:auto}
.to-top:hover{border-color:var(--giemsa);color:var(--giemsa)}
nav.chips a.active{background:var(--giemsa);color:var(--surface)}
aside.toc{display:none}
@media (max-width:640px){section.sec{padding:4px 14px 14px;border-radius:10px}.part-k{font-size:34px}}
@media (min-width:1180px){
  nav.chips{display:none}
  .shell{display:grid;grid-template-columns:268px minmax(0,1fr);gap:36px;max-width:1280px;margin:0 auto;padding:0 24px}
  .shell>.wrap{max-width:960px;margin:0;padding-inline:0}
  h2,h3,.part{scroll-margin-top:20px}
  aside.toc{display:block;position:sticky;top:0;height:100vh;overflow-y:auto;padding:28px 4px 40px 0;font-size:13.5px;scrollbar-width:thin}
  .toc-h{font-family:var(--f-mono);font-size:11.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin:0 0 10px}
  .toc-part{font-family:var(--f-mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--giemsa);font-weight:700;margin:18px 0 6px;display:block;text-decoration:none}
  .toc ol{list-style:none;margin:0;padding:0}
  .toc li{margin:1px 0}
  .toc a.toc-s{display:grid;grid-template-columns:24px 1fr;gap:6px;padding:5px 8px;border-radius:6px;color:var(--fg);text-decoration:none;font-weight:600;line-height:1.3}
  .toc a.toc-s span{font-family:var(--f-mono);font-size:11.5px;color:var(--muted);padding-top:1px}
  .toc a.toc-s:hover{background:var(--sunk)}
  .toc li.active>a.toc-s{background:var(--giemsa-bg);color:var(--giemsa)}
  .toc li.active>a.toc-s span{color:var(--giemsa)}
  .toc ol.toc-sub{display:none;margin:2px 0 6px 30px;border-left:1px solid var(--line)}
  .toc li.active>ol.toc-sub{display:block}
  .toc ol.toc-sub a{display:block;padding:3px 10px;color:var(--muted);text-decoration:none;font-size:12.5px;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-left:-1px;border-left:2px solid transparent}
  .toc ol.toc-sub a:hover{color:var(--fg)}
  .toc ol.toc-sub a.active{color:var(--giemsa);border-left-color:var(--giemsa)}
}
@media print{aside.toc,.to-top,.progress{display:none!important}section.sec{border:none;padding:0}}
"""

JS = r"""
<script>
(() => {
  const bar = document.querySelector(".progress"), top = document.querySelector(".to-top");
  const onScroll = () => {
    const h = document.documentElement, max = h.scrollHeight - h.clientHeight;
    bar.style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + "%";
    top.classList.toggle("show", h.scrollTop > 900);
  };
  addEventListener("scroll", onScroll, {passive: true}); onScroll();
  top.addEventListener("click", () => scrollTo({top: 0, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"}));

  const secs = [...document.querySelectorAll("section.sec")];
  const chips = document.querySelector("nav.chips .in");
  const setSec = id => {
    document.querySelectorAll(".toc li.active").forEach(li => li.classList.remove("active"));
    const li = document.querySelector(`.toc li[data-sec="${id}"]`); if (li) li.classList.add("active");
    let chip = null;
    document.querySelectorAll("nav.chips a").forEach(a => { const on = a.getAttribute("href") === "#" + id; a.classList.toggle("active", on); if (on) chip = a; });
    if (chip && chips) chips.scrollLeft = chip.offsetLeft - chips.clientWidth / 2 + chip.clientWidth / 2;
  };
  const setSub = id => {
    document.querySelectorAll(".toc-sub a.active").forEach(a => a.classList.remove("active"));
    const a = id && document.querySelector(`.toc-sub a[href="#${id}"]`); if (a) a.classList.add("active");
  };
  let cur = null;
  const pick = () => {
    if (!secs.length) return;
    const y = innerHeight * 0.25;
    let s = secs[0];
    for (const el of secs) { if (el.getBoundingClientRect().top <= y) s = el; else break; }
    const id = s.querySelector("h2").id;
    if (id !== cur) { cur = id; setSec(id); }
    let sub = null;
    for (const h of s.querySelectorAll("h3[id]")) { if (h.getBoundingClientRect().top <= y) sub = h.id; else break; }
    setSub(sub);
  };
  let raf = 0;
  addEventListener("scroll", () => { if (!raf) raf = requestAnimationFrame(() => { raf = 0; pick(); }); }, {passive: true});
  pick();
})();
</script>
"""


def text_of(fragment: str) -> str:
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def part_of(sid: str) -> str:
    for part, ids in PART_OF.items():
        if sid in ids:
            return part
    return "lectures"


def split_title(inner: str) -> tuple[str, str, str]:
    """'4 · Title: sub <span class="src-tag">..</span>' -> ('4', 'Title: <tags>', 'sub')."""
    m = re.match(r"\s*(\d+)\s*·\s*(.*)$", inner, re.S)
    num, rest = (m.group(1), m.group(2)) if m else ("", inner)
    tags = "".join(TAGSPAN.findall(rest))
    body = TAGSPAN.sub("", rest).strip()
    depth = 0
    for i, ch in enumerate(body):  # first top-level ": " (skips times like 6:00 and colons inside tags)
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth -= 1
        elif ch == ":" and depth == 0 and body[i + 1 : i + 2].isspace():
            return num, body[: i + 1] + tags, body[i + 1 :].strip()
    return num, body + tags, ""


def restructure(doc: str) -> str:
    if MARKER in doc:
        return reading_layer(doc)  # structure done; add the reading layer if missing

    nav_part = doc.split("</nav>", 1)[0] if "</nav>" in doc else ""
    chip_labels = dict(re.findall(r'<a href="#([^"]+)">(.*?)</a>', nav_part))

    h2s = list(H2.finditer(doc))
    if not h2s:
        raise ValueError('no <h2 id="..."> sections found')
    footer = doc.find("<footer>")
    if footer == -1:
        raise ValueError("no <footer> found")

    # start the body at the first h2, or at the separator comment right before it
    first = h2s[0].start()
    pre = re.search(r"<!-- =+ -->\s*$", doc[:first])
    start = pre.start() if pre else first
    head, tail = doc[:start], doc[footer:]

    sections, toc_entries, order = {}, {}, []
    for k, m in enumerate(h2s):
        if m.start() >= footer:
            break
        end = h2s[k + 1].start() if k + 1 < len(h2s) and h2s[k + 1].start() < footer else footer
        sid, inner = m.group(1), m.group(2)
        content = SEP_COMMENT.sub("", doc[m.end():end])
        if content.count("<div") != content.count("</div>"):
            raise ValueError(f"unbalanced <div> in section '{sid}'; not safe to wrap")

        num, title, sub = split_title(inner)
        badge = num or str(k + 1)
        h2_new = (
            f'<h2 id="{sid}"><span class="sec-num">{badge}</span>'
            f'<span><span class="sec-title">{title}</span>'
            + (f'<span class="sec-sub">{sub}</span>' if sub else "")
            + "</span></h2>"
        )
        subs, n = [], 0

        def add_id(hm: re.Match) -> str:
            nonlocal n
            n += 1
            hid = hm.group(1)[5:-1] if hm.group(1) else f"{sid}-s{n}"
            subs.append((hid, text_of(TAGSPAN.sub("", hm.group(2)))))
            return f'<h3 id="{hid}">{hm.group(2)}</h3>'

        content = H3.sub(add_id, content)
        sections[sid] = f'\n<section class="sec" aria-labelledby="{sid}">\n{h2_new}{content.rstrip()}\n</section>\n'
        label = chip_labels.get(sid) or text_of(TAGSPAN.sub("", title)).rstrip(":")
        toc_entries[sid] = (badge, label, subs)
        order.append(sid)

    # group consecutive sections of the same kind into parts (document order is kept)
    groups: list[tuple[str, list[str]]] = []
    for sid in order:
        p = part_of(sid)
        if groups and groups[-1][0] == p:
            groups[-1][1].append(sid)
        else:
            groups.append((p, [sid]))

    out_body = []
    toc = ['<aside class="toc" aria-label="Table of contents"><p class="toc-h">Contents</p>']
    for k, (p, ids) in enumerate(groups, 1):
        roman = ROMAN[k - 1] if k <= len(ROMAN) else str(k)
        name, desc = PART_INFO[p]
        nums = [toc_entries[i][0] for i in ids]
        span = f"Sections {nums[0]}–{nums[-1]}" if len(nums) > 1 else f"Section {nums[0]}"
        out_body.append(
            f'\n<div class="part" id="part-{k}" role="heading" aria-level="2">'
            f'<span class="part-k">{roman}</span><span class="part-t">Part {roman} · {name}</span>'
            f'<span class="part-d">{desc} · {span}</span></div>\n'
        )
        toc.append(f'<a class="toc-part" href="#part-{k}">Part {roman} · {name}</a><ol>')
        for sid in ids:
            out_body.append(sections[sid])
            badge, label, subs = toc_entries[sid]
            sub_html = "".join(
                f'<li><a href="#{h}" title="{htmllib.escape(t)}">{htmllib.escape(t)}</a></li>' for h, t in subs
            )
            toc.append(
                f'<li data-sec="{sid}"><a class="toc-s" href="#{sid}"><span>{badge}</span>{label}</a>'
                + (f'<ol class="toc-sub">{sub_html}</ol>' if sub_html else "")
                + "</li>"
            )
        toc.append("</ol>")
    toc.append("</aside>\n")

    if "</style>" not in head or '<div class="wrap">' not in head:
        raise ValueError('expected a <style> block and <div class="wrap"> before the first section')
    head = head.replace("</style>", CSS + "</style>", 1)
    head = re.sub(r"<body([^>]*)>", r'<body\1>\n<div class="progress" aria-hidden="true"></div>', head, count=1)
    head = head.replace('<div class="wrap">', f'<div {MARKER}>\n' + "".join(toc) + '<div class="wrap">', 1)

    # close .shell right after .wrap closes (the </div> that follows the footer)
    tail, n_close = re.subn(r"(</footer>\s*</div>)", r'\1\n</div>\n<button class="to-top" type="button" aria-label="Back to top">↑</button>', tail, count=1)
    if not n_close:
        raise ValueError("could not find the </div> that closes .wrap after the footer")
    tail = tail.replace("</body>", JS + "</body>", 1)

    return reading_layer(head + "".join(out_body) + "\n" + tail)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("-o", "--out", type=Path, help="output file (only with one input)")
    a = ap.parse_args()
    if a.out and len(a.files) > 1:
        ap.error("-o works with a single input file")
    for src in a.files:
        doc = src.read_text(encoding="utf-8")
        if MARKER in doc and READING_MARKER in doc:
            print(f"skip (already restructured): {src}")
            continue
        new = restructure(doc)
        dst = a.out or src
        if dst == src:
            bak = src.with_name(src.stem + ".before-restructure" + src.suffix)
            if not bak.exists():
                shutil.copy2(src, bak)
        dst.write_text(new, encoding="utf-8")
        print(f"wrote {dst}")


if __name__ == "__main__":
    main()
