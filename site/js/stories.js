/* Why it matters: the ticker S through the years, its owners, "Pick a year", and other reused tickers. */
(() => {
  const { $, q, esc, fmt, clamp, decimal, title, day, owners } = TA;

  TA.on("data", archive => {
    const ps = archive.byTicker.get("S") || [];
    if (ps.length) { film(ps, archive.until); clips(ps) }
    pickYear(archive);
    TA.whenNear(q(".gal"), () => gallery(archive));
  });

  /* ---------- the ticker S: a slider that goes through its holders ---------- */
  function film(ps, until) {
    const box = $("story"), range = $("st-range"), who = $("st-who"), track = $("st-track");
    const a = decimal(ps[0].from), b = decimal(until), end = p => p.rawTo ? decimal(p.rawTo) : b;
    const at = y => (y - a) / (b - a) * 100;
    track.innerHTML = ps.map(p => `<i class="${p.rawTo ? "" : "live"}" style="left:${at(decimal(p.from))}%;width:${at(end(p)) - at(decimal(p.from))}%">${esc(title(p.name).split(/[\s,]/)[0])}</i>`).join("") + "<em></em>";
    $("st-ax").innerHTML = TA.years(a, b, innerWidth < 900 ? 10 : 5);
    let shown = null;
    const show = k => {
      const y = a + k * (b - a), year = Math.floor(y), p = ps.find(p => decimal(p.from) <= y && end(p) >= y), text = p ? title(p.name) : "Nobody";
      track.style.setProperty("--t", k.toFixed(4)); range.style.setProperty("--f", k.toFixed(4));
      range.setAttribute("aria-valuetext", `${year}: ${text}`);
      $("st-in").textContent = `In ${year}, the ticker S belongs to`;
      if (text === shown) return;
      shown = text;
      who.textContent = text;
      box.classList.toggle("free", !p);
      box.classList.remove("turn"); void box.offsetWidth; box.classList.add("turn");
    };
    let touched = false;
    range.addEventListener("input", () => { touched = true; show(range.value / 1000) });
    show(0);
    /* one run through the years when the panel is first seen */
    const io = new IntersectionObserver(es => {
      if (!es.some(e => e.isIntersecting)) return;
      io.disconnect();
      const t0 = performance.now();
      (function step(t) {
        if (touched) return;
        const k = TA.still() ? 1 : clamp((t - t0) / 9000, 0, 1);
        range.value = k * 1000; show(k);
        if (k < 1) requestAnimationFrame(step);
      })(t0);
    }, { threshold: .6 });
    io.observe(box);
  }

  /* "Gone on" when a source gives the end, "Last seen on" when none does */
  const ending = p => p.ended === "ended_reason_unknown" ? "Last seen on" : "Gone on";
  function clips(ps) {
    $("clips").innerHTML = ps.map(p => `<div class="cert"><div class="yr">${p.from.slice(0, 4)} to ${p.rawTo ? p.rawTo.slice(0, 4) : "today"}, ${esc(p.ex)}</div>
      <div class="co">${esc(title(p.name))}</div>
      <div class="meta">${p.free ? `Before that, S had been free for ${(p.free / 365.25).toFixed(1)} years.` : `The first source we have for S is from ${p.from.slice(0, 4)}. The company already used it then.`} TAID ${esc(p.taid)}.</div>
      ${p.rawTo ? `<div class="end gone">${ending(p)} ${day(p.rawTo)}</div>` : `<div class="end live">Listed since ${day(p.from)}</div>`}</div>`).join("");
  }

  /* ---------- pick a year ---------- */
  function pickYear({ periods, stocks, until }) {
    const range = $("pick-range"), first = +range.min, lastFull = +until.slice(0, 4) - 1;
    /* for each year, the stocks listed on 30 June and those of them that are gone today */
    const years = [];
    for (let y = first; y <= lastFull; y++) {
      const d = `${y}-06-30`, listed = new Set();
      for (const p of periods) if (p.from <= d && p.to >= d) listed.add(p.taid);
      let gone = 0;
      for (const id of listed) if (!stocks.get(id).active) gone++;
      years.push({ y, n: listed.size, gone });
    }
    range.max = lastFull;
    $("pick-min").textContent = first; $("pick-max").textContent = lastFull;
    const box = $("pick-dots");
    box.innerHTML = Array.from({ length: 100 }, (_, i) => `<i style="--n:${i % 10}"></i>`).join("");
    const dots = [...box.children];
    const show = () => {
      const { y, n, gone } = years[range.value - first], on = 100 - Math.round(gone / n * 100);
      dots.forEach((d, i) => d.classList.toggle("on", i < on));
      TA.roll($("pick-year"), y);
      $("pick-say").innerHTML = `Of the <b>${fmt(n)}</b> stocks listed in June ${y}, <b class="gone">${fmt(gone)}</b> are gone today. A test run on today's list would miss them.`;
      $("pick-note").hidden = y >= 1995;
      range.setAttribute("aria-valuetext", `${y}: of ${fmt(n)} stocks, ${fmt(gone)} are gone today`);
      range.style.setProperty("--f", (y - first) / (lastFull - first));
    };
    range.addEventListener("input", show);
    show();
  }

  /* ---------- other tickers ---------- */
  const GALLERY = ["FB", "SNAP", "GM", "TWTR", "RACE", "NET"];
  function gallery({ byTicker, until }) {
    const row = q(".gal .row2"), b = decimal(until);
    row.innerHTML = GALLERY.filter(t => owners(byTicker.get(t) || []) > 1).map(t =>
      `<button type="button" class="gc" data-t="${esc(t)}"><span class="gt">${esc(t)}</span><span class="lanes">${TA.lanes(TA.byOwner(byTicker.get(t)).slice(-4), 1980, b)}</span><span class="gl">Open its history</span></button>`).join("");
    row.addEventListener("click", e => { const c = e.target.closest(".gc"); if (c) TA.openTicker(c.dataset.t) });
  }
})();
