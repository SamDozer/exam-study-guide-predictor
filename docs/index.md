---
title: Exam Study Guide & Predictor — AI exam prediction from your own slides
description: Free Claude skill that predicts your exam from your own lecture slides, past papers and Arabic lecture transcripts, and builds a study guide, model answers and optional Anki flashcards.
---

**Upload your lecture slides, past papers, and the doctor's notes. Get back what the exam will most likely ask, how to answer it for full marks, and a study guide built for the night before.**

It's a free, open-source [Claude skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview) for students: an AI exam predictor and study-guide generator that works only from *your* course material — slides (PDF or PowerPoint), the professor's booklet (المذكرة), lecture transcripts in English or Arabic, past exam papers (even phone photos), model answers, and lab manuals.

[**See a real example →**](examples/environmental-biotechnology/) · [**Install the skill**](https://github.com/SamDozer/exam-study-guide-predictor#install-the-skill) · [**GitHub**](https://github.com/SamDozer/exam-study-guide-predictor)

## Example: practical exam with a hand-drawing studio

[Open the parasitology practical guide →](examples/parasitology-practical/): 51 specimen photos with their names removed, a spot-ID quiz, 6 exam drawings taught step by step with masked-label recall, and a [131-card Anki deck](examples/parasitology-practical/anki/Parasitology_Practical_Labs1-8.apkg).

![Drawing studio: masked labels on the professor's diagram, step-by-step drawing guide beside it](images/para-drawing-studio.jpg)

## Featured: a full midterm guide with the real slides explained

[Open the BtBio 413 midterm guide →](examples/btbio-413-midterm/): built in one night from two lecture PDFs, past midterms and quizzes. Every important slide is shown and explained for the exam: what's tested, every label decoded, life cycles step by step.

![The amoeba invasion slide followed by its five numbered steps explained](images/btbio-slide-steps.jpg)

![Giardia cyst and trophozoite slides side by side with every label decoded](images/btbio-slide-labels-dark.jpg)

![Questions ranked by how often past exams asked them](images/btbio-repeated.jpg)

![Interactive past-paper questions](images/btbio-bank-dark.jpg)

## A real example

A practical-exam guide for an Environmental Biotechnology course (BTBio 425), made from the lab manuals, lecture transcripts and specimen photos. [Open the full guide](examples/environmental-biotechnology/).

![Exam blueprint: what the doctor said is guaranteed, the exam structure, and what was repeatedly emphasized](images/example-blueprint.png)

![Predicted exam questions with model answers](images/example-predicted-questions.png)

![Calculations solved step by step, with the classic trap highlighted](images/example-calculations.png)

![Master identification table for selective and differential media](images/example-media-table.png)

![One-page rapid revision sheet](images/example-rapid-revision.png)

## What it does

- **Predicts the exam** from the evidence: past papers, what the doctor said in lectures (it reads Egyptian Arabic, including messy transcripts and Franco-Arabic group messages), what's bold, underlined or red on the slides, and how much each topic is worth in marks. Every prediction is tagged HIGH, MEDIUM or LOW, with the reason.
- **Keeps facts and guesses apart.** What the doctor actually said is on the exam is quoted word for word; what the skill predicts is clearly marked as a prediction.
- **Teaches you how to answer.** Question-type recognition, model answers written to the marks, the traps, and a time plan for the exam room.
- **Works for Egyptian midterms and finals.** Courses split between several doctors, dropped material (محذوف), and the usual question styles: Give reasons, Write short notes, Compare, ✓/✗ with correction.
- **Optional flashcards.** It can turn the predicted questions into Anki cards, or coach you with spaced repetition until exam day — only if you ask.

Built for biology, biotechnology, biochemistry, microbiology, chemistry and related courses, and it adapts to any subject you give it.

[Get it on GitHub](https://github.com/SamDozer/exam-study-guide-predictor) — free, MIT licensed.
