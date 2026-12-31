/* Dashboard, question cards, planner and mocks for guides made by build_guide.py */
(() => {
  "use strict";
  const C = JSON.parse(document.getElementById("course-data").textContent), S = window.Study;
  const KEY = "study:" + C.course.id;
  const $ = (s, el) => (el || document).querySelector(s);
  const h = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
  const btn = (text, fn) => { const b = h("button", "btn", text); b.type = "button"; b.onclick = fn; return b; };
  let state = S.blank();
  try { state = Object.assign(S.blank(), JSON.parse(localStorage.getItem(KEY)) || {}); } catch (e) {}
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} };
  const items = Object.fromEntries(C.items.map(i => [i.id, i]));
  const concepts = Object.fromEntries(C.concepts.map(c => [c.id, c]));
  const diagrams = Object.fromEntries((C.diagrams || []).map(d => [d.id, d]));
  const link = id => { const a = h("a", "", concepts[id] ? concepts[id].name : id); a.href = "#c-" + id; return a; };

  function diagramBox(d, host) {
    const fig = h("figure", "fig");
    if (d.image) { const i = h("img"); i.src = d.image; i.alt = d.title || "Lecture figure"; fig.appendChild(i); }
    if (d.svg) { const w = h("div", "svgbox"); w.innerHTML = d.svg; fig.appendChild(w); }  /* authored by the guide builder */
    const cap = h("figcaption");
    for (const [name, list] of [["Labels", d.labels], ["Relationships to show", d.features], ["Common mistakes", d.mistakes]]) {
      if (!list || !list.length) continue;
      cap.appendChild(h("b", "", name));
      const ul = h("ul"); list.forEach(x => ul.appendChild(h("li", "", x))); cap.appendChild(ul);
    }
    fig.appendChild(cap); host.appendChild(fig);
  }

  /* one question: answer first, then reveal, then mark yourself */
  function card(item) {
    const stage = S.stageOf(item), box = h("div", "qcard");
    box.dataset.item = item.id;
    const head = h("div", "qhead");
    head.appendChild(h("span", "tag t-must", item.kind.replace("_", " ")));
    if (item.marks) head.appendChild(h("span", "tag t-extra", item.marks + " marks · " + item.marks_source));
    const from = S.originOf(item);
    head.appendChild(h("span", "tag " + (from === "lecture" ? "t-out" : from === "student_prediction" ? "t-extra" : "t-hot"), S.ORIGINS[from]));
    box.appendChild(head);
    box.appendChild(h("div", "qtext", item.q));
    let typed = null, picked = null;
    const done = (correct, unsure, error) => {
      S.record(state, C, { item: item.id, at: Date.now(), correct, unsure, error,
                           typed: typed ? typed.value : "", onPaper: !!(paper && paper.checked) });
      item.concepts.forEach(c => S.markSeen(state, c, Date.now()));
      save(); ans.querySelector(".grade").replaceChildren(h("span", "score", "Saved.")); refresh();
    };
    let paper = null;
    if (stage === "recognition" && item.options) {
      const opts = h("div", "opts");
      item.options.forEach(o => { const b = h("button", "opt", o); b.type = "button"; b.onclick = () => { if (picked !== null) return; picked = o; show(); b.classList.add(o === item.a ? "right" : "wrong"); done(o === item.a, false, o === item.a ? null : "confusion"); }; opts.appendChild(b); });
      box.appendChild(opts);
    } else if (stage === "written" || stage === "recall") {
      typed = h("textarea", "answer"); typed.rows = stage === "written" ? 5 : 2;
      typed.setAttribute("aria-label", "Your answer"); typed.placeholder = "Write your answer before revealing";
      box.appendChild(typed);
    } else {
      box.appendChild(h("p", "lede", "Draw it on blank paper with labels, then reveal."));
    }
    if (stage === "written" || stage === "drawn") {
      const l = h("label", "paper"); paper = h("input"); paper.type = "checkbox";
      l.append(paper, " I answered on paper"); box.appendChild(l);
    }
    const ans = h("div", "why"); ans.hidden = true;
    const show = () => { ans.hidden = false; item.concepts.forEach(c => { if (!state.seen[c]) S.markSeen(state, c, 0); }); };
    const reveal = btn("Reveal answer", () => {
      const tried = stage === "recognition" || (typed && typed.value.trim()) || (paper && paper.checked);
      show(); reveal.hidden = true;
      if (!tried) {
        item.concepts.forEach(c => S.markSeen(state, c, Date.now())); save();
        ans.querySelector(".grade").replaceChildren(h("span", "score", "Revealed without trying: counts as seen only."));
      }
      refresh();
    });
    if (item.a) ans.appendChild(h("p", "", item.a));
    for (const [k, label] of [["keywords", "Keywords"], ["minimum", "Minimum to pass"], ["full", "Full-mark version"], ["losses", "Where marks are lost"], ["alternatives", "Also accepted"], ["criteria", "Self-marking"]]) {
      const v = item[k]; if (!v || !v.length) continue;
      const p = h("p"); p.appendChild(h("b", "", label + ": ")); p.append([].concat(v).join("; ")); ans.appendChild(p);
    }
    const d = diagrams[item.diagram || (concepts[item.concepts[0]] || {}).diagram];
    if (stage === "drawn" && d) {
      diagramBox(d, ans);
      const ul = h("ul", "check"); (d.checklist || []).forEach(x => { const li = h("li"), l = h("label"), c = h("input"); c.type = "checkbox"; l.append(c, " " + x); li.appendChild(l); ul.appendChild(li); });
      ans.appendChild(ul);
    }
    const grade = h("div", "qtools grade");
    if (stage !== "recognition") {
      grade.append(btn("I had it", () => done(true, false, null)), btn("Partly / unsure", () => done(false, true, sel.value)), btn("I missed it", () => done(false, false, sel.value)));
      const sel = h("select"); sel.setAttribute("aria-label", "What went wrong");
      for (const [k, v] of Object.entries(S.ERRORS)) { const o = h("option", "", v); o.value = k; sel.appendChild(o); }
      if (stage === "drawn") sel.value = "drawing";
      grade.appendChild(sel);
    }
    ans.appendChild(grade);
    if (stage !== "recognition") box.appendChild(reveal);
    box.appendChild(ans);
    return box;
  }

  function fill(host, ids) { host.replaceChildren(...ids.filter(id => items[id]).map(id => card(items[id]))); }

  const TILES = [
    ["Source coverage", m => `${m.source.inspected} of ${m.source.slides} slides inspected · ${m.source.manual} need manual review · ${m.source.explained} of ${m.source.concepts} concepts explained`, null],
    ["Understanding", m => `${m.understanding.seen} seen · ${m.understanding.never_seen} never seen · ${m.understanding.with_help} only with help`, "never_studied"],
    ["Independent recall", m => `${m.recall.independent} of ${m.recall.of} recalled · ${m.recall.delayed} still recalled after a delay`, "high_low"],
    ["Written answers", m => `${m.written.done} of ${m.written.of} written independently`, "never_written"],
    ["Diagrams", m => `${m.diagram.identified} identified · ${m.diagram.done} of ${m.diagram.of} drawable concepts reproduced`, "never_drawn"],
    ["Weak spots", m => `${m.weaknesses} wrong or unsure on last try`, "wrong"],
    ["Past questions", m => `${m.history.with} concepts have one among those you sent · ${m.history.without} have none and can still come`, "unasked"]
  ];
  let active = null;
  function refresh() {
    const m = S.metrics(state, C), tiles = $("#tiles");
    if (tiles) tiles.replaceChildren(...TILES.map(([name, text, key]) => {
      const t = h("div", "stat"); t.append(h("b", "", name), h("span", "", text(m)));
      if (key) t.appendChild(btn("Show", () => { active = key; listFilter(); }));
      return t;
    }));
    document.querySelectorAll("[data-filter]").forEach(b => {
      b.textContent = `${S.FILTERS[b.dataset.filter][0]} (${S.filter(state, C, b.dataset.filter).length})`;
    });
    listFilter(); mistakes();
  }
  function listFilter() {
    const host = $("#filtered"); if (!host || !active) return;
    const ids = S.filter(state, C, active), ul = h("ul");
    ids.forEach(id => { const li = h("li"); li.append(link(id), ` · ${concepts[id].priority}`); ul.appendChild(li); });
    host.replaceChildren(h("h4", "", `${S.FILTERS[active][0]}: ${ids.length}`), ul);
  }
  function mistakes() {
    const host = $("#mistakes-list"); if (!host) return;
    const q = S.retestQueue(state, Date.now()).filter(x => items[x.item]);
    host.replaceChildren(...(q.length ? q.map(x => {
      const p = h("p"), when = x.due <= Date.now() ? "due now" : "due " + new Date(x.due).toLocaleString([], { weekday: "short", hour: "2-digit", minute: "2-digit" });
      p.append(h("span", "tag " + (x.wrong ? "t-trap" : "t-extra"), when), " " + items[x.item].q + (x.error ? " · " + (S.ERRORS[x.error] || x.error) : ""));
      return p;
    }) : [h("p", "lede", "Nothing yet. Missed and due questions appear here.")]));
    const retry = $("#retest-cards"); if (retry && retry.childElementCount) fill(retry, q.filter(x => x.due <= Date.now()).map(x => x.item));
  }

  document.querySelectorAll("[data-peek]").forEach(d => d.addEventListener("toggle", () => {
    if (!d.open) return;
    d.dataset.peek.split(" ").filter(Boolean).forEach(c => S.markSeen(state, c, Date.now())); save(); refresh();
  }));
  const lb = $("#lb");
  if (lb) {
    document.querySelectorAll("figure.fig img").forEach(im => im.onclick = () => { $("img", lb).src = im.src; lb.hidden = false; });
    lb.onclick = () => { lb.hidden = true; };
    document.addEventListener("keydown", ev => { if (ev.key === "Escape") lb.hidden = true; });
  }
  document.querySelectorAll("[data-items]").forEach(el => fill(el, el.dataset.items.split(" ")));
  document.querySelectorAll("[data-seen]").forEach(b => b.onclick = () => {
    b.dataset.seen.split(" ").forEach(c => S.markSeen(state, c, Date.now())); save();
    b.textContent = "Marked as read (not the same as knowing it)"; refresh();
  });
  document.querySelectorAll("[data-filter]").forEach(b => b.onclick = () => { active = b.dataset.filter; listFilter(); });
  document.querySelectorAll("[data-mock]").forEach(b => b.onclick = () => {
    const ids = S.mocks(state, C)[b.dataset.mock], host = $("#mock-cards");
    fill(host, ids);
    if (!ids.length) host.appendChild(h("p", "lede", b.dataset.mock === "A" ? "No past-exam evidence was supplied, so there is no historical-style mock. Use B and C." : "Nothing to show yet."));
  });
  const retestBtn = $("#retest");
  if (retestBtn) retestBtn.onclick = () => fill($("#retest-cards"), S.retestQueue(state, Date.now()).filter(x => x.due <= Date.now()).map(x => x.item));

  const planBtn = $("#plan-make");
  if (planBtn) planBtn.onclick = () => {
    const minutes = Math.max(0, +$("#plan-hours").value * 60 || 0), session = +$("#plan-session").value || 25;
    const p = S.plan(state, C, { minutes, session }), out = $("#plan-out");
    const rows = p.sessions.slice(0, 40).map((s, n) => {
      const box = h("div", "box b-must");
      box.appendChild(h("h4", "", `Session ${n + 1} · stop at ${s.max} minutes`));
      const ul = h("ul");
      s.tasks.forEach(t => {
        const li = h("li"), verb = { learn: "Read, close it, then answer", recall: "Say or write from memory", written: "Write the full answer", drawn: "Draw from memory" }[t.type];
        li.append(`${verb}: `, link(t.concept), ` (${t.minutes} min)`); ul.appendChild(li);
      });
      box.appendChild(ul);
      box.appendChild(h("p", "lede", "Finished early: do the retest list. Behind: stop at the limit, record the real time, make a new plan."));
      const time = h("input"); time.type = "number"; time.min = 1; time.setAttribute("aria-label", "Minutes it really took");
      box.append(time, btn("Record real minutes", () => {
        if (+time.value > 0) { state.times.push({ planned: s.minutes, actual: +time.value, at: Date.now() }); save(); planBtn.click(); }
      }));
      return box;
    });
    const head = [h("p", "lede", `Your pace factor is ${p.factor.toFixed(2)} (1 = as planned). ${p.sessions.length} sessions, about ${Math.round(p.minutes / 60 * 10) / 10} hours with breaks. Sleep is not study time: enter only waking hours you will really use.`)];
    if (p.omitted.length) {
      const box = h("div", "box b-trap");
      box.appendChild(h("h4", "", `This time does NOT cover ${p.omitted.length} concept(s); ${p.unseenOmitted.length} of them you have never seen`));
      const ul = h("ul"); p.omitted.forEach(id => { const li = h("li"); li.appendChild(link(id)); ul.appendChild(li); }); box.appendChild(ul);
      head.push(box);
    }
    out.replaceChildren(...head, ...rows);
  };

  const later = $("#later-add");
  const drawLater = () => { const u = $("#later-list"); if (u) u.replaceChildren(...state.later.map(x => h("li", "", x))); };
  if (later) later.onclick = () => { const f = $("#later-text"); if (f.value.trim()) { state.later.push(f.value.trim()); f.value = ""; save(); drawLater(); } };

  const exp = $("#export");
  if (exp) exp.onclick = () => {
    const a = h("a"); a.href = URL.createObjectURL(new Blob([S.exportState(state, C)], { type: "application/json" }));
    a.download = C.course.id + "-progress.json"; a.click(); URL.revokeObjectURL(a.href);
  };
  const imp = $("#import");
  if (imp) imp.onchange = async () => {
    try { state = S.importState(state, C, await imp.files[0].text()); save(); refresh(); drawLater(); $("#io-msg").textContent = "Progress merged."; }
    catch (e) { $("#io-msg").textContent = e.message; }
  };
  drawLater(); refresh();
})();
