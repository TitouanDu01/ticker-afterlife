/* Check your data: pasted lines or a file, with a ticker and a date on each row, or one column per ticker.
   js/check-read.js finds the columns and reads the cells. This file says who held each ticker, and shows it. */
(() => {
  const { $, esc, fmt, day, title, noDot, sheet: S } = TA;
  const MAX_ROWS = 500000, MAX_BYTES = 80e6, FIRST = 25, MORE = 100, SLICE = 24, FEW_STOCKS = "1985";
  const box = $("chk"), sum = $("chk-sum"), said = $("chk-said"), picks = $("chk-picks"), table = $("chk-table");
  /* from the worst to the best: the order of the rows on the page */
  const STATES = {
    unread: ["not read", "bad", "the ticker or the date is missing, or cannot be understood"],
    bad: ["not listed", "bad", "no NYSE or NASDAQ stock in our data had this ticker that day"],
    out: ["no data", "warn", "the date is outside our data"],
    warn: ["to check", "warn", "right company, but its ticker changed, went to another stock later, or the stock is gone"],
    ok: ["ok", "ok", "nothing to worry about"],
  };
  const ENDED = {
    ticker_change: "its ticker changed and the sources do not say to what", delisted: "delisted", delisted_voluntary: "the company chose to leave", moved_to_otc: "it went over the counter",
    moved_to_other_exchange: "it went to an exchange we do not cover", deregistered: "it ended its registration with the SEC", new_sec_number: "the company got a new SEC number", listing_gap_same_ticker: "the sources lose it for a while",
  };
  let archive = null, wait = "Loading the archive.", dotless = new Map(), run = 0;
  let given = null, found = null, shown = FIRST;   // given: what the visitor gave, found: the answers

  /* let the page breathe: long files are read in slices. false when another check has started */
  const wire = new MessageChannel(), queue = [];
  wire.port1.onmessage = () => queue.shift()?.();
  let since = 0;
  const breathe = async me => {
    if (performance.now() - since > SLICE) { await new Promise(go => { queue.push(go); wire.port2.postMessage(0) }); since = performance.now() }
    return me === run;
  };
  /* the order of the day and the month on the computer of the visitor, used when the dates do not tell */
  const DAY_FIRST = new Date(Date.UTC(2015, 11, 25, 12)).toLocaleDateString().startsWith("25");
  const known = t => archive.byTicker.has(t);
  const today = () => new Date().toISOString().slice(0, 10);
  const nameOf = p => title(p.name);
  const plural = (n, one, many = one + "s") => `${fmt(n)} ${n === 1 ? one : many}`;
  const list = a => a.length < 2 ? a.join("") : `${a.slice(0, -1).join(", ")} and ${a[a.length - 1]}`;

  /* ---------- who held this ticker that day ---------- */
  const NA = "NA can also mean a missing value in R. Check that you mean the ticker NA.";
  const holder = (t, d) => (archive.byTicker.get(t) || []).find(p => p.from <= d && p.to >= d);

  function judge(t, d) {
    const row = { t, d, name: "", taid: "", note: "" };
    if (d > archive.until) return { ...row, state: "out", note: d > today() ? "This date is in the future. Check the year." : `After the last day of our data (${day(archive.until)}).` };
    if (d < archive.first) return { ...row, state: "out", note: `Before the first day of our data (${day(archive.first)}).` };
    /* the sources write class B shares as BRK.B or BRKB: try the other way before saying no */
    const p = holder(t, d), other = p ? null : [t.replace(".", ""), dotless.get(t)].find(x => x && x !== t && holder(x, d));
    if (p) return held(row, p);
    if (other) { const r = held({ ...row, t: other }, holder(other, d)); return archive.byTicker.get(t)?.some(o => o.taid !== r.taid) ? { ...r, state: "warn", note: `Nobody had ${t} that day, but ${other} was listed. Check that you mean ${other}. ${r.note}`.trim() } : r }
    return { ...row, state: "bad", note: (t === "NA" ? NA + " " : "") + nobody(t, d) };
  }

  function held(row, p) {
    const s = archive.stocks.get(p.taid), notes = [], later = [...new Set(archive.byTicker.get(p.ticker).filter(o => o.taid !== p.taid && o.from > row.d).map(nameOf))];
    if (later.length) notes.push(`${p.ticker} was later used by ${noDot(list(later.slice(0, 2)))}. A search by ticker can return the wrong company.`);
    if (p.next && p.next !== p.ticker) notes.push(`This stock later traded as ${p.next}. Match your files on the TAID, not the ticker.`);
    if (!s.active) notes.push(`No longer listed (${s.ended === "ended_reason_unknown" ? `last seen ${day(s.to)}, reason unknown` : `last day ${day(s.to)}, ${ENDED[s.ended] || s.ended.replace(/_/g, " ")}`}).`);
    if (row.t === "NA") notes.unshift(NA);
    return { ...row, state: notes.length ? "warn" : "ok", name: p.name, taid: p.taid, note: notes.join(" ") };
  }

  /* no holder that day: say who had it before and after */
  function nobody(t, d) {
    const all = archive.byTicker.get(t) || [], before = all.filter(p => p.to < d).pop(), after = all.find(p => p.from > d);
    const thin = d < FEW_STOCKS ? ` Our data has few stocks before ${FEW_STOCKS}, so it may only be missing here.` : "", name = new Date(d).getUTCDay(), week = name % 6 ? "" : ` This day is a ${name ? "Saturday" : "Sunday"}: the market was closed.`;
    if (!all.length) return `No NYSE or NASDAQ stock ever used this ticker in our data. It may be a fund, a preferred share, a stock traded elsewhere, or a typing error.${thin}`;
    if (before && after && before.taid === after.taid) return `Our data loses ${nameOf(before)} between ${day(before.to)} and ${day(after.from)}. It had this ticker before and after. Check this day in another source.${week}`;
    const had = before ? ` ${nameOf(before)} ${before.ended === "ended_reason_unknown" && !before.next ? "was last seen with it on" : "had it until"} ${day(before.to)}${before.next && before.next !== t ? `, then traded as ${before.next}` : ""}.` : "";
    const gets = !after ? "" : before ? ` ${nameOf(after)} took it on ${day(after.from)}.` : ` The first holder we know is ${nameOf(after)}, from ${day(after.from)}.`;
    return `Nobody on NYSE or NASDAQ had it that day.${had}${gets} A fund or a stock traded elsewhere may have used it.${week}${thin}`;
  }

  const WHY = {
    none: "No ticker on this row.", bad: "This is not a ticker. Write only the ticker, for example GE.",
    abroad: "This ticker is on an exchange outside the US. Our data has only NYSE and NASDAQ.",
    bloomberg: "This is a Bloomberg number for a stock that is gone. Write the ticker it had that day.",
  };
  function badDate(raw, read, order) {
    if (S.missing(raw)) return "No date on this row.";
    if (read?.kind === "year") return "This is only a year. Write the full date, for example 2015-03-02.";
    if (read?.kind === "slash") return `This date does not exist with the ${order === "D" ? "day" : "month"} first. Write it as YYYY-MM-DD.`;
    return read ? "This date does not exist." : "This is not a date we can read. Write it as YYYY-MM-DD, for example 2015-03-02.";
  }

  /* ---------- the whole table ---------- */
  /* cut the text into rows, once. lines[i] is the row number a spreadsheet shows */
  async function cut(me) {
    const text = S.tidy(given.text), { sep, skip } = S.separator(text, known), rows = [], lines = [];
    let n = skip ? 1 : 0;
    for (const r of S.records(skip ? text.slice(skip) : text, sep)) {
      n++;
      if (!r.some(Boolean)) continue;
      if (rows.length > MAX_ROWS) { given.more = true; break }
      rows.push(r); lines.push(n);
      if (!(n & 127) && !await breathe(me)) return false;
    }
    Object.assign(given, { sep, rows, lines, text: "" });
    return true;
  }

  function problem(p) {
    const names = p.names?.filter(Boolean).map(n => n.slice(0, 30)), among = names?.length ? ` The columns are: ${names.slice(0, 8).join(", ")}${names.length > 8 ? " and others" : ""}.` : "", has = n => p.names?.some(x => n.test(x));
    if (p.date < 0 && p.tick < 0) return `No tickers and no dates were found.${among} Write one ticker and one date on each line, for example GE, 2015-03-02.`;
    if (p.date < 0) return `No dates were found.${among} ${has(/^(year|annee|année)$/i) && has(/^(month|mois)$/i) ? "The date is cut into several columns: join them into one, written as 2015-03-02." : "Add a date to each line, for example GE, 2015-03-02."}`;
    return `Dates were found, but no column with tickers.${among} Add a column named ticker with the ticker of each row (GE, not General Electric), or use one column per ticker with the ticker as its name.`;
  }

  async function check(forced = {}) {
    const me = ++run;
    since = performance.now();
    if (!archive) { sum.textContent = wait; return }
    if (given.name) sum.textContent = `Checking ${given.name}.`;
    if (given.problem) return fail(`${given.name} ${given.problem}`);
    if (!given.rows && !await cut(me)) return;
    if (!given.rows.length) return fail(given.name ? `${given.name} is empty.` : "Write lines like GE, 2015-03-02 and press Check the lines.");
    const p = S.plan(given.rows, known, forced);
    if (p.kind === "long" && (p.date < 0 || p.tick < 0)) return fail(given.name || given.rows.length > 1 ? `${given.name ? given.name + ": " : ""}${problem(p)}` : problem(p), p);
    if (given.rows.length === p.head + 1) return fail(`${given.name ? given.name + " has" : "There are"} column names but no rows under them.`);
    const cells = p.kind === "rows" ? p.days.map(([, c]) => c) : await different(me, p);
    if (!cells) return;
    const order = S.dateOrder(cells, DAY_FIRST || given.sep === ";" || p.names?.some(n => /^(jour|séance|seance|titre|valeur|date de)/i.test(n)));
    if (order && forced.order) order.order = forced.order;
    const out = await (p.kind === "long" ? eachRow : eachColumn)(me, p, order?.order);
    if (!out) return;
    if (order && !order.sure && !forced.order) out.swap = await changed(me, p, order.order, out);
    if (me !== run) return;
    found = { ...out, plan: p, order, forced };
    shown = FIRST;
    write();
  }

  async function different(me, p) {
    const seen = new Set();
    for (let i = p.head + 1; i < given.rows.length; i++) { seen.add(given.rows[i][p.date] || ""); if (!(i & 255) && !await breathe(me)) return null }
    return seen;
  }

  /* one ticker and one date on each row */
  async function eachRow(me, p, order) {
    const dates = new Map(), ticks = new Map(), answers = new Map(), groups = new Map(), result = [], kinds = {};
    let same = 0, cleaned = null, asWritten = 0;
    for (let i = p.head + 1; i < given.rows.length; i++) {
      if (!(i & 255) && !await breathe(me)) return null;
      const r = given.rows[i], wrote = r[p.tick] || "", raw = r[p.date] || "";
      if (!dates.has(raw)) dates.set(raw, S.readDate(raw, order));
      if (!ticks.has(wrote)) ticks.set(wrote, S.readTicker(wrote, known));
      const read = dates.get(raw), { t, why } = ticks.get(wrote), d = read?.iso || "", key = `${t || wrote}|${d || raw}`;
      if (d) kinds[read.kind] ??= raw;
      let a = answers.get(key);
      if (a) { if (t && d) same++ }
      else {
        const notes = [t ? "" : WHY[why], d ? "" : badDate(raw, read, order)].filter(Boolean);
        a = notes.length ? { t: t || wrote.slice(0, 24), d: d || raw.slice(0, 24), name: "", taid: "", state: "unread", note: notes.join(" "), read: !!t } : judge(t, d);
        answers.set(key, a);
      }
      if (t && a.t !== wrote.toUpperCase()) { cleaned ??= [wrote, a.t]; asWritten++ }
      result.push(a);
      add(groups, a, given.lines[i]);
    }
    return { result, groups: sorted(groups), n: result.length, same, kinds, cleaned, asWritten, count: tally(result) };
  }

  const tally = rows => { const n = {}; for (const r of rows) n[r.state] = (n[r.state] || 0) + 1; return n };
  /* rows with the same ticker and the same answer make one line of the table */
  function add(groups, a, line) {
    const key = `${a.t}|${a.state}|${a.taid}|${a.note}`, g = groups.get(key);
    if (!g) { groups.set(key, { ...a, to: a.d, n: 1, line, last: line }); return }
    g.n++; g.last = line;
    if (a.state === "unread") return;
    if (a.d < g.d) g.d = a.d; else if (a.d > g.to) g.to = a.d;
  }
  const RANK = Object.keys(STATES);
  const sorted = groups => [...groups.values()].sort((a, b) => RANK.indexOf(a.state) - RANK.indexOf(b.state) || a.line - b.line);

  /* one column per ticker, or one row per ticker and one column per date: who held each ticker over its dates */
  async function eachColumn(me, p, order) {
    const segments = [], all = new Set(), worst = {}, kinds = {}, turned = p.kind === "rows", empty = [];
    let badDates = 0;
    const read = c => { const d = S.readDate(c || "", order); if (d?.iso) kinds[d.kind] ??= c; return d?.iso || "" };
    const days = turned ? p.days.map(([i, c]) => [i, read(c)]).filter(([, d]) => d) : [];
    const down = turned ? [] : given.rows.slice(p.head + 1).map(r => [r, read(r[p.date])]).filter(([, d]) => d || void badDates++);
    const work = turned ? given.rows.slice(p.head + 1).map((r, i) => [r[p.tick] || "", r, given.lines[i + p.head + 1]]) : [...p.series].map(([t, cols]) => [t, cols, cols[0] + 1]);
    for (const [wrote, x, line] of work) {
      const { t, why } = S.readTicker(wrote, known), dates = [];
      if (!t) { segments.push({ t: wrote.slice(0, 24), d: "", to: "", n: 0, name: "", taid: "", state: "unread", note: WHY[why], line }); worst[wrote] = "unread"; continue }
      if (turned) for (const [i, d] of days) { if (!S.missing(x[i] || "")) dates.push(d) }
      else for (let k = 0; k < down.length; k++) {
        const [r, d] = down[k];
        if (x.some(i => !S.missing(r[i] || ""))) dates.push(d);
        if (!(k & 1023) && !await breathe(me)) return null;
      }
      if (!await breathe(me)) return null;
      for (const d of dates) all.add(d);
      if (!dates.length) { empty.push(t); continue }
      const own = split(t, dates.sort(), line), owners = new Set(own.map(s => s.taid).filter(Boolean)).size;
      for (const s of own) segments.push(owners > 1 && s.taid ? { ...s, state: "warn", note: `This ${turned ? "row" : "column"} mixes ${owners} companies: keep only the dates of the one you want. ${s.note.replace(/\S+ was later used by .*? wrong company\. ?/, "")}`.trim() } : s);
      worst[t] = segments.slice(-own.length).map(s => s.state).sort((a, b) => RANK.indexOf(a) - RANK.indexOf(b))[0];
    }
    const span = [...all].sort();
    segments.sort((a, b) => RANK.indexOf(a.state) - RANK.indexOf(b.state) || a.line - b.line || (a.d < b.d ? -1 : 1));
    return { wide: true, groups: segments, n: Object.keys(worst).length, days: span.length, from: span[0], to: span[span.length - 1], badDates, empty, kinds, count: tally(Object.values(worst).map(state => ({ state }))) };
  }
  /* the dates of one ticker, cut where the holder changes */
  function split(t, dates, line) {
    const out = [];
    let g = null, seen = null;
    for (const d of dates) {
      const inside = d >= archive.first && d <= archive.until, p = inside ? holder(t, d) || holder(t.replace(".", ""), d) || dotless.has(t) && holder(dotless.get(t), d) : null, key = inside ? p?.taid || "" : d > archive.until ? "late" : "early";
      if (!g || key !== seen) { out.push(g = { from: d, to: d, n: 0, held: !!p }); seen = key }
      g.to = d; g.n++;
    }
    return out.map(g => {
      const a = judge(t, g.held ? g.to : g.from);
      return { ...a, note: g.n > 1 && !g.held ? a.note.replace(/that day/g, "on these dates").replace(/ This day is a .*? closed\./, "") : a.note, d: g.from, to: g.to, n: g.n, line };
    });
  }

  /* how many rows get another company if the day and the month change places */
  async function changed(me, p, order, out) {
    const again = await (p.kind === "long" ? eachRow : eachColumn)(me, p, order === "D" ? "M" : "D");
    if (!again) return 0;
    const key = g => `${g.t}|${g.taid}|${g.state}`;
    if (out.result) return out.result.filter((a, i) => key(a) !== key(again.result[i])).length;
    const other = new Set(again.groups.map(key));
    return out.groups.filter(g => !other.has(key(g))).length;
  }

  /* ---------- on the page ---------- */
  function fail(text, p) {
    found = null;
    sum.textContent = text;
    $("chk-key").innerHTML = said.innerHTML = table.tBodies[0].innerHTML = "";
    $("chk-out").hidden = true;
    choices(p && Math.max(...given.rows.slice(0, 50).map(r => r.length)) > 1 ? { plan: p, forced: {} } : null);
  }

  /* the columns that were read, and the order of the day and the month: the visitor can change them */
  function choices(f) {
    const p = f?.plan, columns = p && p.kind === "long" && (given.name || p.width > 2 || p.tick < 0 || p.date < 0), first = p && given.rows[p.head + 1] || [];
    const options = now => (now < 0 ? `<option value="-1" selected>choose a column</option>` : "") + Array.from({ length: Math.min(p.width, 200) }, (_, i) => `<option value="${i}"${i === now ? " selected" : ""}>${esc((p.names?.[i] || `column ${i + 1}`).slice(0, 40))}${first[i] ? ` (${esc(first[i].slice(0, 20))})` : ""}</option>`).join("");
    const o = f?.order?.example, show = order => S.readDate(o.c, order).iso;
    picks.innerHTML = (columns ? `<label>Ticker <select id="chk-tick">${options(p.tick)}</select></label><label>Date <select id="chk-date">${options(p.date)}</select></label>` : "")
      + (o ? `<label>${esc(o.c)} is <select id="chk-order">${["D", "M"].map(k => `<option value="${k}"${k === f.order.order ? " selected" : ""}>${day(show(k))} (${k === "D" ? "day" : "month"} first)</option>`).join("")}</select></label>` : "");
    picks.hidden = !picks.innerHTML;
  }

  const KINDS = {
    serial: "The dates are Excel day numbers", month: "These dates have no day, so the last day of the month was used", unix: "The dates are Unix times, read as days in UTC",
  };
  function facts({ plan: p, order, forced, ...f }) {
    const out = [], first = k => `${esc(f.kinds[k])} is ${day(S.readDate(f.kinds[k], order?.order).iso)}`;
    if (order?.example && !order.sure && !forced.order) out.push(`<b class="tag warn">Check the dates.</b> Nothing in your data says whether ${esc(order.example.c)} has the day or the month first. We read it with the ${order.order === "D" ? "day" : "month"} first${order.why ? `, because ${order.why}` : ""}. ${f.swap ? `The other way, ${plural(f.swap, "row")} would get another answer.` : "The other way gives the same companies."} You can change it below.`);
    else if (order?.why && !forced.order) out.push(`Dates were read with the ${order.order === "D" ? "day" : "month"} first: ${esc(order.why)}.`);
    const gone = new Set(f.groups.filter(g => g.note.includes("No longer listed")).map(g => g.taid)).size, mixed = [...holders(f.groups)].filter(([, names]) => names.size > 1);
    if (mixed.length) out.push(`${mixed.length === 1 ? "One ticker is" : `${fmt(mixed.length)} tickers are`} more than one company in your data: ${mixed.slice(0, 4).map(([t, names]) => `<b>${esc(t)}</b> (${esc(list([...names.values()].slice(0, 3)))})`).join(", ")}${mixed.length > 4 ? " and others" : ""}.`);
    if (gone) out.push(`${plural(gone, "stock is", "stocks are")} no longer listed. Keep ${gone === 1 ? "it" : "them"} in your data: leaving out the stocks that disappeared makes results look too good.`);
    for (const k in KINDS) if (f.kinds[k]) out.push(`${KINDS[k]}: ${first(k)}.`);
    if (f.cleaned) out.push(`${plural(f.asWritten, "row has", "rows have")} a ticker written in another way than in our data: ${esc(f.cleaned[0].slice(0, 40))} was read as ${esc(f.cleaned[1])}.`);
    if (f.same) out.push(`${plural(f.same, "row repeats", "rows repeat")} a ticker and a date already seen above.`);
    if (f.badDates) out.push(`${plural(f.badDates, "row has", "rows have")} no date that we can read and ${f.badDates === 1 ? "was" : "were"} left out.`);
    if (f.empty?.length) out.push(`No values for ${esc(list(f.empty.slice(0, 5)))}${f.empty.length > 5 ? " and others" : ""}.`);
    if (given.more) out.push(`Only the first ${fmt(MAX_ROWS)} rows were read. Cut the file into parts to check the rest.`);
    return out;
  }
  const holders = groups => { const m = new Map(); for (const g of groups) if (g.taid) { if (!m.has(g.t)) m.set(g.t, new Map()); m.get(g.t).set(g.taid, nameOf(g)) } return m };

  /* in a price table, a ticker counts once, with its worst dates */
  const WIDE = { bad: ["not listed on some dates", "on these dates, no NYSE or NASDAQ stock in our data had this ticker"], out: ["with dates outside our data", "some dates are before or after our data"], warn: ["to check", "the ticker changed company, or the stock changed ticker or is gone"] };
  const label = (f, k) => f.wide && WIDE[k]?.[0] || STATES[k][0], meaning = (f, k) => f.wide && WIDE[k]?.[1] || STATES[k][2];

  function sentence(f) {
    const parts = RANK.filter(k => f.count[k]), what = given.name || "Your data";
    const start = f.wide ? `${what} has ${plural(f.n, "ticker")} over ${plural(f.days, "date")}, from ${day(f.from)} to ${day(f.to)}` : given.name ? `${what} has ${plural(f.n, "row")}` : plural(f.n, "row");
    return parts.length === 1 && parts[0] === "ok" ? `${start}: all ok.` : `${start}: ${list(parts.map(k => `${fmt(f.count[k])} ${label(f, k)}`))}.`;
  }

  /* 2, or 2 to 9, or 2 to 40 (12 rows) */
  const where = g => found.wide ? plural(g.n, "date") : g.n === 1 ? fmt(g.line) : `${fmt(g.line)} to ${fmt(g.last)}${g.last - g.line + 1 === g.n ? "" : ` (${plural(g.n, "row")})`}`;
  const period = g => g.to && g.to !== g.d ? `${g.d} to ${g.to}` : g.d;

  function write() {
    sum.textContent = sentence(found);
    $("chk-key").innerHTML = RANK.filter(k => found.count[k]).map(k => `<li><b class="tag ${STATES[k][1]}">${fmt(found.count[k])} ${label(found, k)}</b> ${meaning(found, k)}</li>`).join("");
    said.innerHTML = facts(found).map(t => `<li>${t}</li>`).join("");
    choices(found);
    table.tHead.rows[0].cells[0].textContent = found.wide ? "Values" : "Row";
    $("chk-dl-say").textContent = found.wide ? "A CSV file with one row for each ticker and company, with its first and last date." : "A CSV file with your columns, then the answer for each row.";
    $("chk-xl").hidden = EXCEL_SEP === FILE_SEP();
    if (EXCEL_SEP !== FILE_SEP()) $("chk-dl-say").textContent += ` The file for Excel has ${EXCEL_SEP === ";" ? "semicolons" : "commas"} between the columns, as Excel wants on this computer.`;
    $("chk-out").hidden = false;
    rows();
  }
  function rows() {
    const g = found.groups;
    table.tBodies[0].innerHTML = g.slice(0, shown).map(r => {
      const [label, tag] = STATES[r.state];
      return `<tr><td data-l="${found.wide ? "Values" : "Row"}">${where(r)}</td><td class="t" data-l="Ticker">${esc(r.t)}</td><td data-l="Date">${esc(period(r))}</td><td data-l="Status"><span class="tag ${tag}">${label}</span></td><td class="who" data-l="Company">${esc(title(r.name))}</td><td data-l="TAID">${esc(r.taid)}</td><td class="note" data-l="To know">${esc(r.note)}</td></tr>`;
    }).join("");
    $("chk-more").hidden = g.length <= shown;
    $("chk-more").textContent = `Show ${fmt(Math.min(MORE, g.length - shown))} more`;
    $("chk-count").textContent = g.length > shown ? `The first ${fmt(shown)} of ${fmt(g.length)} lines, the ones to look at first. The download has every row.` : "";
  }

  /* ---------- the result as a file ---------- */
  /* the columns of the visitor, then ours. A second set of the same names gets a number */
  const FILE_SEP = () => given.sep === ";" ? ";" : ",";
  /* where 1.5 is written 1,5, a double click in Excel wants semicolons */
  const EXCEL_SEP = (1.5).toLocaleString().includes(",") ? ";" : ",";
  async function result(me, sep) {
    const out = [], parts = [], end = () => out.length ? [...parts, out.join("\r\n")] : parts, ours = ["ticker_read", "date_read", "status", "company", "taid", "what_to_know"];
    if (found.wide) {
      out.push(S.line(["ticker", "first_date", "last_date", "dates", "status", "company", "taid", "what_to_know"], sep));
      for (const g of [...found.groups].sort((a, b) => a.line - b.line || (a.d < b.d ? -1 : 1))) out.push(S.line([g.t, g.d, g.to, g.n, STATES[g.state][0], g.name, g.taid, g.note], sep));
      return end();
    }
    const { head, names } = found.plan, wide = given.width ??= given.rows.reduce((m, r) => Math.max(m, r.length), 0), taken = new Set((names || []).map(n => n.toLowerCase()));
    const fresh = n => { let k = `ta_${n}`; for (let i = 2; taken.has(k); i++) k = `ta_${n}_${i}`; return k };
    out.push(S.line([...Array.from({ length: wide }, (_, i) => names?.[i] || `column_${i + 1}`), ...ours.map(fresh)], sep));
    const pad = Array(wide).fill(""), tails = new Map();
    for (let i = head + 1; i < given.rows.length; i++) {
      const r = given.rows[i], a = found.result[i - head - 1];
      if (!tails.has(a)) tails.set(a, S.line([a.read === false ? "" : a.t, /^\d{4}-\d\d-\d\d$/.test(a.d) && a.d === S.readDate(a.d)?.iso ? a.d : "", STATES[a.state][0], a.name, a.taid, a.note], sep));
      out.push(`${S.line(r.length < wide ? [...r, ...pad.slice(r.length)] : r, sep)}${sep}${tails.get(a)}`);
      if (out.length > 2000) parts.push(out.splice(0).join("\r\n"));
      if (!(i & 255) && !await breathe(me)) return null;
    }
    return end();
  }
  async function download(sep, end) {
    since = performance.now();
    const parts = await result(run, sep);
    if (!parts) return;
    /* the mark in front tells Excel that the accents are in UTF-8 */
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob(["\uFEFF", ...parts.flatMap(p => [p, "\r\n"])], { type: "text/csv;charset=utf-8" }));
    a.download = `${given.name ? given.name.replace(/\.[^.]*$/, "") : "ticker_afterlife"}_checked${end}.csv`;
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  }

  /* ---------- a file, chosen or dropped ---------- */
  async function open(f) {
    if (!f) return;
    const me = ++run;
    sum.textContent = `Reading ${f.name}.`;
    box.value = "";
    box.placeholder = `The result below is for ${f.name}. Paste lines here to check something else.`;
    if (f.size > MAX_BYTES) { given = { name: f.name, problem: `is too big for this page (${fmt(Math.round(f.size / 1e6))} MB, the limit is ${MAX_BYTES / 1e6} MB). Keep only the ticker and the date columns, or cut it into parts.` }; return check() }
    let read;
    try { read = S.decode(new Uint8Array(await f.arrayBuffer())) }
    catch (e) { read = { problem: "could not be read. Close it in other programs and try again, or paste its lines." } }
    if (me !== run) return;
    given = { name: f.name, ...read };
    check();
  }
  $("chk-file").addEventListener("change", e => { open(e.target.files[0]); e.target.value = "" });
  for (const n of ["dragover", "dragleave", "drop"]) $("check").addEventListener(n, e => {
    if (![...(e.dataTransfer?.types || [])].includes("Files")) return;
    e.preventDefault();
    box.classList.toggle("over", n === "dragover");
    if (n === "drop") open(e.dataTransfer.files[0]);
  });
  picks.addEventListener("change", e => {
    const col = id => $(id) && +$(id).value >= 0 ? +$(id).value : undefined, next = { ...found?.forced, tick: col("chk-tick"), date: col("chk-date") };
    if (e.target.id === "chk-order") next.order = e.target.value;
    if (e.target.id === "chk-date") delete next.order;
    check(next);
  });
  $("chk-dl").addEventListener("click", () => download(FILE_SEP(), ""));
  $("chk-xl").addEventListener("click", () => download(EXCEL_SEP, "_excel"));
  $("chk-more").addEventListener("click", () => { shown += MORE; rows() });
  /* the box is emptied when a file is open: the button then checks this file again */
  const typed = () => { if (given?.name && !box.value.trim()) return check(found?.forced); box.placeholder = ""; given = { text: box.value }; return check() };
  $("chk-go").addEventListener("click", typed);
  $("chk-clear").addEventListener("click", () => { given = null; box.value = ""; typed(); box.focus() });
  TA.on("data", a => {
    archive = a;
    for (const t of a.byTicker.keys()) if (t.includes(".")) dotless.set(t.replace(".", ""), t);
    TA.whenNear($("check"), () => { if (given) { if (!found) check() } else typed() });
  });
  TA.on("fail", ({ what }) => { if (what === "data") sum.textContent = wait = "The archive could not be loaded. Reload the page to try again." });
})();
