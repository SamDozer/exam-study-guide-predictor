# Prediction & Analysis Method

This is the intellectual core: how to reverse-engineer what the exam will ask and how confident to be. Read after intake, before building output.

## 0. Explicit-marker extraction pass (run first)

Before judging anything, scan transcripts and notes for statements where the professor *explicitly and unequivocally* flagged exam material. This pass produces **facts**, not inferences, and feeds the purple "Professor's Explicit Exam Statements" section.

For each hit, capture: the verbatim statement (original Arabic *and* an English translation if spoken in Arabic), the exact topic/concept it points to, the source location (lecture, slide, transcript timestamp), the **date**, and the **doctor** who said it. Do not paraphrase away the professor's wording — the point is fidelity.

**Recorded vs reported.** Not every "the Dr said" is equally solid:
- **Recorded** — in a transcript or recording, or written by the professor (slide, booklet, official announcement). Full purple.
- **Reported** — second-hand: a classmate's note, a group message, "my friend said the Dr said." Still purple (it's a claimed fact, not a prediction) but shown as *purple-outline* with who reported it. If two independent students report the same thing, upgrade it; if a recording contradicts it, the recording wins.

**Latest statement wins.** Professors change their minds. Order purple statements by date; when a later statement contradicts an earlier one ("this is coming" in week 3, "dropped" in week 9), show the earlier one struck through as *superseded*, and apply the later one. A purple "not on the exam" statement goes straight into the scope ledger (§0a) as dropped.

**Per doctor.** A statement binds only the doctor who made it: Dr A saying "the calculation is coming" says nothing about Dr B's part of the paper.

**Large transcripts (100+ pages):** run this scan first as a lightweight pass over the whole file, logging hits with their line/section, then chunk-read the rest of the document section by section for the deeper synthesis. Never try to hold the entire transcript in one reasoning pass.

**Purple vs red — keep them distinct:**
- **Purple** = the professor literally said this is on the exam. A *fact*. Highest study priority, quoted.
- **Red** = a HIGH-confidence *prediction* (from past papers / convergent signals) or an exam trap. An *inference* or a warning.

A topic can be both (professor flagged it *and* it's in past papers) — show the purple statement and the red prediction together.

## 0a. Scope and doctors (set before predicting anything)

**Scope ledger.** Before weighting topics, write down what this exam covers:

- **Cutoff** — where the material for this exam stops ("midterm up to lecture 5", "final = everything after the midterm" or "cumulative"). Ask if unknown; if the student doesn't know, say the guide assumes full coverage.
- **Dropped** (محذوف / برا المنهج / مش مقرر / مش هسأل فيها / "not included") — remove completely. No predicted questions, no study-guide depth. List them once in the blueprint as "Dropped — skip" so the student can trust the guide.
- **Read only** (اقروها بس / "just read it" / "for understanding only" / دي للفهم بس) — keep the explanation and one retrieval item; record the statement as evidence.
- Exclusions announced *later* override earlier material: a lecture taught in week 3 but dropped in week 8 is dropped.

Announcements arrive through transcripts, class-group messages, and the student's own notes — scan them all for these cues (see the Arabic table in §4).

**Doctors.** Many courses are split between two or three professors, each writing their own part of the paper. When that's the case:

- Tag every lecture, source, and past-paper question with its doctor.
- Do the whole analysis (evidence, importance, question style in §3) **per doctor**. One doctor's habits say little about another's.
- Allocate depth and predicted questions by each doctor's share of the marks, not by page count.
- Group the blueprint and the predicted questions by doctor in the output.

If the student doesn't know who wrote which part of a past paper, infer it from the topics (each doctor's questions cover their own lectures) and say it's inferred.

## 0b. Formatting-emphasis pass (always run on slides)

Professors mark what matters by *styling* it: **bold**, underline, red or other off-palette colours, highlighter. Plain text extraction erases all of that, so reading a slide PDF as text alone misses one of the best signals in the material. Run this pass on **every** slide file (PDF or PPTX), right after §0.

**How:**

1. Run the bundled script on all slide files at once:
   `python scripts/extract_emphasis.py lecture1.pdf lecture2.pdf deck.pptx --out emphasis.md --render-dir emphasis_pages`
   (needs `pip install pymupdf python-pptx`). It compares every word against the document's own normal body style and lists each phrase that differs (`BOLD`, `UNDERLINE`, `HIGHLIGHT`, `COLOR:<name> <hex>`) with page/slide number and the surrounding line. It already ignores slide titles, headers/footers repeated on most pages, grey template text, and hyperlinks. It also tables phrases emphasized more than once.
2. **If the script can't run** (no Python, install blocked), render the slide pages to images and inspect them visually for the same cues. Never skip the pass silently; say which method was used.
3. **Scanned / image-only pages** (listed as `no_text_pages`, rendered to `--render-dir`): look at those images directly — the script can't see styling in pictures.
4. If the student has the original `.pptx`, prefer it over the PDF export: formatting is stored exactly there.

**How to weigh what it finds:**

- **Normalize first.** Check `body_color` and `bold_is_normal_text` in the report. If a template makes *everything* bold or blue, that style is the norm, not emphasis — the script handles bold; judge colour themes by eye.
- **Whose marks are they?** `BOLD`, `UNDERLINE`, `HIGHLIGHT` and `COLOR` come from the slide itself, so they're the author's emphasis. `ANNOT-HIGHLIGHT` / `ANNOT-UNDERLINE` are marks drawn on top of a PDF and are often the *student's own* highlighting. Count them only if the student confirms the copy came marked from the professor; otherwise ignore them (or re-run with `--ignore-annotations`). Never let the student's own highlights echo back as "the professor emphasized this."
- **Red / highlighted / underlined** body text is the strongest formatting cue — professors use it as a written "exam alert." Treat as a MEDIUM signal on its own, HIGH when it converges with another signal (repeated, verbally flagged, in a past paper).
- **Bold** is weaker: slides often bold definitions and key terms. Bold = "this is a term you must know"; that makes it a prime candidate for definition/MCQ questions.
- **Emphasized more than once** (across slides or lectures) is far stronger than a single hit.
- **A colour used consistently for one purpose** (e.g., every enzyme in red, every exception in orange) is a code: decode it and say so in the guide ("red on these slides = rate-limiting enzymes").
- **Context matters.** Read the line around the hit: an emphasized number, exception, "not", or "only" is a classic trap/MCQ target.

This is still an **inference**, not a purple fact — formatting says "important," not "on the exam." Attach every hit to its concept as `formatting` evidence (§1), and mark emphasized terms in the guide with 🖍 so the student sees which points the professor styled.

## 0c. Past-paper ledger (from photos, scans, or text)

Past papers usually circulate as phone photos or scans in student groups — tilted, handwritten, half Arabic. Before any analysis, transcribe every paper into one table:

| Year | Midterm/Final | Doctor | Q no. | Stem type (§3b) | Marks | Topic | Exact wording |
|---|---|---|---|---|---|---|---|

Rules:
- Enhance every photo first with `scripts/enhance_scan.py`, then read it with the two-pass, character-checked method in `references/reading-images.md`. Keep the professor's wording exactly — the rephrase prediction depends on it — and add a reading-status column (checked / corrected / uncertain / illegible) to the ledger.
- If part of a question is unreadable, write `[illegible]`. Never invent the missing words; a guessed question pollutes every later signal.
- The same paper often arrives as several photos from different students: merge them and fill gaps from the clearer copy.
- Note the year of each paper (from the header, the filename, or ask). Undated papers count, but less.
- **Count distinct exam sittings, not documents.** Versions of the same quiz (Quiz 2a / 2b, Form A / B), several photos of one paper, and a student's revision sheet that copies a quiz are **one** occurrence. Group them first (same date/doctor, overlapping questions), record the group, then count. Inflated "asked 3 times" counts are a common, silent error.
- **Tag who wrote each answer** on the paper (see `reading-images.md` §5a): official key, graded correct, student's own (ungraded or marked wrong), or derived from the slides. Only official keys and graded-correct answers may be used as the answer key.
- Count how often each topic and each stem type appears, per doctor. These counts are signal #1 below and the raw material for the style analysis in §3.

## 1. What evidence is for

Evidence decides depth, repetition and question style. It never decides whether a topic is studied. Attach it to concepts as `evidence: [{"kind": ..., "ref": ...}]`.

| Kind | Source | What it changes |
|---|---|---|
| `lecturer` | recorded or written statement; verbal emphasis in transcripts | raises the floor; quote it in purple |
| `past_exam` | past papers, counted by distinct sitting | raises the floor; gives wording and depth |
| `recalled_exam` | what earlier students remember came | like `past_exam`, but incomplete and possibly misworded |
| `student_prediction` | "this might come" from students | revision order only; does not raise the floor |
| `official_answer` | model answers, professor's booklet | the expected wording and numbering (booklet wins over slides) |
| `formatting` | bold, colour, underline (§0b) | likely term or number to ask |
| `student_report` | notes, group messages | weak until confirmed; never an answer key on its own |

**What students send is partial.** Recalled and predicted questions are a sample from memory. Count what is there; infer nothing from what is missing. Put the source on each question (`origin`) and on the concept (`evidence`), and keep "came before", "predicted by others" and "written from the lectures" visibly apart.

Past papers: recent years count more; the same stem every year often returns with a changed stem; a topic skipped lately may be due. None of this can mark another topic as safe. "Never asked" is a description, not a prediction.

No past papers, recordings or hints: everything still works. Priorities come from §2, question shapes from §3a and §3b, mocks B and C carry the practice. Say that phrasing is templated.

## 1a. Importance, judged on separate axes

For each concept record what you know, without merging it into one number: scientific importance, foundational importance, dependants (`prerequisites` links), lecturer emphasis, past-exam evidence, slides and depth spent, number of question formats it allows, marks it could carry, cost to learn. Student weakness is measured by the guide itself from their attempts.

## 1b. Marks and depth

Marks decide how long an answer is (about one markable point per mark) and the pace in the room (exam minutes ÷ total marks). They do not cap which topics get questions. Label every mark value `official`, `lecturer`, `inferred` or `practice`; only a real marking scheme is official.

## 2. Priority categories (with floors)

| Priority | Requires |
|---|---|
| **CRITICAL** | deep understanding, independent recall, a written or drawn answer, repeated revision |
| **MAJOR** | understanding, independent recall, at least one written or drawing exercise |
| **FOUNDATIONAL COVERAGE** | exposure, basic understanding, keywords, at least one retrieval attempt |

`coverage_check.py` computes the floor:
- CRITICAL: high scientific or foundational importance **and** (lecturer or past-exam evidence, or 4+ slides, or 3+ dependants); or such evidence on 4+ slides.
- MAJOR: any one of high importance, lecturer or past-exam evidence, drawable, 3+ slides, 2+ dependants.
- FOUNDATIONAL: everything else.

So seven slides on an instrument nobody was ever asked about is at least MAJOR, and CRITICAL if it matters scientifically. Slide count shows teaching time; it is not an exam probability. You may raise a priority, never lower it.

Confidence words for a predicted question (likely / possible) are allowed with the evidence named. No percentages.

## 3. Reverse-engineering the professor's question style

Before writing predicted questions, extract the *pattern* from the past-paper ledger (§0c) + model answers — **separately for each doctor** when more than one teaches the course:

- **Question stems** the professor favors ("Compare…", "Explain the mechanism…", "Given the following data, calculate…", "Identify the organism/medium in the photo and justify…").
- **Depth expected** — do short-answer questions want 2 lines or 10? Infer from model answers.
- **Recurring structures** — e.g., every paper has one calculation, one diagram-ID, one compare/contrast. Predict the *slots*, then fill them with this year's likely content.
- **Distractor style** for MCQs — how the professor builds wrong options (common misconceptions, near-synonyms, unit traps).

Then generate predicted questions that mirror this style and phrasing, each with a model answer written to the depth the marks imply (a 2-mark answer ≠ a 10-mark answer).

**No past papers?** Choose question shapes from the discipline archetypes in §3a, and set depth from the exam format given at intake (MCQ / short answer / essay / OSPE) instead of model answers. Say plainly in the output that the phrasing is templated from common archetypes, not reverse-engineered from this professor's papers — the student should know that difference in certainty.

## 3a. Discipline question archetypes

When there's no past-paper style to reverse-engineer, use the question shapes that reliably recur in biology-family courses. Use them both to score *archetype fit* in §1a and to phrase the predicted question:

| Content shape in the material | Reliable question archetype |
|---|---|
| Named process/pathway with ordered steps | "Describe/outline the steps of X", step ordering, fill-the-blank |
| Two or more related structures/organisms/molecules | "Compare and contrast X and Y" |
| A structure or organism with a labeled diagram/photo | Spot/diagram labeling, "identify and justify" |
| A mechanism with a clear cause → effect chain | "Explain how X leads to Y", or "what would happen if…" |
| A formula or quantitative method (dilutions, CFU/mL, molarity, enzyme kinetics, statistics) | Calculation with a worked numeric example |
| A classification (types of X, categories of Y) | "List and describe the types of X", matching/table question |
| A named exception, limitation, or common error | Trap-style "what can go wrong / what is the exception" |
| A term with a precise technical definition (often **bold** on slides) | Straight definition, or MCQ with near-synonym distractors |
| An emphasized number, "not", "only", "except" (often red/underlined) | True/false or MCQ trap built on that exact detail |
| A slide titled "Objectives" / "Learning outcomes" | Treat each outcome as a near-literal draft question — professors often write these as the skeleton they examine from |

A concept that fits no archetype still needs a retrieval item: ask for its definition or what it connects to.

## 3b. Egyptian university exam conventions

Written papers in Egyptian faculties (science, agriculture, pharmacy, medicine, etc.) reuse a small set of stems. Use the doctor's own stems from the ledger when you have them; otherwise default to these. Write predicted questions with these exact stems, and write each model answer the way it is marked — usually one mark per correct point, so the number of points must match the marks.

| Stem | Arabic name students use | What a full-mark answer looks like |
|---|---|---|
| **Give reason(s) for…** / Explain why… | علل | One precise cause per item, 1–2 lines each, using the lecture's exact causal wording. No background paragraph. |
| **Write short notes on…** | اكتب نبذة / short notes | 4–6 points per item: definition → key feature(s) → function/importance → example. A labeled diagram adds marks where the lecture had one. |
| **Compare between X and Y** | قارن | A table with the lecture's own comparison points (structure, function, location, example…), one row per point. Points of difference only, matched pairwise. |
| **Define** / What is meant by… | عرّف / ما المقصود | The booklet/slide definition word for word, then one example. |
| **Put (✓) or (✗) and correct the wrong statement** | صح وخطأ مع التصحيح | Mark plus a corrected sentence that changes only the wrong word. Traps are usually a swapped term, number, or "increase/decrease". |
| **Correct the underlined word(s)** | صحح ما تحته خط | The single correct term. Usually built from confused pairs — list those pairs in Exam Traps. |
| **Complete the following** | أكمل | The exact missing term(s) from the slide sentence the item was copied from. |
| **Choose the correct answer** (MCQ, often a bubble sheet in credit-hour midterms) | اختر | Distractors are near-synonyms, sibling items from the same list, and swapped numbers. |
| **Draw a labeled diagram of…** | ارسم مع كتابة البيانات | The lecture's diagram with every label it had; marks go to labels. |
| **Mention / Enumerate…** | اذكر / عدد | Exactly the number of items asked, in the booklet's order and wording. |
| **What happens when…** / Explain the effect of… | ماذا يحدث | Cause → immediate effect → final consequence, using the mechanism from the lecture. |

Practical points:
- **Midterms** in credit-hour programs are often MCQ/true-false on paper or electronic forms; **finals** are usually written, "answer all questions," with several stems mixed per question. Predict the paper's skeleton (e.g., "Q1 short notes ×3, Q2 give reasons ×4, Q3 compare, Q4 diagram") from the ledger when possible.
- When a past question repeats, the usual change is the stem, not the topic (last year "Define X", this year "Write short notes on X"). Predict the topic with the stems the doctor uses, not only last year's exact question.
- Model answers stay in English (the exam's language) and use the doctor's terminology, not textbook synonyms.

## 4. Parsing professor transcripts (Arabic & code-switched)

Transcripts are often spoken Arabic with English technical terms mixed in. Read them for meaning, then surface spoken exam cues. Output stays English; attribute as "professor's verbal emphasis."

**Arabic exam-cue phrases to scan for** (dialectal variants included):

| Arabic cue | Meaning | Treat as |
|---|---|---|
| ده مهم للامتحان / دي مهمة في الامتحان | this is important for the exam | HIGH signal |
| هييجي في الامتحان / ده جاي / متوقع ييجي | this is coming in the exam | HIGH signal |
| ركزوا على / خدوا بالكم من | focus on / pay attention to | HIGH/MEDIUM |
| لازم تعرفوا / لازم تعرفوا دي | you must know this | HIGH signal |
| متوقع سؤال / في سؤال على ده | expect a question on this | HIGH signal |
| احفظوا / دي محفوظة | memorize this | must-memorize |
| ده أساسي / دي نقطة أساسية | this is fundamental / key point | MEDIUM/HIGH |
| النقطة دي مهمة | this point is important | MEDIUM |
| اللي فات ده مش مهم / سيبوا ده | skip this / not important | less repetition, still covered |
| محذوف / برا المنهج / مش مقرر / مش هسأل فيها / مش هتيجي | dropped / outside the syllabus / not on the exam | **exclude** — scope ledger (§0a) |
| اقروها بس / دي للفهم بس / مش للحفظ | just read it / for understanding only | read-only: short answer depth, still covered (§0a) |
| الامتحان لحد المحاضرة دي / لحد هنا | the exam goes up to here | scope cutoff (§0a) |
| حطوا عليها نجمة / علّموا عليها / حطوا خط تحتها | put a star on it / mark it / underline it | HIGH signal (also check the student's copy for the star) |
| دي جت السنة اللي فاتت / دي بتيجي كل سنة | this came last year / this comes every year | HIGH — cross-check against the ledger (§0c) |
| خلي بالك من الرسمة / ارسموها | watch the diagram / draw it | diagram question likely |
| دي سؤال امتحان / دي تتسأل | this is an exam question / this gets asked | HIGH signal |
| ممكن أجيبها / مش بعيد تيجي | I might bring it / it could come | MEDIUM |

**Franco-Arabic (Arabizi) cues** — class-group messages and student notes are often written in Latin letters with numbers for Arabic sounds (2 = ء, 3 = ع, 5 = خ, 7 = ح). Normalize before scanning: `da mohem lel emte7an` = ده مهم للامتحان, `hayegy fel emte7an` = هييجي في الامتحان, `ma7zoof` = محذوف, `barra el manhag` = برا المنهج, `msh hayes2al feha` = مش هيسأل فيها, `el doctor 2al` = الدكتور قال. Spelling varies freely (`emte7an` / `imti7an` / `exam`); match by sound, not exact spelling.

**English cues** (for English transcripts): "important for the exam," "this will be on the test," "you must know this," "expect a question," "key concept for the exam," "focus your study on," "the most critical part here for the exam is," "guaranteed," "exam alert," "not included," "skip this part."

**Auto-transcribed (speech-to-text) transcripts.** Machine transcripts of Egyptian Arabic lectures garble English technical terms, often writing them in Arabic letters or as near-miss words (e.g., "الميتوكوندريا", "الـ ATP", or a sound-alike word in place of an enzyme name). Before extracting cues:
- Map garbled terms back to the slide vocabulary by sound and context; when unsure, write `[unclear term — likely X, slide 7]` instead of guessing silently.
- Treat a cue as real only when the surrounding sentence makes sense; a lone "امتحان" inside garbled text is weak evidence.
- **Repetition is emphasis.** A professor saying the same sentence two or three times, slowing down, or dictating ("اكتبوا ورايا" / "write after me") is signalling exam material — treat as a MEDIUM/HIGH cue even without the word "exam."
- Keep the timestamp or line number of each hit so the student can re-listen.

When a cue fires, capture: the exact topic it points to, the verbatim statement + English translation, the source location (lecture, timestamp/line), the date, and the doctor — then log it as a signal linked back to the relevant slide.

## 5. Faithfulness rule

- Default: build only from the student's sources; preserve the professor's exact terminology, naming, phrasing, numbering, and methods (do not "correct" them into standard textbook language — the exam grades *their* terms). If the professor's version conflicts with the textbook, follow the professor and flag the conflict in the error-and-contradiction audit (`solving-layer.md` §12).
- **Source tags everywhere.** Every fact, prediction, and worked example carries where it came from: `L3 s12` (lecture 3, slide 12), `Booklet p45`, `Final 2023 Q2`, `Transcript L5 32:10`, `Group msg 12 Nov`. A claim without a tag is either outside-source (flag it) or shouldn't be there.
- Outside knowledge is permitted **only** when a concept is (a) central to the material and (b) mentioned/repeated by slides or professor but explained too poorly to study from. Add the minimum clarification — a few lines, never a section — and mark it `[Outside-source clarification: …]` in the "outside" style. Never introduce topics the professor never raised.
- **No invented exam material.** Never pull generic or web exam questions when the student's own materials exist. If a procedure needs an example and none exists in the sources, label it **[Illustrative example, not from the course]**.
- **When sources disagree** (two slides, slide vs booklet, transcript vs classmate notes), don't silently pick one: show both with tags, say which to follow for the exam and why (booklet and later sources usually win), and list it in the audit.
- If asked to verify a fact against the live web, do it only on explicit request; by default web search is OFF because the exam tests the professor's material, not the literature.
