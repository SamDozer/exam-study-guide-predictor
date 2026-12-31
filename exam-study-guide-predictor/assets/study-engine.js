/* Study engine: learning states, metrics, filters, mistakes, delayed retests,
   session planner and personal mock. Everything is computed from the course
   inventory plus the student's own attempts. No framework, no network. */
(function (root) {
  "use strict";
  const HOUR = 36e5;
  const DELAY = 12 * HOUR;        // a success this long after seeing the answer counts as delayed
  const FRESH = 10 * 60 * 1000;   // right after reading, a correct answer is not independent recall
  const RANK = { FOUNDATIONAL: 0, MAJOR: 1, CRITICAL: 2 };
  const ERRORS = {
    never_seen: "Never studied this", terminology: "Forgot the term", confusion: "Mixed up similar things",
    formulation: "Understood, could not write it", causal: "Wrong cause and effect",
    keywords: "Missing scientific keywords", drawing: "Drawing or labelling", calculation: "Calculation or units",
    misread: "Misread the question"
  };
  const MINUTES = { learn: 6, recall: 2, written: 8, drawn: 7, recognition: 1 };

  const blank = () => ({ version: 1, seen: {}, attempts: [], done: {}, times: [], later: [] });

  function stageOf(item) {
    if (item.kind === "mcq" || item.kind === "tf") return "recognition";
    if (item.kind === "draw") return "drawn";
    if (item.kind === "label") return "recall";
    if (["recognition", "recall", "written", "drawn"].includes(item.production)) return item.production;
    return item.kind === "essay" ? "written" : "recall";
  }

  function markSeen(state, id, at) { state.seen[id] = at; }

  /* an attempt: {item, at, correct, revealedFirst, typed, error, unsure} */
  function record(state, course, attempt) {
    const item = course.items.find(i => i.id === attempt.item);
    if (!item) return state;
    const a = Object.assign({ stage: stageOf(item), concepts: item.concepts }, attempt);
    const lastShown = Math.max(...a.concepts.map(c => state.seen[c] || 0));
    a.fresh = !!a.revealedFirst || (lastShown > 0 && a.at - lastShown < FRESH);
    a.delayed = !a.revealedFirst && lastShown > 0 && a.at - lastShown >= DELAY;
    state.attempts.push(a);
    return state;
  }

  function mastery(state, course, id) {
    const mine = state.attempts.filter(a => a.concepts.includes(id));
    const own = mine.filter(a => a.correct && !a.fresh);
    const last = mine[mine.length - 1];
    const has = stage => own.some(a => a.stage === stage && (stage !== "written" || (a.typed || "").trim().length > 0 || a.onPaper));
    const concept = course.concepts.find(c => c.id === id) || {};
    return {
      seen: !!state.seen[id] || mine.length > 0,
      tested: mine.length > 0,
      assisted: mine.some(a => a.correct && a.fresh),
      recognized: own.some(a => a.stage === "recognition"),
      recalled: has("recall") || has("written"),
      written: has("written"),
      drawn: has("drawn"),
      drawable: !!concept.diagram,
      delayed: own.some(a => a.delayed && a.stage !== "recognition"),
      wrong: !!last && !last.correct,
      unsure: !!last && !!last.unsure,
      lastError: last && !last.correct ? last.error : null
    };
  }

  const table = (state, course) => course.concepts.map(c => Object.assign({ c }, mastery(state, course, c.id)));
  const HISTORY = ["past_exam", "recalled_exam"];
  const lowHistory = c => !(c.evidence || []).some(e => HISTORY.includes(e.kind));
  /* where a question came from: what people remember is a sample of past exams, never the whole exam */
  const ORIGINS = { past_exam: "Came in a past paper", recalled_exam: "Came before (from memory)",
                    student_prediction: "Predicted by others", lecture: "From your lectures" };
  const originOf = item => ORIGINS[item.origin] ? item.origin : "lecture";
  const weak = m => m.wrong || m.unsure || !m.recalled || (m.drawable && !m.drawn);

  const FILTERS = {
    never_studied: ["Never studied", m => !m.seen],
    never_tested: ["Never tested", m => !m.tested],
    never_written: ["Never written", m => !m.written && RANK[m.c.priority] > 0],
    never_drawn: ["Never drawn", m => m.drawable && !m.drawn],
    wrong: ["Answered incorrectly", m => m.wrong],
    high_low: ["High importance, low mastery", m => RANK[m.c.priority] > 0 && weak(m)],
    quiet_important: ["Important, no past question sent", m => lowHistory(m.c) && RANK[m.c.priority] > 0],
    unasked: ["No past question sent (can still come)", m => lowHistory(m.c)],
    unresolved: ["Unresolved source", m => m.c.verification === "unverified" || m.c.verification === "conflict"]
  };
  const filter = (state, course, key) => table(state, course).filter(FILTERS[key][1]).map(m => m.c.id);

  /* five separate measures; never combined into one percentage */
  function metrics(state, course) {
    const t = table(state, course), count = f => t.filter(f).length;
    const s = course.stats || {};
    return {
      source: { slides: s.slides_total || 0, inspected: s.slides_inspected || 0, manual: s.slides_manual_review || 0,
                concepts: t.length, explained: s.concepts_explained || 0 },
      understanding: { seen: count(m => m.seen), never_seen: count(m => !m.seen), with_help: count(m => m.assisted),
                       recognized: count(m => m.recognized) },
      recall: { independent: count(m => m.recalled), delayed: count(m => m.delayed), of: t.length },
      written: { done: count(m => m.written), of: count(m => RANK[m.c.priority] > 0) },
      diagram: { identified: (course.diagrams || []).length, done: count(m => m.drawn), of: count(m => m.drawable) },
      weaknesses: count(m => m.wrong || m.unsure),
      history: { with: count(m => !lowHistory(m.c)), without: count(m => lowHistory(m.c)) }
    };
  }

  function retestQueue(state, now) {
    const last = {};
    for (const a of state.attempts) last[a.item] = a;
    return Object.values(last)
      .map(a => ({ item: a.item, due: a.at + (a.correct && !a.fresh ? 24 * HOUR : a.correct ? DELAY : HOUR / 2),
                   wrong: !a.correct, error: a.error || null }))
      .filter(q => q.wrong || q.due <= now + 24 * HOUR)
      .sort((x, y) => x.due - y.due);
  }

  /* how long this student really takes: actual / planned, median of the last five */
  function pace(state) {
    const r = state.times.slice(-5).map(t => t.actual / t.planned).filter(x => x > 0).sort((a, b) => a - b);
    return r.length ? Math.min(3, Math.max(0.7, r[Math.floor(r.length / 2)])) : 1;
  }

  /* work list in triage order: unseen first, then untried diagrams, misunderstandings,
     written answers, retrieval, and only then what is already mastered */
  function tasks(state, course) {
    const t = table(state, course).sort((a, b) => RANK[b.c.priority] - RANK[a.c.priority]);
    const out = [], taken = new Set();
    const itemFor = (id, stage) => course.items.find(i => i.concepts.includes(id) && stageOf(i) === stage);
    const add = (tier, m, type, item) => {
      const key = m.c.id + ":" + type;
      if (taken.has(key)) return;
      taken.add(key);
      out.push({ tier, concept: m.c.id, type, item: item ? item.id : null, priority: m.c.priority, minutes: MINUTES[type] });
    };
    t.filter(m => !m.seen).forEach(m => add(1, m, "learn", itemFor(m.c.id, "recall")));
    t.filter(m => m.drawable && !m.drawn).forEach(m => add(2, m, "drawn", itemFor(m.c.id, "drawn")));
    t.filter(m => m.wrong).forEach(m => add(3, m, "recall", itemFor(m.c.id, "recall")));
    t.filter(m => RANK[m.c.priority] > 0 && !m.written && itemFor(m.c.id, "written"))
      .forEach(m => add(4, m, "written", itemFor(m.c.id, "written")));
    t.filter(m => !m.recalled).forEach(m => add(5, m, "recall", itemFor(m.c.id, "recall")));
    t.filter(m => m.recalled && !m.delayed).forEach(m => add(7, m, "recall", itemFor(m.c.id, "recall")));
    return out.sort((a, b) => a.tier - b.tier);
  }

  /* opts: {minutes (study time left, sleep already removed), session = 25, rest = 5} */
  function plan(state, course, opts) {
    const factor = pace(state), size = opts.session || 25, rest = opts.rest === undefined ? 5 : opts.rest;
    const all = tasks(state, course).map(x => Object.assign(x, { minutes: Math.ceil(x.minutes * factor) }));
    const sessions = [];
    let used = 0, cur = null, i = 0;
    for (; i < all.length; i++) {
      const x = all[i];
      if (!cur || cur.minutes + x.minutes > size) {
        const cost = (sessions.length ? rest : 0) + x.minutes;
        if (used + cost > opts.minutes) break;
        used += sessions.length ? rest : 0;
        cur = { tasks: [], minutes: 0, max: Math.max(size, x.minutes) };
        sessions.push(cur);
      }
      if (used + x.minutes > opts.minutes) break;
      cur.tasks.push(x);
      cur.minutes += x.minutes;
      used += x.minutes;
    }
    const covered = new Set(sessions.flatMap(s => s.tasks.map(x => x.concept)));
    const omitted = [...new Set(all.slice(i).map(x => x.concept))].filter(id => !covered.has(id));
    const unseenOmitted = omitted.filter(id => !mastery(state, course, id).seen);
    return { sessions, omitted, unseenOmitted, factor, minutes: used, complete: i >= all.length };
  }

  /* follow the latest confirmed format */
  function currentFormat(course) {
    const list = ((course.course || {}).exam || {}).confirmed || [];
    return list.slice().sort((a, b) => String(a.date).localeCompare(String(b.date))).pop() || null;
  }
  function allowed(course, item) {
    const f = currentFormat(course);
    return !f || !(f.excluded_kinds || []).includes(item.kind);
  }

  function mocks(state, course, size) {
    const n = size || 20, byId = Object.fromEntries(course.concepts.map(c => [c.id, c]));
    const pool = course.items.filter(i => allowed(course, i));
    const used = new Set();
    const take = (list, limit) => {
      const out = [];
      for (const i of list) { if (out.length >= limit) break; if (!used.has(i.id)) { used.add(i.id); out.push(i.id); } }
      /* a small bank may have nothing unused left: repeating beats an empty exam */
      if (!out.length) out.push(...list.slice(0, limit).map(i => i.id));
      return out;
    };
    const has = (i, f) => i.concepts.some(c => byId[c] && f(byId[c]));
    const hard = i => ({ drawn: 3, written: 2, recall: 1, recognition: 0 })[stageOf(i)];
    const A = take(pool.filter(i => has(i, c => !lowHistory(c)))
      .sort((a, b) => HISTORY.includes(b.origin) - HISTORY.includes(a.origin)), n);
    const perTopic = {};
    pool.forEach(i => { const c = byId[i.concepts[0]]; if (c) (perTopic[c.topic] = perTopic[c.topic] || []).push(i); });
    const spread = [];
    for (let k = 0; spread.length < pool.length && k < pool.length; k++)
      Object.values(perTopic).forEach(list => {
        list.sort((a, b) => used.has(a.id) - used.has(b.id) || hard(b) - hard(a));
        if (list[k]) spread.push(list[k]);
      });
    const B = take(spread, Math.max(n, Object.keys(perTopic).length));
    const C = take(pool.filter(i => has(i, c => lowHistory(c))).sort((a, b) => hard(b) - hard(a)), n);
    const m = Object.fromEntries(table(state, course).map(x => [x.c.id, x]));
    const mine = pool.filter(i => i.concepts.some(c => m[c] && m[c].tested && weak(m[c])) ||
                                  i.concepts.some(c => m[c] && !m[c].tested));
    const score = i => Math.max(...i.concepts.map(c => m[c] ? (m[c].wrong ? 3 : m[c].unsure ? 2 : m[c].tested ? 1 : 0) : 0));
    const D = mine.sort((a, b) => score(b) - score(a)).slice(0, n).map(i => i.id);
    return { A, B, C, D };
  }

  const exportState = (state, course) => JSON.stringify({ course: course.course.id, exported: state }, null, 1);
  /* import merges; it never deletes progress, and keeps ids this version no longer has */
  function importState(state, course, text) {
    let data;
    try { data = JSON.parse(text); } catch (e) { throw new Error("That file is not a progress export."); }
    if (!data || data.course !== course.course.id || !data.exported || !Array.isArray(data.exported.attempts))
      throw new Error("That file is not a progress export for this course.");
    const inc = data.exported, out = Object.assign(blank(), state);
    for (const [k, v] of Object.entries(inc.seen || {})) out.seen[k] = Math.max(out.seen[k] || 0, v);
    const have = new Set(out.attempts.map(a => a.item + "@" + a.at));
    for (const a of inc.attempts)
      if (a && typeof a.item === "string" && Array.isArray(a.concepts) && !have.has(a.item + "@" + a.at)) out.attempts.push(a);
    out.attempts.sort((a, b) => a.at - b.at);
    Object.assign(out.done, inc.done || {});
    out.later = [...new Set([...(out.later || []), ...(inc.later || [])])];
    if ((inc.times || []).length > out.times.length) out.times = inc.times;
    return out;
  }

  const api = { blank, ORIGINS, originOf, stageOf, markSeen, record, mastery, table, metrics, FILTERS, filter, retestQueue, pace,
                tasks, plan, mocks, currentFormat, exportState, importState, ERRORS, DELAY, FRESH };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Study = api;
})(typeof window !== "undefined" ? window : this);
