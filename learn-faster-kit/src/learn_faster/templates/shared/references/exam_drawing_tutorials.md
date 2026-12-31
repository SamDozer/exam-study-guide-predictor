# Drawing practice

Two levels. **Recall, always:** every independently drawable concept (pathway, scheme, curve, instrument, structure, gel, or a process taught as a sequence of pictures) has a `draw` item with the lecture figure, labels, checklist and common mistakes, whether or not a past paper ever asked for it. **Full studio, where it must be reproduced:** the step-by-step version below, for CRITICAL and MAJOR drawable concepts or on request. An explanation of a figure is not practice in drawing it.

Start the studio from `assets/drawing-studio.html`. The reference example is the parasitology practical guide in the repository (`docs/examples/parasitology-practical/`).

## What each diagram gets

1. **The professor's own diagram** (render it with `scripts/slide_images.py`), with a numbered mask over every label, grouped into 2–3 **layers** (e.g. outer structures / central axis / flagella), so the student recalls labels layer by layer, all at once, or **blind** with the diagram's name hidden.
2. **A hand-drawable SVG built step by step**: one `<g class="ds" data-step="N">` per step; earlier steps dim, the current one glows, later ones stay faint. Simpler than the original, but containing every graded structure.
3. **3–6 steps**, each with a short title and one concrete instruction in drawing terms: outline first, then internal landmarks, then appendages, then the labels.
4. **A one-line drawing order** (memory sentence), e.g. "Pear outline → 2 owl eyes in a heart disc → spine and smile → 4 pairs of flagella".
5. **A time target** (usually about 2 minutes), with the timer.
6. **A full-mark checklist**: what examiners grade (label count, structures that must appear, common omissions).
7. **A self-check**: after drawing on paper, the student ticks each label drawn and named correctly; the score is saved.

## Rules

- **Draw what the professor's sheet shows**, not a textbook version or a simplified lab sketch; doctors have rejected simplified drawings. If sources differ, follow the sheet and say so.
- **Label wording matches the sheet exactly, in full.** Never abbreviate in the drawing ("max. palp", "Contractile vac.", "Adhesive disk" for "Region of adhesive disk"): students copy the drawing onto the exam paper.
- **Label count equals the sheet's**, numbered in the order the sheet reads, with the same numbers in the masks, legend, SVG and self-check.
- **Look-alike pairs share one template**, with the single difference named in bold (female *Culex* vs *Anopheles*: same mouthparts, SHORT vs LONG maxillary palps).
- **Mark past-exam diagrams** (badge and dot on the tab) and order tabs by exam priority.
- Plan instruction: draw each diagram once guided, then once blind on blank paper, circling missed labels in red; redo the missed ones next morning.
- Masks are percentages of the image (`b: [x1, y1, x2, y2]`); check every box lands on its label before delivering.
- Anki: one card per diagram with all labels masked, plus one per layer, in a "Drawings" subdeck (`spaced-repetition.md`).
