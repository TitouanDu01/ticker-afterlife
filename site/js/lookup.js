/* Look up a ticker: who held it, on a timeline and in a table.
   A link ending in #t=FB opens the page on FB. */
(() => {
  const { $, q, esc, pct, pct1, clamp, title, noDot, day, decimal, owners } = TA;
  const input = $("tk"), say = $("tk-say"), body = $("owners").tBodies[0];
  let archive = null, ranking = null, free = null, shown = [], current = "";
  let asked = "", failed = false;   // asked: a ticker typed before the archive was there

  /* the ticker as written, or with a dot for class shares: brk-b, BRK/B -> BRK.B */
  function normal(text) {
    const t = text.trim().toUpperCase();
    if (archive.byTicker.has(t)) return t;
    const dotted = t.replace(/[-/ ]/g, ".");
    return archive.byTicker.has(dotted) ? dotted : t;
  }

  /* what the ranking knows and the stock archive does not: funds, warrants, other exchanges */
  const firstWord = name => name.toUpperCase().replace(/[^A-Z0-9 ]/g, "").split(" ")[0];
  function outside(t, last, name = "") {
    if (!ranking) return "";
    const taken = ranking.taken_since.find(r => r.t === t), i = ranking.rows.findIndex(r => r.t === t), r = ranking.rows[i];
    if (taken) return `${last && firstWord(name) !== firstWord(taken.was) ? `Later held by ${noDot(title(taken.was))}. ` : ""}Taken on ${day(taken.on)} by ${noDot(title(taken.by))}.`;
    if (!r) return unranked(t, last, name);
    const place = `It is number ${i + 1} in the ranking of free tickers: ${pct(r.p3m)} in the next 3 months.`;
    if (last && r.freed <= last) return place;
    if (last && firstWord(name) === firstWord(r.was)) return `It went on trading outside the NYSE and NASDAQ until ${day(r.freed)}. ${place}`;
    return `${last ? "Later" : "Last"} held by ${noDot(title(r.was))} (${r.ex}) until ${day(r.freed)}. ${r.kind === "company" && /^(NYSE|NASDAQ)$/.test(r.ex) ? "This one is missing from the stock archive." : "This security is not in the stock archive: it is a fund or a warrant, or it was on another exchange."} ${place}`;
  }
  /* free, but too low in the ranking to be in the first 400 */
  function unranked(t, last, name) {
    const r = free?.get(t);
    if (!r) return "";
    const chance = `It is free. The model gives it ${pct1(r.p)} in the next 3 months.`;
    return last && (r.freed <= last || firstWord(name) === firstWord(r.was)) ? chance : `${last ? "Later" : "Last"} held by ${noDot(title(r.was))} until ${day(r.freed)}. ${chance}`;
  }

  function answer(t, ps) {
    if (!ps.length) return outside(t, "") || `No NYSE or NASDAQ stock used ${t} in the archive. It may belong to a fund or to a security on another exchange, or it was never used.`;
    const n = owners(ps), live = ps.find(p => !p.rawTo), last = ps.reduce((a, b) => b.to > a.to ? b : a);
    const past = `${t} has been used by ${n === 1 ? "1 stock" : n + " different stocks"}.`;
    if (live) return `${past} On ${day(archive.until)} it belongs to ${noDot(title(live.name))}.`;
    const name = noDot(title(last.name)), more = outside(t, last.rawTo, last.name);
    const nobody = `No NYSE or NASDAQ stock has it on ${day(archive.until)}${free ? ", but a fund or a security on another exchange may use it" : ""}.`;
    return `In the archive, ${t} was used by ${n === 1 ? `1 stock: ${name}` : `${n} different stocks, the last one ${name}`}, until ${day(last.rawTo)}. ${more || nobody}`;
  }

  function lookup(text) {
    if (!text.trim()) {
      current = ""; shown = []; $("tk-names").hidden = true;
      show();
      say.textContent = "Type a ticker first, for example S or FB.";
      input.focus();
      return;
    }
    if (!archive) {
      input.value = asked = text.trim().toUpperCase();
      if (!failed) say.textContent = `Loading the archive to look up ${asked}.`;
      return;
    }
    current = normal(text);
    input.value = current;
    shown = archive.byTicker.get(current) || [];
    /* a company name: the whole of it, or else its first word */
    const word = [current, current.split(" ")[0]].find(w => TA.byName(w).length), found = shown.length || !word ? [] : TA.byName(word);
    say.textContent = found.length && !outside(current, "") ? `No stock used ${current} as its ticker. ${found.length === 1 ? "This company has" : "These companies have"} ${word === current ? "it" : word} in the name:` : answer(current, shown);
    $("tk-names").hidden = !found.length;
    $("tk-names").innerHTML = found.map(p => `<button type="button" data-t="${esc(p.ticker)}">${esc(p.ticker)} <small>${esc(title(p.name))}</small></button>`).join("");
    show();
  }

  /* "NYSE, then NASDAQ from 2026-01-02" */
  const moves = p => p.path.map((m, i) => i && m.from ? `${m.ex} from ${m.from}` : m.ex).join(", then ");
  function show() {
    q(".tlkey").hidden = $("owners").hidden = !shown.length;
    body.innerHTML = shown.map(p => `<tr><td class="n" data-l="Owner no.">${p.holder}</td><td data-l="Company">${esc(p.name)}</td><td data-l="TAID">${esc(p.taid)}</td><td data-l="Exchange">${esc(moves(p))}</td><td class="n" data-l="From">${esc(p.from)}</td><td class="n" data-l="To">${p.rawTo ? esc(p.rawTo) : "still listed"}</td><td class="n" data-l="Free before">${p.free == null ? "" : (p.free / 365.25).toFixed(1) + " years"}</td></tr>`).join("");
    timeline();
    TA.redraw(q("#tl svg"));
  }

  /* one line per period, drawn at the real width of the page so that the labels stay readable */
  function timeline() {
    const box = $("tl"), W = box.clientWidth;
    if (!shown.length || !W) { box.innerHTML = ""; return }
    const narrow = W < 600, side = 18, rowH = narrow ? 46 : 36, H = shown.length * rowH + 28;
    const y0 = Math.min(...shown.map(p => +p.from.slice(0, 4))), end = decimal(archive.until), y1 = Math.ceil(end);
    const x = y => side + (W - 2 * side) * (y - y0) / Math.max(1, y1 - y0);
    const span = y1 - y0, step = span > 30 ? 10 : span > 12 ? 5 : 2;
    let g = "";
    for (let y = Math.ceil(y0 / step) * step; y <= y1; y += step)
      g += `<line x1="${x(y)}" x2="${x(y)}" y1="0" y2="${H - 22}" class="grid"/><text class="ax" x="${x(y)}" y="${H - 5}" text-anchor="middle">${y}</text>`;
    shown.forEach((p, i) => {
      const a = x(decimal(p.from)), b = Math.max(a + 3, x(p.rawTo ? decimal(p.rawTo) : end));
      const name = title(p.name).slice(0, 38), width = name.length * 7.6, top = i * rowH + (narrow ? 22 : 4), h = narrow ? 14 : 26;
      g += `<rect x="${a}" y="${top}" width="${b - a}" height="${h}" class="${p.rawTo ? "r" : "g"}" style="animation-delay:${i * 140}ms"><title>${esc(p.name)}: ${p.from} to ${p.rawTo || "today"}</title></rect>`;
      const inside = !narrow && width + 20 < b - a, right = b + 10 + width < W;
      const at = narrow ? [Math.min(a, Math.max(0, W - width)), "start"] : inside ? [a + 10, "start"] : right ? [b + 10, "start"] : [a - 10, "end"];
      g += `<text x="${at[0]}" y="${narrow ? top - 7 : top + 18}" text-anchor="${at[1]}"${inside ? ' class="in"' : ""}>${esc(name)}</text>`;
    });
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Who held ${esc(current)} over time. The table below gives the same dates.">${g}</svg>`;
  }
  /* read-out: the holder in the month under the pointer */
  const MONTH = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  TA.cross($("tl"), "Who held the ticker over time.", (px, W) => {
    if (!shown.length) return null;
    const side = 18, y0 = Math.min(...shown.map(p => +p.from.slice(0, 4))), end = decimal(archive.until), y1 = Math.ceil(end);
    const y = clamp(y0 + (px - side) / (W - 2 * side) * Math.max(1, y1 - y0), y0, end), p = shown.find(p => decimal(p.from) <= y && (!p.rawTo || decimal(p.rawTo) >= y));
    return { x: side + (y - y0) / Math.max(1, y1 - y0) * (W - 2 * side), html: `<b>${MONTH[Math.min(11, Math.floor(y % 1 * 12))]} ${Math.floor(y)}</b><br>${p ? esc(title(p.name)) : "Nobody on the NYSE or NASDAQ"}` };
  });
  let drawnAt = 0;
  new ResizeObserver(() => { const w = $("tl").clientWidth; if (w !== drawnAt) { drawnAt = w; timeline() } }).observe($("tl"));

  /* open a ticker from anywhere on the page */
  const link = t => "#t=" + encodeURIComponent(t);
  TA.openTicker = text => {
    lookup(text);
    const t = current || asked;
    TA.go("lookup", link(t));
  };
  const fromLink = () => { const m = location.hash.match(/^#t=(.+)$/); try { return m && decodeURIComponent(m[1]) } catch (e) { return null } };
  /* back and forward: the browser finds the place in the page, only the ticker has to change */
  addEventListener("popstate", () => { const t = fromLink(); if (t) history.state?.ours ? lookup(t) : TA.openTicker(t) });

  $("tk-form").addEventListener("submit", e => {
    e.preventDefault();
    lookup(input.value);
    if (current && input.value.trim()) TA.address(link(current));
  });
  $("quick").addEventListener("click", e => {
    const b = e.target.closest("button");
    if (!b) return;
    lookup(b.textContent);
    if (current) TA.address(link(current));
  });
  $("tk-names").addEventListener("click", e => { const b = e.target.closest("button"); if (b) TA.openTicker(b.dataset.t) });
  $("tk-link").addEventListener("click", async e => {
    const b = e.currentTarget;
    if (archive && (!input.value.trim() || normal(input.value) !== current)) lookup(input.value);
    if (!current) return;
    const url = location.href.split("#")[0] + link(current);
    try { await navigator.clipboard.writeText(url); b.textContent = "Link copied" }
    catch (err) { TA.address(link(current)); b.textContent = "Link is in the address bar" }
    setTimeout(() => { b.textContent = "Copy link" }, 2500);
  });

  /* the ranking and the free tickers arrive later and complete the answer */
  const again = () => { if (archive && current && $("tk-names").hidden) say.textContent = answer(current, shown) };
  TA.on("watch", w => { ranking = w; again() });
  TA.on("free", f => { free = f; again() });
  TA.on("fail", ({ what }) => { if (what === "data") failed = true });   // archive.js writes the message
  TA.on("data", a => {
    archive = a;
    TA.whenNear($("lookup"), TA.loadFree);
    const t = asked || fromLink();
    if (!t) { TA.whenNear($("lookup"), () => { if (!current) lookup(input.value) }); return }
    lookup(t);
    const jump = () => { TA.drawAll(); $("lookup").scrollIntoView({ behavior: "auto" }) };
    setTimeout(jump);
    document.fonts?.ready.then(jump);
  });
})();
