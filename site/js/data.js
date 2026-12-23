/* Shared helpers and data loading. Everything the other files share lives in window.TA.

   TA.on("data", fn)   stock periods (data.json) are ready
   TA.on("watch", fn)  the ranking (watchlist.json) is ready
   TA.on("duel", fn)   the pairs of "Beat the model" (duel.json) are ready
   TA.on("tried", fn)  the ideas tried on the model (experiments.json), if the file is there
   TA.on("free", fn)   every free ticker (free.json), read after the rest: TA.loadFree()
   TA.on("fail", fn)   one of them could not be read: fn({what, error}) */
window.TA = (() => {
  const OPEN = "9999-12-31";

  /* ---------- page and text helpers ---------- */
  const $ = id => document.getElementById(id);
  const q = (sel, root = document) => root.querySelector(sel);
  const qa = (sel, root = document) => [...root.querySelectorAll(sel)];
  const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ESCAPES[c]);
  const fmt = n => Number(n).toLocaleString("en-US");
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const pct = v => v >= .1 ? Math.round(v * 100) + "%" : v >= .01 ? (v * 100).toFixed(1) + "%" : "<1%";
  const pct1 = v => (v * 100).toFixed(1) + "%";
  const isNum = v => typeof v === "number" && isFinite(v);

  /* "2020-01-02" -> "2 January 2020" */
  const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const day = iso => /^\d{4}-\d{2}-\d{2}/.test(iso || "") ? `${+iso.slice(8, 10)} ${MONTHS[+iso.slice(5, 7) - 1]} ${iso.slice(0, 4)}` : String(iso || "");
  /* "2020-07-01" -> 2020.5 */
  const decimal = iso => +iso.slice(0, 4) + (+iso.slice(5, 7) - 1) / 12 + (+iso.slice(8, 10) - 1) / 365;

  /* company names: drop "Class A Common Stock", and turn CAPITALS into Capitals */
  const shortName = s => s.replace(/\s+(-\s+)?((Class [A-Z] )?(Common|Ordinary) (Stock|Shares?)|Com (Stk|New))\b.*$/i, "");
  const title = s => {
    s = shortName(String(s ?? ""));
    return /[a-z]/.test(s) ? s : s.toLowerCase().replace(/(^|[\s.&(\/-])([a-z])/g, (m, before, c) => before + c.toUpperCase());
  };
  /* for the end of a sentence: no double full stop after "Inc." */
  const noDot = s => s.replace(/\.$/, "");

  /* ---------- events ---------- */
  const waiting = {}, ready = {};
  const on = (name, fn) => { name in ready ? fn(ready[name]) : (waiting[name] ??= []).push(fn) };
  /* one task per listener, so the browser can draw between them */
  const emit = (name, value) => {
    if (name !== "fail") ready[name] = value;
    for (const fn of waiting[name] || []) setTimeout(fn, 0, value);
  };
  /* run fn once, when the element comes near the screen. drawAll runs what is left, before a jump
     in the page, because a block drawn later would push the target down */
  const undrawn = new Set();
  const whenNear = (el, fn) => {
    const once = () => { if (undrawn.delete(once)) { io.disconnect(); fn() } };
    const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) once() }, { rootMargin: "700px 0px" });
    undrawn.add(once);
    io.observe(el);
    clearTimeout(whenNear.later); whenNear.later = setTimeout(prepareNext, 1500);
  };
  /* the blocks are drawn one by one while the reader does nothing, so that scrolling stays smooth */
  const idle = window.requestIdleCallback || (fn => setTimeout(fn, 60));
  const prepareNext = () => idle(() => { const [once] = undrawn; if (once) { once(); setTimeout(prepareNext, 120) } });
  const drawAll = () => [...undrawn].forEach(once => once());

  /* ---------- the archive ---------- */
  /* periods: one stock with one ticker. stocks: taid -> first day, last day, latest name.
     byTicker: ticker -> its periods, oldest first. until: last day of the data. */
  /* exchanges of a period in order: [{ex, from}], from is "" when the day of the move is not known */
  const pathOf = (moves, ex, from) => moves ? moves.split(",").map(m => { const i = m.lastIndexOf(" "); return { ex: m.slice(0, i), from: m.slice(i + 1) } }) : [{ ex, from }];
  /* its exchanges between two days. A stock that went to the Texas exchange stays with the one it left */
  const exchangesIn = (p, a, b) => {
    /* a later move without a day is left out: nobody knows if it falls between the two days */
    const seen = p.path.filter((m, i) => (m.from || !i) && m.from <= b && (p.path[i + 1]?.from || OPEN) >= a).map(m => m.ex === "TXSE" && p.path.length > 1 ? p.path[p.path.length - 2].ex : m.ex);
    return [...new Set(seen)];
  };

  function prepare(data) {
    const ix = Object.fromEntries(data.cols.map((k, i) => [k, i]));
    const periods = data.rows.map(r => ({
      taid: r[ix.taid], ticker: r[ix.ticker], name: r[ix.name], cik: r[ix.cik], ex: r[ix.exchange],
      from: r[ix.from], to: r[ix.to] || OPEN, rawTo: r[ix.to], active: !!r[ix.active], ended: r[ix.ended],
      holder: r[ix.holder_no], free: r[ix.free_days_before], adr: !!r[ix.adr],
      next: r[ix.next_ticker], again: r[ix.taken_again_on], path: pathOf(r[ix.moves], r[ix.exchange], r[ix.from]),
    })).sort((a, b) => a.from < b.from ? -1 : a.from > b.from ? 1 : 0);

    const stocks = new Map(), byTicker = new Map();
    let last = "";
    for (const p of periods) {
      let s = stocks.get(p.taid);
      if (!s) stocks.set(p.taid, s = { taid: p.taid, from: p.from, to: "", active: false, ended: "", cik: "", name: "", ticker: "" });
      if (p.to >= s.to) Object.assign(s, { to: p.to, ended: p.ended, active: p.active, name: p.name, cik: p.cik || s.cik, ticker: p.ticker });
      if (!byTicker.has(p.ticker)) byTicker.set(p.ticker, []);
      byTicker.get(p.ticker).push(p);
      if (p.from > last) last = p.from;
      if (p.rawTo > last) last = p.rawTo;
    }
    return { periods, stocks, byTicker, first: periods.length ? periods[0].from : "", until: data.until || last, built: data.built };
  }
  const owners = ps => new Set(ps.map(p => p.taid)).size;

  /* ---------- loading ---------- */
  async function read(name, file) {
    const inline = $("inline-" + name);   // standalone.html carries the files inside the page
    if (inline) return JSON.parse(inline.textContent);
    const r = await fetch(file);
    if (!r.ok) throw new Error(`${file}: ${r.status}`);
    return r.json();
  }
  const get = (name, file, make) => read(name, file).then(make).then(v => emit(name, v)).catch(error => emit("fail", { what: name, error }));
  /* free: ticker -> {t, was, freed, p} */
  let asked = false;
  const loadFree = () => {
    if (asked) return;
    asked = true;
    get("free", "free.json", f => new Map(f.rows.map(([t, was, freed, p]) => [t, { t, was, freed, p }])));
  };
  const load = () => {
    get("watch", "watchlist.json", w => ({ rows: [], taken_since: [], unicorns: [], ...w }));
    get("data", "data.json", prepare);
    get("duel", "duel.json", d => d);
    /* this file is optional: without it the page has no "What was tried" */
    if ($("inline-experiments") || !$("inline-data")) read("experiments", "experiments.json").then(x => emit("tried", x)).catch(() => {});
  };

  return { OPEN, $, q, qa, esc, fmt, clamp, pct, pct1, isNum, day, decimal, title, noDot, on, whenNear, drawAll, owners, exchangesIn, load, loadFree };
})();
