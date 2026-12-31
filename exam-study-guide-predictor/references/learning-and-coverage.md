# Learning material, concept inventory and coverage

## 1. Inspect every slide

`source_inventory.py` lists slides and renders them. Look at each image and check: title, body, small text, coloured or bold text, tables row by row, figures and their labels, graph axes, legends, curves and units, screenshots, captions, footnotes, examples and exceptions, equations, comparisons, applications, experimental principles, handwriting, and content that runs across slides. Text extraction is not inspection: textbook scans pasted as pictures give no text at all.

Classes: `examinable`, `supporting`, `visual`, `duplicate` (give `duplicate_of`), `admin`, `unresolved` (give `note`). A slide can have several. For a slide with a figure that needs no drawing practice, set `no_diagram_reason`.

## 2. Break slides into concepts

Ask what a fair examiner could ask from each slide separately. An instrument slide holds: definition, principle, components, each function, what it measures, reading the output, uses, limits, comparison with another method. Look especially for exceptions, secondary examples, close pairs, synonyms, inhibitors and their targets, ways to tell molecules apart, why a result happens, why one method is preferred, odd results, numbers and units, links between lectures, short sentences with large implications, and facts that appear only in a picture or table.

## 3. `course.json`

```json
{
 "course": {"id": "course-final", "title": "...", "exam": {"confirmed": [
    {"date": "2026-01-02", "text": "essay plus one true/false question", "source": "Dr, group message", "excluded_kinds": ["mcq"]}]}},
 "slides": [{"id": "L5-S15", "classes": ["examinable","visual"], "reviewed": true, "no_diagram_reason": ""}],
 "source_status": {"lecture5.m4a": "partial"},
 "topics": [{"id": "cd", "name": "CD spectroscopy", "lecture": 5, "slides": ["L5-S15"],
    "overview": "", "intuitive": "", "scientific": "", "exam": "", "deeper": ""}],
 "concepts": [{"id": "cd-principle", "topic": "cd", "name": "", "slides": ["L5-S15"], "type": "mechanism",
    "definition": "", "keywords": [], "prerequisites": [], "importance": {"scientific": "high", "foundational": "medium"},
    "evidence": [{"kind": "lecturer", "ref": "..."}], "diagram": "d-cd", "verification": "source-checked",
    "conflict": {"lecture": "", "write": "", "accurate": "", "ref": ""}}],
 "items": [{"id": "cd-q1", "concepts": ["cd-principle"], "kind": "define", "production": "recall",
    "q": "", "a": "", "options": [], "keywords": [], "minimum": "", "full": "", "losses": "",
    "alternatives": "", "criteria": "", "origin": "lecture", "marks": 0, "marks_source": "practice", "diagram": "", "anki": true}],
 "diagrams": [{"id": "d-cd", "title": "", "concepts": [], "slides": [], "image": "inventory/slides/L5-S16.png",
    "svg": "", "labels": [], "features": [], "checklist": [], "mistakes": []}],
 "purple": [{"quote": "", "translation": "", "source": "", "date": "", "status": "recorded"}],
 "easy_to_miss": [{"text": "", "concept": ""}],
 "vulnerabilities": [{"text": "a fair question that could still surprise", "concept": ""}]
}
```

`kind`: define, mechanism, give_reason, compare, example, reverse, misconception, visual, draw, label, calculate, apply, exception, connect, essay, tf, mcq. `production`: recognition, recall, written, drawn. `origin`: past_exam, recalled_exam, student_prediction, lecture (default); evidence kinds: lecturer, past_exam, recalled_exam, official_answer, formatting, student_prediction, student_report. A student's own note is `answer_source: "student"` and needs `verified: true` after checking it against the lectures.

A topic may also carry `cards` (`[{slide, image, angle, labels}]`, the slide cards), `compare` (`{head, rows}`) and `traps` (list). Every slide that is not `admin` or `duplicate`, including `supporting` ones, must be cited by a concept.

Keep ids stable across updates: progress is stored against them.

## 4. Explaining a topic

Answer what applies: what it is, why it exists, what problem it solves, parts, how and why it works, what changes if something changes or fails, significance, link to earlier topics, how it differs from similar things, how it could be asked. Levels: `overview` (2–3 sentences), `intuitive` (plain English, an analogy, and where the analogy stops), `scientific` (terms, mechanism, causes), `exam` (what to reproduce), `deeper` (optional, clearly separate). The basic answer must not be buried under the advanced one.

## 5. Source conflicts

Check simplifications, numbers, outdated facts and odd keys. Verify corrections against a reliable source and cite it. Show all three: the lecture's statement, what to write, the accurate clarification.

## 6. Audit, in reverse

From the originals: every slide in the coverage matrix (`coverage.md`); concepts missing within a "covered" slide (read the image again, this is the common miss and no script can find it); figures without explanation or retrieval; important techniques reduced to a line; contradictions; wrong keys; dead links; counts that do not match. Then the examiner pass (SKILL Step 6). Record what was checked by hand and what was not.
