#!/usr/bin/env python3
"""Optional helper: import or sync the 131-card Parasitology Practical deck into a running
Anki Desktop via AnkiConnect (port 8765).

Default mode uses AnkiConnect's native `importPackage` on Parasitology_Practical_Labs1-8.apkg,
which preserves GUIDs (in-place upgrade without losing review history), custom dark/light CSS,
deck options, and all 109 bundled media images.

Fallback `--csv` mode uploads media, ensures the styled `Parasitology Practical Spot-ID`
note model exists, adds new notes, and updates changed Back fields on existing notes.
"""
import sys, csv, json, base64, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
APKG_PATH = BASE / "Parasitology_Practical_Labs1-8.apkg"
URL = "http://127.0.0.1:8765"
MODEL_NAME = "Parasitology Practical Spot-ID"

FALLBACK_CSS = """
.card { font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Arabic", sans-serif; font-size: 16px; line-height: 1.5; color: #1b1826; background: #faf9fc; text-align: left; padding: 12px; max-width: 780px; margin: 0 auto; }
.nightMode .card, .night_mode .card { color: #f0edf8; background: #14121c; }
.meta-bar { display: flex; gap: 6px; justify-content: center; flex-wrap: wrap; margin-bottom: 10px; }
.badge { font-family: ui-monospace, Consolas, monospace; font-size: 11.5px; font-weight: 700; padding: 3px 9px; border-radius: 99px; background: #e9dff7; color: #5c2596; }
.badge.st { background: #e3effc; color: #1959a6; }
.badge.vw { background: #fdebf0; color: #b82049; }
.badge.dr { background: #f3e8ff; color: #6b21a8; }
.nightMode .badge, .night_mode .badge { background: #2c2042; color: #cca3f7; }
.nightMode .badge.st, .night_mode .badge.st { background: #172b45; color: #82b8ff; }
.nightMode .badge.vw, .night_mode .badge.vw { background: #3b1925; color: #ff82a1; }
.nightMode .badge.dr, .night_mode .badge.dr { background: #331e4d; color: #d8b4fe; }
.img-grid { display: grid; gap: 8px; margin-bottom: 10px; }
.img-grid.g1 { grid-template-columns: 1fr; }
.img-grid.g2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.img-grid.g3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.img-cell { background: #0e0d14; border-radius: 10px; padding: 5px; display: flex; align-items: center; justify-content: center; }
.img-cell.draw-cell { background: #ffffff; border: 1px solid #d8d2e5; padding: 6px; }
.img-cell img { max-width: 100%; max-height: 360px; border-radius: 6px; object-fit: contain; display: block; }
.img-cell.draw-cell img { max-height: 430px; }
.ask-line { text-align: center; font-size: 13.5px; color: #615b70; font-weight: 600; }
.nightMode .ask-line, .night_mode .ask-line { color: #a8a0bc; }
.ans-title { font-family: Georgia, serif; font-size: 21px; font-weight: 700; font-style: italic; margin-bottom: 2px; }
.ans-sub { font-size: 13px; color: #615b70; margin-bottom: 10px; display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.nightMode .ans-sub, .night_mode .ans-sub { color: #a8a0bc; }
.box { border-radius: 8px; padding: 8px 10px; margin: 7px 0; font-size: 14px; }
.box.spot { background: #fef3de; border-left: 4px solid #c97b06; }
.box.vs { background: #f3eafc; border-left: 4px solid #7c3dc0; }
.box.mem { background: #e6f1fc; border-left: 4px solid #226bc4; }
.nightMode .box.spot, .night_mode .box.spot { background: #33250e; border-left-color: #f2b44d; }
.nightMode .box.vs, .night_mode .box.vs { background: #291d3d; border-left-color: #c292f2; }
.nightMode .box.mem, .night_mode .box.mem { background: #152740; border-left-color: #77b2ff; }
ul.facts { margin: 6px 0 2px; padding-left: 18px; font-size: 13.5px; }
ul.facts.lbl-grid { columns: 2 220px; column-gap: 18px; }
"""


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def ac(action, **params):
    body = json.dumps({"action": action, "version": 6, "params": params}).encode("utf-8")
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    with OPENER.open(req, timeout=30) as r:
        res = json.loads(r.read().decode("utf-8"))
    if res.get("error"):
        raise RuntimeError(res["error"])
    return res["result"]


def import_apkg():
    if not APKG_PATH.exists():
        raise FileNotFoundError(f"Package not found: {APKG_PATH}")
    ok = ac("importPackage", path=str(APKG_PATH))
    print(f"Imported {APKG_PATH.name} via AnkiConnect (result={ok}).")


def sync_csv():
    media_dir = BASE / "media"
    imgs = sorted(media_dir.glob("*.jpg"))
    for p in imgs:
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        ac("storeMediaFile", filename=p.name, data=b64)
    print(f"Uploaded {len(imgs)} media files to Anki.")

    models = ac("modelNames") or []
    if MODEL_NAME not in models:
        ac(
            "createModel",
            modelName=MODEL_NAME,
            inOrderFields=["Front", "Back"],
            css=FALLBACK_CSS,
            cardTemplates=[{
                "Name": "Spot-ID Card",
                "Front": "{{Front}}",
                "Back": "{{FrontSide}}<hr id=answer>{{Back}}",
            }],
        )
    else:
        ac("updateModelStyling", model={"name": MODEL_NAME, "css": FALLBACK_CSS})

    with (BASE / "flashcards.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for d in sorted({r["Deck"] for r in rows}):
        ac("createDeck", deck=d)

    existing_ids = ac("findNotes", query='deck:"Parasitology Practical (Labs 1-8)"') or []
    front_to_nid = {}
    if existing_ids:
        for info in ac("notesInfo", notes=existing_ids) or []:
            fval = info.get("fields", {}).get("Front", {}).get("value", "")
            if fval:
                front_to_nid[fval] = info["noteId"]

    to_add, updated = [], 0
    for r in rows:
        tags = r["Tags"].split()
        existing_nid = front_to_nid.get(r["Front"])
        if existing_nid:
            ac("updateNoteFields", note={"id": existing_nid, "fields": {"Front": r["Front"], "Back": r["Back"]}})
            if tags:
                ac("addTags", notes=[existing_nid], tags=" ".join(tags))
            updated += 1
        else:
            to_add.append({
                "deckName": r["Deck"],
                "modelName": MODEL_NAME,
                "fields": {"Front": r["Front"], "Back": r["Back"]},
                "options": {"allowDuplicate": False},
                "tags": tags,
            })

    added = 0
    if to_add:
        ids = ac("addNotes", notes=to_add) or []
        added = sum(1 for x in ids if x)
    print(f"CSV sync complete: added {added} new notes, updated {updated} existing notes.")


def main():
    print("AnkiConnect v" + str(ac("version")))
    if "--csv" in sys.argv:
        sync_csv()
    else:
        import_apkg()


if __name__ == "__main__":
    main()
