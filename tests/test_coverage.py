"""Regression tests for the source-first method, on a synthetic course.

Each test is a way a student could follow the guide and still meet unseen material.
Run from the repo root:  python -m pytest tests
"""
from __future__ import annotations

import copy
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "exam-study-guide-predictor"
sys.path.insert(0, str(SKILL / "scripts"))
from build_anki import cards  # noqa: E402
from build_guide import build  # noqa: E402
from coverage_check import check, priority_floor  # noqa: E402

PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def topic(tid, lecture, slides, **kw):
    text = " ".join(["word"] * (30 * len(slides)))
    return {"id": tid, "name": tid.upper(), "lecture": lecture, "slides": slides, "overview": "Big picture.",
            "intuitive": "Plain words.", "scientific": text, "exam": "Exam answer.", **kw}


def concept(cid, tid, slides, **kw):
    return {"id": cid, "topic": tid, "name": cid.replace("-", " "), "slides": slides, "type": "mechanism",
            "definition": "A definition.", "keywords": ["term"], "importance": {}, "evidence": [],
            "verification": "source-checked", **kw}


def item(iid, cid, kind="define", **kw):
    return {"id": iid, "concepts": [cid], "kind": kind, "q": f"Question {iid}?", "a": "Answer.", **kw}


@pytest.fixture
def fx():
    """A course with no past papers at all: a 7-slide instrument, a 2-concept
    separation method and a cloning scheme taught as pictures."""
    cd = [f"L1-S{n}" for n in range(1, 8)]
    sources = {"slides": [{"id": s, "lecture": 1, "text": "CD spectroscopy " * 5, "flags": []} for s in cd]
               + [{"id": "L2-S1", "lecture": 2, "text": "Isoenzymes: heat and inhibitors " * 3, "flags": []},
                  {"id": "L2-S2", "lecture": 2, "text": "", "flags": ["image_only", "has_figure"]}],
               "other_sources": []}
    course = {
        "course": {"id": "demo", "title": "Demo course", "exam": {"confirmed": []}},
        "slides": [{"id": s["id"], "classes": ["examinable"], "reviewed": True} for s in sources["slides"]],
        "topics": [topic("cd", 1, cd), topic("iso", 2, ["L2-S1"]), topic("clone", 2, ["L2-S2"])],
        "concepts": [concept("cd-principle", "cd", cd[:4], importance={"scientific": "high"}),
                     concept("cd-uses", "cd", cd[4:]),
                     concept("iso-heat", "iso", ["L2-S1"]),
                     concept("cloning-scheme", "clone", ["L2-S2"], diagram="d1")],
        "diagrams": [{"id": "d1", "title": "Cloning", "slides": ["L2-S2"], "image": PNG, "labels": ["insert"],
                      "checklist": ["vector cut twice"], "mistakes": ["one enzyme"]}],
        "items": [item("i1", "cd-principle", production="written", kind="essay"),
                  item("i2", "cd-uses", production="written"),
                  item("i3", "iso-heat"),
                  item("i4", "cloning-scheme", kind="draw", diagram="d1")],
    }
    return course, sources


def codes(course, sources):
    return {c for c, _ in check(course, sources)[0]}


def test_complete_inventory_passes(fx):
    errors, _, stats = check(*fx)
    assert errors == []
    assert stats["full_coverage"] and stats["without_history"] == 4


def test_many_slides_never_asked_cannot_be_low_priority(fx):
    course, _ = fx
    cd = course["concepts"][0]
    assert priority_floor(cd, course) == "CRITICAL"
    cd["priority"] = "FOUNDATIONAL"
    assert "priority-below-floor" in codes(*fx)


def test_one_question_does_not_cover_a_seven_slide_topic(fx):
    course, _ = fx
    course["concepts"] = [c for c in course["concepts"] if c["id"] != "cd-uses"]
    course["items"] = [i for i in course["items"] if i["id"] != "i2"]
    got = codes(*fx)
    assert "thin-topic" in got and "slide-without-concept" in got


def test_secondary_method_needs_retrieval_and_a_card(fx):
    fx[0]["items"] = [i for i in fx[0]["items"] if i["id"] != "i3"]
    got = codes(*fx)
    assert {"no-retrieval", "not-in-anki"} <= got


def test_recognition_only_is_not_coverage(fx):
    fx[0]["items"][2]["kind"] = "mcq"
    assert "recognition-only" in codes(*fx)


def test_drawable_concept_needs_drawing_practice(fx):
    fx[0]["items"][3]["kind"] = "define"
    assert "no-drawing-item" in codes(*fx)


def test_image_only_slide_cannot_vanish(fx):
    course, sources = fx
    course["slides"] = [s for s in course["slides"] if s["id"] != "L2-S2"]
    assert "unmapped-slide" in codes(course, sources)
    course["slides"].append({"id": "L2-S2", "classes": [], "reviewed": False})
    assert "unreviewed-slide" in codes(course, sources)
    course["slides"][-1] = {"id": "L2-S2", "classes": ["visual"], "reviewed": True}
    course["diagrams"] = []
    assert "figure-without-decision" in codes(course, sources)


def test_missing_recording_is_reported_not_assumed(fx):
    fx[1]["other_sources"] = [{"file": "lec.m4a", "status": "not_inspected"}]
    errors, warnings, _ = check(*fx)
    assert not errors and ("source-not-inspected", "lec.m4a: not_inspected") in warnings


def test_wrong_student_note_cannot_be_the_key(fx):
    fx[0]["items"][2]["answer_source"] = "student"
    assert "unverified-student-answer" in codes(*fx)


def test_invented_official_marks_rejected(fx):
    fx[0]["items"][2].update(marks=5, marks_source="official")
    assert "unsupported-official" in codes(*fx)


def test_anki_covers_every_concept(fx):
    rows = cards(fx[0])
    assert {r["ID"] for r in rows} == {"i1", "i2", "i3", "i4"}


def test_build_refuses_gaps_and_draft_says_so(fx, tmp_path):
    course, sources = fx
    html = build(course, sources, tmp_path)
    for part in ("Coverage and readiness", "Export progress", 'data-mock="C"', "Read after the exam",
                 "study:", 'class="shell"'):
        assert part in html, part
    broken = copy.deepcopy(course)
    broken["items"] = broken["items"][:1]
    with pytest.raises(SystemExit):
        build(broken, sources, tmp_path)
    assert "Coverage is incomplete" in build(broken, sources, tmp_path, draft=True)


ENGINE = r"""
const S = require(process.argv[2]), C = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));
const assert = require('assert'), H = 36e5, T = 1e12;
let st = S.blank();
// reading is not knowing
C.concepts.forEach(c => S.markSeen(st, c.id, T));
assert.strictEqual(S.metrics(st, C).recall.independent, 0);
// right answer just after reading = assisted only
S.record(st, C, {item: 'i3', at: T + 1000, correct: true});
assert.strictEqual(S.mastery(st, C, 'iso-heat').recalled, false);
assert.strictEqual(S.mastery(st, C, 'iso-heat').assisted, true);
// next day, unprompted = recalled and delayed
S.record(st, C, {item: 'i3', at: T + 24 * H, correct: true});
assert.strictEqual(S.mastery(st, C, 'iso-heat').delayed, true);
// written needs writing; recognition never counts as recall or drawing
S.record(st, C, {item: 'i1', at: T + 24 * H, correct: true});
assert.strictEqual(S.mastery(st, C, 'cd-principle').written, false);
S.record(st, C, {item: 'i1', at: T + 25 * H, correct: true, typed: 'my answer'});
assert.strictEqual(S.mastery(st, C, 'cd-principle').written, true);
assert.strictEqual(S.mastery(st, C, 'cloning-scheme').drawn, false);

// all CRITICAL done, foundational topics never seen: they come first
let s2 = S.blank();
S.record(s2, C, {item: 'i1', at: T, correct: true, typed: 'x'});
const t = S.tasks(s2, C);
assert.strictEqual(t[0].tier, 1);
assert.ok(t.slice(0, 3).every(x => x.concept !== 'cd-principle'));
assert.ok(S.filter(s2, C, 'never_studied').includes('iso-heat'));

// severely limited time: omissions are listed, not hidden
const p = S.plan(S.blank(), C, {minutes: 7, session: 25});
assert.strictEqual(p.complete, false);
assert.ok(p.omitted.length >= 1 && p.unseenOmitted.length === p.omitted.length);
assert.ok(p.minutes <= 7);
// a slow student gets less work, not an impossible schedule
let slow = S.blank(); slow.times = [{planned: 25, actual: 40}];
assert.ok(S.pace(slow) > 1.5);
assert.ok(S.plan(slow, C, {minutes: 30}).sessions.flatMap(x => x.tasks).length
          <= S.plan(S.blank(), C, {minutes: 30}).sessions.flatMap(x => x.tasks).length);

// mocks without any past paper still work
const m = S.mocks(S.blank(), C);
assert.strictEqual(m.A.length, 0);
assert.ok(m.B.length === 4 && m.C.length === 4 && m.D.length === 4);
// the newest announced format wins
C.course.exam.confirmed = [{date: '2026-01-02', excluded_kinds: ['essay']}, {date: '2026-01-01', excluded_kinds: ['draw']}];
const m2 = S.mocks(S.blank(), C);
assert.ok(!m2.B.includes('i1') && m2.B.includes('i4'));

// export / import merges, keeps unknown ids, rejects other files
const saved = S.exportState(st, C);
st.attempts.push({item: 'gone', concepts: ['gone'], at: 5, correct: true});
const merged = S.importState(st, C, saved);
assert.strictEqual(merged.attempts.length, st.attempts.length);
assert.ok(merged.attempts.some(a => a.item === 'gone'));
assert.throws(() => S.importState(S.blank(), C, '{"course":"other"}'));
assert.throws(() => S.importState(S.blank(), C, 'nonsense'));
console.log('engine-ok');
"""


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_study_engine(fx, tmp_path):
    course = fx[0]
    for c in course["concepts"]:
        c["priority"] = priority_floor(c, course)
    (tmp_path / "c.json").write_text(json.dumps(course), encoding="utf-8")
    (tmp_path / "t.js").write_text(ENGINE, encoding="utf-8")
    r = subprocess.run(["node", str(tmp_path / "t.js"), str(SKILL / "assets" / "study-engine.js"),
                        str(tmp_path / "c.json")], capture_output=True, text=True)
    assert r.returncode == 0 and "engine-ok" in r.stdout, r.stdout + r.stderr


def test_source_inventory_flags_pictures_and_unreadable_files(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Enzyme kinetics: a slide with a real line of text on it.")
    page = doc.new_page()
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 200), False)
    pix.clear_with(120)
    page.insert_image(pymupdf.Rect(40, 40, 540, 740), pixmap=pix)
    doc.save(tmp_path / "l1.pdf")
    (tmp_path / "bad.pdf").write_bytes(b"not a pdf")
    (tmp_path / "lec.m4a").write_bytes(b"x")
    script = SKILL / "scripts" / "source_inventory.py"
    args = [sys.executable, str(script), str(tmp_path / "l1.pdf"), str(tmp_path / "bad.pdf"),
            str(tmp_path / "lec.m4a"), "--out", str(tmp_path / "inv")]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    data = json.loads((tmp_path / "inv" / "sources.json").read_text(encoding="utf-8"))
    assert [s["reviewed"] for s in data["slides"]] == [False, False]
    assert {"image_only", "has_figure"} <= set(data["slides"][1]["flags"])
    assert {o["file"]: o["status"] for o in data["other_sources"]} == {"bad.pdf": "unresolved", "lec.m4a": "not_inspected"}
    assert (tmp_path / "inv" / "slides" / "L1-S2.png").is_file()
    again = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
    assert again.returncode != 0  # never overwrites review marks


def test_reclassifying_a_slide_does_not_hide_it(fx):
    course, sources = fx
    course["concepts"] = [c for c in course["concepts"] if c["id"] != "iso-heat"]
    course["items"] = [i for i in course["items"] if i["id"] != "i3"]
    next(s for s in course["slides"] if s["id"] == "L2-S1")["classes"] = ["supporting"]
    assert "slide-without-concept" in codes(course, sources)
    next(s for s in course["slides"] if s["id"] == "L2-S1").update(classes=["duplicate"], duplicate_of="L2-S1")
    assert "bad-duplicate" in codes(course, sources)


def test_guide_keeps_slide_cards_tables_quotes_and_hides_figures(fx, tmp_path):
    course, sources = fx
    course["topics"][0].update(cards=[{"slide": "L1-S1", "image": PNG, "angle": "Exam angle here", "labels": {"PEM": "modulator"}}],
                               compare={"head": ["", "A"], "rows": [["row", "x"]]}, traps=["swap trap"])
    course["purple"] = [{"quote": "quoted words", "source": "L1", "date": "d", "status": "recorded"}]
    html = build(course, sources, tmp_path)
    for part in ("Exam angle here", "<th>A</th>", "swap trap", "quoted words", "data-peek=\"cloning-scheme\"", 'id="lb"'):
        assert part in html, part


def test_sent_questions_are_a_sample_and_are_labelled(fx, tmp_path):
    course, sources = fx
    course["items"][2].update(origin="recalled_exam", production="written")
    assert "history-not-recorded" in codes(course, sources)
    course["concepts"][2]["evidence"] = [{"kind": "recalled_exam", "ref": "from last year"}]
    errors, _, stats = check(course, sources)
    assert errors == [] and stats["with_history"] == 1
    # a classmate's guess changes nothing about the floor; the untouched topics keep theirs
    guess = dict(course["concepts"][1], evidence=[{"kind": "student_prediction", "ref": "chat"}])
    assert priority_floor(guess, course) == priority_floor(course["concepts"][1], course)
    html = build(course, sources, tmp_path)
    assert "only a sample" in html and "No past question in what was sent. It can still come." in html
    assert "Came before (from memory)" in html and "From your lectures" in html
