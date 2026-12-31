#!/usr/bin/env python3
"""List every page and slide of the lecture files before anything else is written.

    python source_inventory.py L1.pdf L2.pptx L3.ppt notes.docx lec.m4a --out inventory

Writes inventory/sources.json and one PNG per slide in inventory/slides/. Nothing
is silently dropped: a slide that cannot be rendered or a file that cannot be read
is listed with status "unresolved". Every slide starts with "reviewed": false;
the reader opens the image, sets "classes", and only then marks it reviewed.

PDF needs pymupdf, PPTX needs python-pptx. PPTX slides are rendered only when
Microsoft PowerPoint is available (export to PDF first otherwise); legacy .ppt
needs PowerPoint or a manual export.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

AUDIO = {".m4a", ".mp3", ".ogg", ".wav", ".mp4", ".opus"}
CLASSES = ["examinable", "supporting", "visual", "duplicate", "admin", "unresolved"]
LOW_TEXT = 40  # characters; less than this means the content is in pictures


def slide(lecture: int, n: int, file: str, text: str, images: int, image_area: float,
          image: str | None, extra: list[str] | None = None) -> dict:
    text = re.sub(r"[ \t]+", " ", text).strip()
    flags = list(extra or [])
    if len(text) < LOW_TEXT:
        flags.append("image_only" if images else "no_text")
    if images and image_area >= 0.15:
        flags.append("has_figure")
    if not image:
        flags.append("not_rendered")
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return {"id": f"L{lecture}-S{n}", "lecture": lecture, "n": n, "file": file,
            "title": (lines[0] if lines else "")[:120], "text": text, "images": images,
            "image": image, "flags": flags, "classes": [], "reviewed": False}


def read_pdf(path: Path, lecture: int, out: Path) -> list[dict]:
    import pymupdf

    rows = []
    with pymupdf.open(path) as doc:
        for n, page in enumerate(doc, 1):
            png = f"slides/L{lecture}-S{n}.png"
            page.get_pixmap(dpi=90).save(out / png)
            infos = page.get_image_info()
            area = page.rect.width * page.rect.height or 1
            share = min(1.0, sum(abs(pymupdf.Rect(i["bbox"]).get_area()) for i in infos) / area)
            # vector drawings (arrows, curves, boxes) are figures too
            drawn = len(page.get_drawings())
            count = len(infos) + (1 if drawn >= 15 else 0)
            rows.append(slide(lecture, n, path.name, page.get_text(), count,
                              max(share, 0.2 if drawn >= 15 else 0), png))
    return rows


def _shapes(shapes):
    for s in shapes:
        if s.shape_type == 6:  # group
            yield from _shapes(s.shapes)
        else:
            yield s


def export_with_powerpoint(path: Path, lecture: int, out: Path) -> Path | None:
    """Render slides (and convert .ppt) with PowerPoint. Returns the .pptx to read, or None."""
    if sys.platform != "win32":
        return None
    target = out / "converted"
    target.mkdir(exist_ok=True)
    q = lambda p: "'" + str(p).replace("'", "''") + "'"
    script = (
        "$ErrorActionPreference='Stop';"
        "$had=[bool](Get-Process POWERPNT -ErrorAction SilentlyContinue);"
        "$a=New-Object -ComObject PowerPoint.Application; $a.AutomationSecurity=3;"
        f"$p=$a.Presentations.Open({q(path.resolve())},-1,0,0);"
        f"foreach($s in $p.Slides){{$s.Export((Join-Path {q((out / 'slides').resolve())} ('L{lecture}-S{{0}}.png' -f $s.SlideIndex)),'PNG',960,720)}};"
        + (f"$p.SaveCopyAs({q((target / (path.stem + '.pptx')).resolve())},24);" if path.suffix.lower() == ".ppt" else "")
        + "$p.Close(); if(-not $had){$a.Quit()}"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True,
                       capture_output=True, timeout=600)
    except (OSError, subprocess.SubprocessError):
        return None
    return target / (path.stem + ".pptx") if path.suffix.lower() == ".ppt" else path


def read_pptx(path: Path, lecture: int, out: Path, original: str) -> list[dict]:
    import pptx

    deck = pptx.Presentation(str(path))
    page_area = (deck.slide_width * deck.slide_height) or 1
    rows = []
    for n, s in enumerate(deck.slides, 1):
        texts, images, area, extra = [], 0, 0, []
        for shape in _shapes(s.shapes):
            if shape.has_text_frame:
                texts.append(shape.text_frame.text)
            if getattr(shape, "has_table", False) and shape.has_table:
                texts += [" | ".join(c.text for c in r.cells) for r in shape.table.rows]
                extra.append("table")
            if getattr(shape, "has_chart", False) and shape.has_chart:
                images += 1
                area += (shape.width or 0) * (shape.height or 0)
                extra.append("chart")
            if shape.shape_type in (13, 7, 10, 24) or hasattr(shape, "image"):  # picture, OLE, SmartArt
                images += 1
                area += (shape.width or 0) * (shape.height or 0)
        if s.has_notes_slide and s.notes_slide.notes_text_frame:
            note = s.notes_slide.notes_text_frame.text.strip()
            if note:
                texts.append("[speaker notes] " + note)
        png = f"slides/L{lecture}-S{n}.png"
        rows.append(slide(lecture, n, original, "\n".join(texts), images, min(1.0, area / page_area),
                          png if (out / png).is_file() else None, sorted(set(extra))))
    return rows


def inventory(files: list[Path], out: Path, render: bool = True) -> dict:
    (out / "slides").mkdir(parents=True, exist_ok=True)
    slides, other, lecture = [], [], 0
    for path in files:
        ext = path.suffix.lower()
        try:
            if ext == ".pdf":
                lecture += 1
                slides += read_pdf(path, lecture, out)
            elif ext in (".ppt", ".pptx"):
                lecture += 1
                converted = export_with_powerpoint(path, lecture, out) if render else None
                if ext == ".ppt" and not (converted and converted.is_file()):
                    other.append({"file": path.name, "kind": "slides", "status": "unresolved",
                                  "why": "legacy .ppt: export it to PDF or PPTX and rerun"})
                    continue
                slides += read_pptx(converted if ext == ".ppt" else path, lecture, out, path.name)
            else:
                kind = "recording" if ext in AUDIO else "document"
                other.append({"file": path.name, "kind": kind, "status": "not_inspected",
                              "why": "read or transcribe by hand, then set status to inspected or partial"})
        except Exception as exc:  # a broken file must be reported, not skipped
            other.append({"file": path.name, "kind": "slides", "status": "unresolved",
                          "why": f"{type(exc).__name__}: {exc}"})
    return {"slides": slides, "other_sources": other}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", type=Path, help="lecture files in lecture order")
    ap.add_argument("--out", type=Path, default=Path("inventory"))
    ap.add_argument("--no-render", action="store_true", help="do not drive PowerPoint")
    a = ap.parse_args()
    dest = a.out / "sources.json"
    if dest.exists():
        ap.error(f"{dest} exists; it may hold your review marks. Use another --out.")
    missing = [str(f) for f in a.files if not f.is_file()]
    if missing:
        ap.error("not found: " + ", ".join(missing))
    data = inventory(a.files, a.out, not a.no_render)
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    s = data["slides"]
    count = lambda f: sum(f in x["flags"] for x in s)
    print(f"{len(s)} slides | image-only {count('image_only')} | with figures {count('has_figure')} "
          f"| not rendered {count('not_rendered')}")
    for o in data["other_sources"]:
        print(f"  {o['status'].upper()}: {o['file']} ({o['why']})")
    print(f"wrote {dest}. Every slide still needs visual review.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
