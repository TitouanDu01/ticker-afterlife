/* Make a stock list: choose exchanges and dates, get the stocks, those that are gone included. */
(() => {
  const { $, esc, fmt, day, exchangesIn } = TA;
  const from = $("d-from"), to = $("d-to"), svg = $("chart"), table = $("preview"), COUNTS = ["stocks", "gone", "missed", "chg", "reuse", "rows"];
  let archive = null, current = [], years = [], wait = "Loading the archive.";

  /* a message when the dates cannot be used, "" when they are fine */
  function dateProblem() {
    const a = from.value, b = to.value, limits = `Choose dates between ${day(archive.first)} and ${day(archive.until)}.`;
    if (!a || !b) return "Fill in both dates.";
    if (a > b) return "The first date is after the second one.";
    if (b < archive.first || a > archive.until || a < archive.first || b > archive.until) return limits;
    return "";
  }

  /* was this period on one of the ticked exchanges between two dates? */
  function chosen(p, x, y) {
    const exchanges = [$("ex-nyse").checked && "NYSE", $("ex-nasdaq").checked && "NASDAQ"].filter(Boolean);
    return exchangesIn(p, x, y).some(e => exchanges.includes(e) || (e === "TXSE" && exchanges.length));
  }

  function selection(a, b) {
    const mode = $("mode").value, adr = $("cls-adr").checked;
    const fits = {
      any: () => true,
      start: s => s.from <= a && s.to >= a,
      whole: s => s.from <= a && s.to >= b,
      new: s => s.from >= a && s.from <= b,
      gone: s => !s.active && s.to >= a && s.to <= b,
    }[mode];
    const keep = new Map();
    for (const p of archive.periods) {
      if ((!adr && p.adr) || p.from > b || p.to < a || !fits(archive.stocks.get(p.taid))) continue;
      /* the exchange of those years, not the one of today: Walmart was on the NYSE until 2025 */
      if (!chosen(p, a, mode === "start" ? a : b)) continue;
      if (!keep.has(p.taid)) keep.set(p.taid, []);
      keep.get(p.taid).push(p);
    }
    /* "from start to end": also listed on one of these exchanges on the first day */
    if (mode === "whole") for (const [taid, ps] of keep) if (!ps.some(p => p.from <= a && p.to >= a && chosen(p, a, a))) keep.delete(taid);
    return keep;
  }

  function render() {
    if (!archive) return;
    const problem = dateProblem();
    $("d-err").textContent = problem;
    $("dl").disabled = $("copy").disabled = !!problem;
    $("dl-note").textContent = "";
    if (problem) {
      current = []; years = [];
      COUNTS.forEach(k => { TA.set($("c-" + k), "0") });
      table.tHead.innerHTML = ""; table.tBodies[0].innerHTML = `<tr><td>${esc(problem)}</td></tr>`;
      draw();
      return;
    }
    const a = from.value, b = to.value, stocks = [];
    let gone = 0, chg = 0, reuse = 0, missed = 0;
    for (const [taid, ps] of selection(a, b)) {
      const s = archive.stocks.get(taid), left = !s.active && s.to >= a && s.to <= b;
      if (left) gone++;
      if (!s.active) missed++;
      if (ps.some(p => p.ended === "ticker_change" && p.to >= a && p.to <= b)) chg++;
      if (ps.some(p => p.again)) reuse++;
      stocks.push({ s, ps, left });
    }
    const joined = (ps, k) => [...new Set(ps.map(p => p[k]))].join("|");
    current = $("unit").value === "stock"
      ? stocks.map(({ s, ps, left }) => ({ taid: s.taid, tickers: joined(ps, "ticker"), name: s.name, cik: s.cik, exchange: [...new Set(ps.flatMap(p => exchangesIn(p, a, b)))].join("|"), listed_from: s.from, listed_to: s.active ? "" : s.to, still_listed: s.active ? 1 : 0, ended: s.active ? "active" : s.ended, ended_in_window: left ? 1 : 0 }))
      : stocks.flatMap(({ ps }) => ps.map(p => ({ taid: p.taid, ticker: p.ticker, name: p.name, cik: p.cik, exchange: exchangesIn(p, a, b).join("|"), valid_from: p.from, valid_to: p.rawTo, ended: p.active ? "active" : p.ended, next_ticker_same_stock: p.next, ticker_holder_no: p.holder, ticker_taken_again_on: p.again })));
    const values = { stocks: stocks.length, gone, missed, chg, reuse, rows: current.length };
    COUNTS.forEach(k => { TA.set($("c-" + k), fmt(values[k])) });

    const cols = Object.keys(current[0] || {});
    table.tHead.innerHTML = `<tr>${cols.map(c => `<th>${esc(c)}</th>`).join("")}</tr>`;
    table.tBodies[0].innerHTML = current.slice(0, 10).map(r => `<tr>${cols.map(c => `<td class="${/^tickers?$/.test(c) ? "t" : ""}">${esc(r[c])}</td>`).join("")}</tr>`).join("") || "<tr><td>No stock matches. Widen the period or tick an exchange.</td></tr>";

    const y0 = +a.slice(0, 4), y1 = +b.slice(0, 4);
    years = Array.from({ length: y1 - y0 + 1 }, (_, i) => ({ y: y0 + i, live: 0, gone: 0 }));
    /* a stock counts in a year when it was on a ticked exchange that year */
    const all = new Map();
    if ($("mode").value === "start") for (const p of archive.periods) if (!all.has(p.taid)) all.set(p.taid, [p]); else all.get(p.taid).push(p);
    for (const { s, ps } of stocks) {
      const own = all.get(s.taid) || ps;
      for (const d of years) {
        const x = d.y === y0 ? a : `${d.y}-01-01`, z = d.y === y1 ? b : `${d.y}-12-31`;
        if (own.some(p => p.from <= z && p.to >= x && chosen(p, x, z))) d[s.active ? "live" : "gone"]++;
      }
    }
    draw();
    TA.redraw(svg);
  }

  function draw() {
    const W = svg.clientWidth, H = svg.clientHeight;
    if (!W || !years.length) { svg.innerHTML = ""; return }
    const m = { l: 52, r: 6, t: 10, b: 26 }, ih = H - m.t - m.b, slot = (W - m.l - m.r) / years.length;
    const max = Math.max(1, ...years.map(d => d.live + d.gone)), unit = 10 ** Math.floor(Math.log10(max));
    const tick = Math.max(1, max / unit > 5 ? unit * 2 : max / unit > 2 ? unit : unit / 2), Y = v => m.t + ih - ih * v / max;
    let g = "";
    for (let v = 0; v <= max; v += tick) g += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(v)}" y2="${Y(v)}" class="grid"/><text x="${m.l - 6}" y="${Y(v) + 4}" text-anchor="end">${fmt(v)}</text>`;
    const every = Math.ceil(years.length / (W < 520 ? 6 : 12)), w = Math.max(1, slot - 2);
    years.forEach((d, i) => {
      const x = m.l + i * slot + 1, total = d.live + d.gone;
      g += `<rect x="${x}" y="${Y(d.live)}" width="${w}" height="${Y(0) - Y(d.live)}" class="g"/><rect x="${x}" y="${Y(total)}" width="${w}" height="${Y(d.live) - Y(total)}" class="r"/>`;
      if (i % every === 0) g += `<text x="${x + w / 2}" y="${H - 6}" text-anchor="middle">${d.y}</text>`;
    });
    svg.innerHTML = g;
  }
  new ResizeObserver(draw).observe(svg);
  const stops = () => Math.max(1, years.length * svg.clientWidth / Math.max(1, svg.clientWidth - 58));   // one year per key press
  TA.cross(svg.parentElement, "Number of stocks listed each year.", (px, W) => {
    if (!years.length) return null;
    const slot = (W - 58) / years.length, i = Math.min(years.length - 1, Math.max(0, Math.floor((px - 52) / slot))), d = years[i];
    return { x: 52 + (i + .5) * slot, html: `<b>${d.y}</b> ${fmt(d.live + d.gone)} stocks<br>${fmt(d.live)} still listed today<br>${fmt(d.gone)} gone since` };
  }, stops);

  function csv() {
    const cols = Object.keys(current[0]), cell = v => { v = String(v ?? ""); return /[",\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v };
    return [cols, ...current.map(r => cols.map(c => r[c]))].map(r => r.map(cell).join(",")).join("\n") + "\n";
  }
  $("dl").addEventListener("click", () => {
    if (!archive) { $("dl-note").textContent = wait; return }
    if (!current.length) { $("dl-note").textContent = "The list is empty."; return }
    const name = `ticker_afterlife_${$("unit").value}_${from.value}_${to.value}.csv`, a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv()], { type: "text/csv" }));
    a.download = name;
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    $("dl-note").textContent = `Downloaded ${name}.`;
  });
  $("copy").addEventListener("click", async () => {
    if (!archive) { $("dl-note").textContent = wait; return }
    if (!current.length) { $("dl-note").textContent = "The list is empty."; return }
    try { await navigator.clipboard.writeText(csv()); $("dl-note").textContent = `Copied ${fmt(current.length)} rows.` }
    catch (e) { $("dl-note").textContent = "Your browser refused the copy. Use Download CSV." }
  });
  for (const id of ["ex-nyse", "ex-nasdaq", "cls-adr", "d-from", "d-to", "mode", "unit"]) $(id).addEventListener("change", render);
  $("presets").addEventListener("click", e => {
    const b = e.target.closest("button");
    if (!b || !archive) return;
    from.value = b.dataset.a; to.value = b.dataset.b || archive.until;
    render();
  });

  TA.on("data", a => {
    archive = a;
    from.min = to.min = a.first; from.max = to.max = a.until;
    if (!to.value) to.value = a.until;
    TA.whenNear($("build"), render);
  });
  TA.on("fail", ({ what }) => {
    if (what !== "data") return;
    wait = "The archive could not be loaded. Reload the page to try again.";
    $("dl-note").textContent = wait;
    COUNTS.forEach(k => { $("c-" + k).textContent = "n/a" });
  });
})();
