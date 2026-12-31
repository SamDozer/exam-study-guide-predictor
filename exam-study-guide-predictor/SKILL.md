---
name: exam-study-guide-predictor
description: >-
  Turn a student's own course material into a complete learning guide, a
  checked syllabus inventory, and exam preparation (practice, mocks, plan).
  Use when the user wants to prepare for an exam, midterm, final, practical,
  OSPE, or quiz from slides, the professor's booklet, Arabic or English lecture
  transcripts, past papers (even photos), model answers, lab manuals, or notes
  — even if they just say "help me study for X", "predict my exam", or upload
  lecture files. Also use for how to answer exam questions (question types,
  structuring answers for marks, distractors, limited hours left) or for exam
  flashcards, Anki, or spaced repetition. Built for biology-family courses and
  Egyptian university exams; adapts to any material. Do NOT use for writing an
  exam, cheating during a live exam, or tutoring unrelated to an upcoming
  assessment.
---

# Exam Study Guide & Predictor

**The lectures define WHAT must be studied. Past papers, recordings and hints only change HOW deeply and how often.** A missing past question is never a reason to skip anything.

The skill is three systems working on one inventory: learning (understand the whole course), coverage (prove nothing was dropped), and exam preparation (produce answers under exam conditions). It must work fully when there are no past papers, recordings, notes or hints at all.

## Rules that override everything else

1. **Inventory first.** Every page and slide is listed, rendered and looked at before any explanation, priority, card or schedule is written. Unreadable means flagged, never dropped.
2. **Sent questions are only a sample.** Past or "might come" questions passed on by students are what some people remember: never the whole exam, never the whole prediction. Record each with its `origin` (`past_exam`, `recalled_exam`, `student_prediction`; your own are `lecture`) so the student can tell them apart. Write "no past question in what you sent", never "never asked", and never drop or demote material for lacking one.
3. **Concepts, not slides.** A slide is covered only when each thing it could be asked about is a concept of its own.
4. **No zero coverage.** Every concept gets a definition, keywords, a source reference and at least one retrieval item. Only the professor removing something from scope (محذوف / برا المنهج) takes it out, and it is then listed as dropped.
5. **Teach before testing.** The explanations must be enough to learn the course without opening the question bank.
6. **Priorities have a floor.** CRITICAL, MAJOR, FOUNDATIONAL COVERAGE. Past papers raise a priority; nothing lowers it below what the lectures justify. Never "skip", "read once", "low yield, ignore", or an invented probability.
7. **Recognition is not mastery.** MCQ and true/false alone never count as knowing something. Written and drawn production are tracked separately.
8. **Never claim what was not checked.** No "full coverage" unless `coverage_check.py` passes and the independent audit was done. Say which sources were not inspected (audio, unreadable slides).
9. **Fact, inference, outside knowledge stay visibly separate**, and lecture errors are shown as *lecture says / write in the exam / accurate science*, never silently replaced.

## Workflow

### Step 1 — Intake (ask little)
Work out from the files what you can; ask at most 3 questions, only ones that change the plan (confirmed exam format and marks, scope or dropped parts, waking hours really available). Note the latest exam announcement with its date; the newest one wins. Offer flashcards and coached repetition; do nothing with Anki without a yes. Ask HTML or Word (HTML default).

### Step 2 — Source inventory
`python scripts/source_inventory.py <all lectures, notes, recordings> --out inventory`
Then **open every slide image** and record its classes (examinable, supporting, visual, duplicate, admin, unresolved). Recordings and photos are listed as not inspected until you actually read or transcribe them. Read `references/learning-and-coverage.md` now: it has the schema and the procedure.

### Step 3 — Concept inventory (`course.json`)
The single source of truth for the guide, question bank, drawings, Anki and planner. Topics carry the explanation levels; concepts carry sources, keywords, prerequisites, importance, evidence; items carry questions and answers; diagrams carry labels, checklist and mistakes. `references/learning-and-coverage.md`.

### Step 4 — Evidence and exam strategy
Read `references/prediction-and-analysis.md`: purple professor statements, scope and doctors, formatting emphasis (`scripts/extract_emphasis.py`), past-paper ledger (photos first through `scripts/enhance_scan.py`, then `references/reading-images.md`), question style. Evidence is attached to concepts; it never removes one. Answering skills: `references/solving-layer.md`.

### Step 5 — Check, then build
```
python scripts/coverage_check.py course.json --sources inventory/sources.json --report coverage.md
python scripts/build_guide.py course.json --sources inventory/sources.json --out guide.html
python scripts/build_anki.py course.json --out flashcards.csv
```
Fix every error. `--draft` builds an incomplete guide with a visible warning, for when time runs out; say exactly what is missing. The builder adds the dashboard, filters, learning states, mistakes and retests, planner, mocks A–D, progress export/import, and finishes with `scripts/restructure_guide.py` (which applies `scripts/reading_layer.py`). The visual language is in `references/study-guide-design.md`; `assets/guide-template.html` is its source. For a hand-built or Word deliverable use `references/output-format.md`, keeping the same rules.

Drawings: every independently drawable concept gets a recall item. Add the full step-by-step studio (`assets/drawing-studio.html`, `references/drawing-tutorials.md`) for the figures a student must reproduce.

Mocks and plan: `references/study-planning-and-mocks.md`.

### Step 6 — Independent audit and adversarial examiner
Go back to the **original slides**, not your summaries: slide → concept → explanation → retrieval → exam format. Then ask as a professor who wants to beat past-paper memorisers: *"if a student studied only this guide, which fair questions from these lectures could still surprise them?"* Write `easy_to_miss` and `vulnerabilities`, fix them, repeat. A passing script is not proof of completeness.

### Step 7 — Retention (only with a yes)
`references/spaced-repetition.md`: cards come from the whole inventory; push with `scripts/anki_import.py` after showing a sample. Report concepts covered, not just card count.

## Fast mode (exam within about 24 hours)
Do not shrink the syllabus; shrink the prose. Order: inventory all slides (still), one-line definition and one retrieval item for every concept, essential drawings, major confusions, high-value written answers. Skip second reads of clear photos, optional enrichment and cosmetics. If something cannot be covered, list it by name.

## Deliver
Close with: the coverage report's numbers, what was not inspected, the sources that conflict, and the one extra source that would help most.
