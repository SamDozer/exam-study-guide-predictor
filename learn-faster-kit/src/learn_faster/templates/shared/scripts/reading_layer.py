"""Make a finished study-guide HTML comfortable to read, online or offline.

  - builds the fonts into the file (assets/fonts) instead of loading them from Google
  - adds an Arabic font and keeps Arabic phrases in right-to-left order
  - raises small text (nothing under 13px, study text 16px) and uses rem sizes
  - adds text-size and light/dark buttons that are remembered
  - darkens the faint grey used for low-yield text

restructure_guide.py runs this automatically. On its own (PowerShell):
  py reading_layer.py guide.html

Standard library only. Running it twice changes nothing.
"""
from __future__ import annotations

import argparse
import base64
import re
from pathlib import Path

MARKER = 'id="reading-layer"'
FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
ARABIC_FAMILY = '"Noto Naskh Arabic"'

# Arabic letters, plus the spaces, digits and punctuation between them
_AR = "\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufefc"
ARABIC_RUN = re.compile(rf"[{_AR}](?:[{_AR}\u200c-\u200f \t0-9.,:!()\"'«»\-]*[{_AR}.!)»])?")
# parts of the page whose text must not be wrapped in tags
SKIP = re.compile(r"(<(script|style|svg|title|option|textarea)\b.*?</\2>|<!--.*?-->|<[^>]*>)", re.S | re.I)


def _px(value: float) -> float:
    if value <= 12.5:
        return 13
    if value < 13.5:
        return 14
    if value < 16:
        return 16
    return value


def resize_text(css: str) -> str:
    """Turn px font sizes in CSS (or a style attribute) into larger rem sizes."""
    def rem(m: re.Match) -> str:
        return f"{_px(float(m[1])) / 16:g}rem"

    return re.sub(r"(?<![\w-])(font(?:-size)?\s*:)([^;}\"]+)",
                  lambda m: m[1] + re.sub(r"(\d+(?:\.\d+)?)px", rem, m[2]), css)


def mark_arabic(body: str) -> str:
    parts = SKIP.split(body)
    out = []
    # SKIP has two groups, so split() yields: text, skipped, tag name, text, ...
    for i, part in enumerate(parts):
        if i % 3 == 0:
            out.append(ARABIC_RUN.sub(lambda m: f'<bdi class="ar" lang="ar">{m[0]}</bdi>', part))
        elif i % 3 == 1:
            out.append(part)
    return "".join(out)


def font_faces() -> str:
    """@font-face rules with the files inlined, or "" if the fonts folder is missing."""
    sheet = FONTS / "fonts.css"
    if not sheet.is_file():
        return ""
    return re.sub(
        r"url\(([\w.-]+\.woff2)\)",
        lambda m: "url(data:font/woff2;base64," + base64.b64encode((FONTS / m[1]).read_bytes()).decode() + ")",
        sheet.read_text(encoding="utf-8"),
    )


CSS = """
/* ---- reading layer (reading_layer.py) ---- */
.ar{font-family:%s,serif;font-size:1.1em;line-height:1.8;letter-spacing:0;text-transform:none}
.qtext,.opt,.why,figcaption{unicode-bidi:plaintext}
.reader{position:fixed;left:12px;bottom:12px;z-index:40;display:flex;gap:4px;padding:4px;background:var(--surface,Canvas);border:1px solid var(--line,GrayText);border-radius:999px;opacity:.85}
.reader:hover,.reader:focus-within{opacity:1}
.reader button{min-width:2.5rem;height:2.5rem;border:0;border-radius:999px;background:none;color:inherit;font:inherit;font-weight:700;cursor:pointer}
.reader button:focus-visible{outline:2px solid var(--giemsa,Highlight)}
@media print{.reader{display:none}}
""" % ARABIC_FAMILY

JS = """<script>
(() => {
  const root = document.documentElement, box = document.querySelector(".reader");
  const get = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const set = (k, v) => { try { v === null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch (e) {} };
  const sizes = [100, 112.5, 125, 140];
  let i = Math.min(Math.max(+get("guide-text-size") || 0, 0), sizes.length - 1);
  const size = () => { root.style.fontSize = i ? sizes[i] + "%" : ""; set("guide-text-size", i ? i : null); };
  box.querySelector("[data-size='-1']").onclick = () => { i = Math.max(i - 1, 0); size(); };
  box.querySelector("[data-size='1']").onclick = () => { i = Math.min(i + 1, sizes.length - 1); size(); };
  size();
  const theme = box.querySelector("[data-theme-toggle]");
  if (!theme) return;
  const system = matchMedia("(prefers-color-scheme: dark)");
  const saved = get("guide-theme");
  if (saved) root.dataset.theme = saved;
  theme.onclick = () => {
    const next = (root.dataset.theme || (system.matches ? "dark" : "light")) === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    set("guide-theme", next === (system.matches ? "dark" : "light") ? null : next);
  };
})();
</script>
"""


def apply(doc: str) -> str:
    if MARKER in doc:
        return doc
    if "</head>" not in doc or "</body>" not in doc:
        raise ValueError("expected a full HTML document with </head> and </body>")
    head, body = doc.split("</head>", 1)

    # sizes: style blocks and style="" attributes only, never the visible text
    head = re.sub(r"(<style\b[^>]*>)(.*?)(</style>)", lambda m: m[1] + resize_text(m[2]) + m[3], head, flags=re.S)
    body = re.sub(r'(style=")([^"]*)(")', lambda m: m[1] + resize_text(m[2]) + m[3], body)

    head = head.replace("--extra:#7a7684", "--extra:#66626f")
    head = re.sub(rf'(--f-(?:display|body|mono):\s*"[^"]+",)(?!\s*{ARABIC_FAMILY})', rf"\1 {ARABIC_FAMILY},", head)

    faces = font_faces()
    if faces:
        head = re.sub(r'[ \t]*<link[^>]+fonts\.(?:googleapis|gstatic)\.com[^>]*>\n?', "", head)
    head += f"<style {MARKER}>\n{faces}{CSS}</style>\n"

    body = mark_arabic(body)
    theme = ('<button type="button" data-theme-toggle aria-label="Switch light or dark">◐</button>'
             if "[data-theme=" in head else "")
    controls = ('<div class="reader" role="group" aria-label="Reading settings">'
                '<button type="button" data-size="-1" aria-label="Smaller text">A−</button>'
                f'<button type="button" data-size="1" aria-label="Bigger text">A+</button>{theme}</div>\n')
    before, after = body.rsplit("</body>", 1)
    return head + "</head>" + before + controls + JS + "</body>" + after


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="+", type=Path)
    for src in ap.parse_args().files:
        doc = src.read_text(encoding="utf-8")
        if MARKER in doc:
            print(f"skip (already done): {src}")
            continue
        src.write_text(apply(doc), encoding="utf-8")
        print(f"wrote {src}")


if __name__ == "__main__":
    main()
