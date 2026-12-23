/* First screen: the panel that shows the lives of one ticker, the four figures, and the tape. */
(() => {
  const { $, q, esc, fmt, day, decimal, title, owners } = TA;
  const input = $("ask-in"), codeBox = q(".lv-t"), line = q(".lv-n"), lanes = q("#live .lanes");
  const DEMO = ["S", "FB", "GM", "META", "SNAP", "TWTR", "NET"], EVERY = 5200, MOST = 5;
  let archive = null, turn = 0, shown = "";

  q(".ask").addEventListener("submit", e => { e.preventDefault(); TA.openTicker(input.value.trim() || shown || "S") });

  function show(t) {
    if (t === shown) return;
    shown = t;
    const ps = archive.byTicker.get(t) || [], groups = TA.byOwner(ps), n = groups.length, live = ps.some(p => !p.rawTo);
    TA.flaps(codeBox, t);
    codeBox.classList.toggle("free", !live);
    fit();
    line.innerHTML = !n ? `No NYSE or NASDAQ stock used <b>${esc(t)}</b> in the archive.`
      : `${n === 1 ? "One company has" : `${n} companies have`} used the ticker <b>${esc(t)}</b>.${n > 1 ? " Each one is a different stock." : ""}`;
    const b = decimal(archive.until), first = n ? Math.min(...ps.map(p => decimal(p.from))) : 1980, a = Math.floor(Math.min(first, 2010) / 5) * 5;
    lanes.innerHTML = n ? TA.lanes(groups.slice(-MOST), a, b) + `<div class="axis" aria-hidden="true">${TA.years(a, b, b - a > 35 ? 10 : 5)}</div>` : "";
  }
  /* the flaps take the room there is. Each one has the width of its letter, because M and W are wider */
  const ruler = document.createElement("canvas").getContext("2d"), GAP = 5, SIDES = .16, NARROW = .64;
  function fit() {
    const wide = innerWidth > 1180, room = q(".lv").clientWidth * (wide ? .42 : 1), flaps = [...codeBox.children];
    if (!flaps.length) return;
    const css = getComputedStyle(codeBox);
    ruler.font = `600 100px ${css.fontFamily}`; ruler.fontStretch = "condensed";
    const ems = flaps.map(f => Math.max(NARROW, ruler.measureText(f.dataset.c).width / 100 + SIDES));
    flaps.forEach((f, i) => { f.style.width = ems[i].toFixed(3) + "em" });
    codeBox.style.setProperty("--fs", Math.min(wide ? 290 : 118, (room - GAP * (flaps.length - 1)) / ems.reduce((a, b) => a + b)).toFixed(1) + "px");
  }

  input.addEventListener("input", () => {
    if (!archive) return;
    const t = input.value.trim().toUpperCase();
    /* a company name shows its ticker */
    if (t) show(archive.byTicker.has(t) ? t : TA.byName(t)[0]?.ticker || t.slice(0, 8));
  });

  TA.on("data", a => {
    archive = a;
    const { stocks, byTicker, until } = a, all = [...stocks.values()];

    const demo = DEMO.filter(t => owners(byTicker.get(t) || []) > 1);
    show(input.value.trim().toUpperCase() || demo[0] || "S");
    /* another example from time to time, until the visitor types */
    setInterval(() => {
      if (TA.still() || document.hidden || scrollY > innerHeight || input.value || $("live").matches(":hover") || !demo.length) return;
      show(demo[++turn % demo.length]);
    }, EVERY);
    addEventListener("resize", fit);

    const live = all.filter(s => s.active).length;
    TA.set($("f-now"), fmt(live));
    $("f-now-l").textContent = `stocks listed on ${day(until)}`;
    TA.set($("f-gone"), fmt(all.length - live));
    TA.set($("f-reused"), fmt([...byTicker.values()].filter(ps => owners(ps) > 1).length));

    /* tape: every owner of a few famous codes, then the last stocks to leave */
    const gone = all.filter(s => !s.active && s.to < TA.OPEN).sort((x, y) => x.to < y.to ? 1 : -1).slice(0, 24);
    const items = [...DEMO.flatMap(t => byTicker.get(t) || []).map(p => ({ t: p.ticker, name: p.name, from: p.from, to: p.rawTo })), ...gone.map(s => ({ t: s.ticker, name: s.name, to: s.to, day: true }))];
    const row = items.map(p => `<span data-t="${esc(p.t)}" class="${p.to ? "x" : ""}"><b>${esc(p.t)}</b>${esc(title(p.name))}, ${p.to ? "until " + (p.day ? day(p.to) : p.to.slice(0, 4)) : "since " + p.from.slice(0, 4)}</span>`).join("");
    /* written twice so that the loop has no gap */
    q(".tape>div").innerHTML = row + `<span class="twice">${row}</span>`;
  });
  q(".tape").addEventListener("click", e => { const s = e.target.closest("[data-t]"); if (s) TA.openTicker(s.dataset.t) });

  TA.on("watch", w => {
    if (TA.isNum(w.n_free)) TA.set($("f-free"), fmt(w.n_free));
    if (w.rows[0]) $("menu-next").textContent = `Free tickers likely to be taken: ${w.rows[0].t} is first`;
  });
})();
