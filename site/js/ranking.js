/* Who's next: the board of the first free tickers, the ranking, the tickers taken since, the unicorns. */
(() => {
  const { $, q, qa, esc, fmt, clamp, pct, pct1, isNum, day, title, noDot } = TA;
  const FIRST = innerWidth < 900 ? 5 : 10, STEP = 25, WALL = 75, SHORT = innerWidth < 900 ? 5 : 8;   // rows shown before "Show more"
  const LIKELY = .05;   // from this chance on, a company about to list is shown in the table
  let W = null, shown = 0, full = 0;

  const money = v => v >= 1e9 ? "$" + (v / 1e9).toFixed(1) + " bn" : v >= 1e6 ? "$" + Math.round(v / 1e6) + " m" : v > 0 ? "$" + Math.round(v / 1e3) + " k" : "amount not given";
  const WHY = {
    delisted: "delisted", deletion: "removed from the exchange", delisting_exchange: "delisted by the exchange", delisted_voluntary: "the company left the exchange",
    ticker_change: "changed ticker", deregistered: "deregistered", deregistration: "ended its SEC registration", unknown: "reason unknown", ended_reason_unknown: "reason unknown",
  };
  const why = k => WHY[k] || String(k || "reason unknown").replace(/_/g, " ");
  const KIND = { fund: "fund", spac: "SPAC", company: "company", other: "other security" };

  /* ---------- texts that depend on the file ---------- */
  const readsLists = ({ set = "", families = [] } = {}) => {
    /* the final model has no list in its name: its groups of variables say what it reads */
    if (families.some(f => /about to list/i.test(f.label))) return `The score uses ${families.some(f => /private compan/i.test(f.label)) ? "all these names, and most of all" : "the names of"} the companies that filed a first public report in the last year and are not listed yet. When one of them has at least a 5% chance of picking the ticker, it is the one shown.`;
    if (/^final/i.test(set)) return families.some(f => /private compan/i.test(f.label)) ? "The score uses how well such names fit." : "These companies are shown for information and do not change the score.";
    const uni = /unicorn/i.test(set), formD = /form.?d|private/i.test(set);
    if (uni && formD) return "The score uses both lists.";
    if (uni) return "The score uses the unicorn list. The Form D companies are shown for information and do not change it.";
    if (formD) return "The score uses the Form D companies. The unicorns are shown for information and do not change it.";
    return "These companies are shown for information and do not change the score.";
  };
  function texts(until) {
    const top = W.rows[0], base = W.base_rate_3m;
    if (isNum(W.n_free)) $("w-free").textContent = `${fmt(W.n_free)} tickers given up since 2004`;
    $("w-read").textContent = `${top.t}, at the top, has ${pct(top.p3m)}: the model expects about ${Math.max(1, Math.round(top.p3m * 100))} in 100 such tickers to be taken within three months.` + (isNum(base) ? ` For an average free ticker it is ${pct1(base)}.` : "");
    $("w-private").textContent = W.model ? readsLists(W.model) : "";
    const last = W.data_until || until;
    $("w-meta").textContent = [last && `Listings up to ${day(last)}.`, W.frozen && `Model trained on data up to ${day(W.frozen)}.`, W.unicorns_snapshot && `Unicorn list of ${day(W.unicorns_snapshot)}.`, W.form_d_until && `Form D up to ${day(W.form_d_until)}.`].filter(Boolean).join(" ");
    $("wallcap").textContent = `${last ? `Free on ${day(last)}.` : "Free tickers."} More light means more likely to be taken within three months. Click one to see who had it.`;
    $("nm-until").textContent = W.frozen ? ` (${day(W.frozen)})` : "";
    const late = last ? Math.floor((Date.now() - Date.parse(last)) / 864e5) : 0;
    $("w-old").hidden = late <= 7;
    if (late > 7) $("w-old").textContent = `The history stops on ${day(last)}, ${late} days ago. Some of these tickers may have been taken since.`;
  }

  /* ---------- ranking ---------- */
  /* companies that filed a first public report in the last year and are not listed yet, the likeliest first */
  const coming = r => (Array.isArray(r.coming) ? r.coming : []).filter(c => c?.name && isNum(c.p)).sort((a, b) => b.p - a.p);
  function fit(r) {
    const c = coming(r)[0], u = (r.unicorns || [])[0], f = (r.private || [])[0];
    const label = '<span class="lb">Name fits: </span>';
    if (c?.p >= LIKELY) return `${label}${esc(title(c.name))}<small>about to list, ${pct(c.p)} that it picks this ticker</small>`;
    if (u) return `${label}${esc(u.name)}<small>unicorn, $${u.val} bn</small>`;
    if (f) return `${label}${esc(f.name)}<small>Form D, ${money(f.sold)} raised</small>`;
    if (c) return `${label}${esc(title(c.name))}<small>about to list, ${pct(c.p)} that it picks this ticker</small>`;
    return `<span class="nofit">${label}<small>none</small></span>`;
  }
  /* bars on a log scale: x2 and /2 have the same length. The strongest reason of the file fills its half,
     and at least x4 is needed to fill it. Factors too close to 1 are left out. */
  const power = x => Math.abs(Math.log(x.times));
  const telling = r => (r.reasons || []).filter(x => x.times > 0 && power(x) >= .05);
  function reasons(r) {
    const list = telling(r).slice(0, 4);
    if (!list.length) return "";
    return `<h4>Why this score</h4><p class="small">Compared with an average free ticker. Only the strongest reasons are shown.</p><p class="rs-key" aria-hidden="true"><span>lowers the odds</span><span>raises the odds</span></p><ul class="rs">` + list.map(x => {
      const up = x.times >= 1, size = clamp(power(x) / full, .02, 1) * 50, factor = (up ? x.times : 1 / x.times).toFixed(1);
      return `<li><span class="rs-l">${esc(x.label)}</span><span class="rs-b" aria-hidden="true"><i class="${up ? "up" : "down"}" style="width:${size.toFixed(1)}%"></i></span><span class="rs-v"><span aria-hidden="true">${up ? "×" : "÷"} ${factor}</span><span class="sr">${up ? "multiplies" : "divides"} the odds by ${factor}</span></span></li>`;
    }).join("") + `</ul>`;
  }
  function names(r) {
    const unicorns = (r.unicorns || []).map(c => `<li><b>${esc(c.name)}</b><span class="small">$${c.val} bn, ${esc(c.how)}</span></li>`).join("");
    const firms = (r.private || []).map(c => `<li><b>${esc(c.name)}</b><span class="small">${money(c.sold)} raised, last filing ${esc(c.last)}</span></li>`).join("");
    const next = coming(r).map(c => `<li><b>${esc(title(c.name))}</b><span class="small">${pct(c.p)}${c.day ? `, first report on ${day(c.day)}` : ""}</span></li>`).join("");
    const soon = next && `<h4>Companies about to list whose name can give it</h4><p class="small">They filed a first public report in the last year and are not listed yet. The percentage is the model's chance that the company picks this ticker.</p><ul class="pcos">${next}</ul>`;
    if (!unicorns && !firms && soon) return soon;
    if (!unicorns && !firms) return "<h4>Private companies</h4><p class='small'>None on the lists fits this ticker.</p>";
    return soon + (unicorns ? `<h4>Unicorns whose name fits</h4><ul class="pcos">${unicorns}</ul>` : "") + (firms ? `<h4>Companies raising private money whose name fits</h4><ul class="pcos">${firms}</ul>` : "");
  }
  function row(r, i) {
    const kind = r.kind && r.kind !== "company" ? `, ${KIND[r.kind] || r.kind}` : "";
    return `<li><button type="button" class="bd" aria-expanded="false" aria-controls="more-${i}"><span class="tk">${esc(r.t)}</span><span class="pc" style="--w:${(r.p3m / W.rows[0].p3m * 100).toFixed(1)}%">${pct(r.p3m)}<small>chance</small></span>
      <span class="was"><span class="lb">Last held by </span>${esc(title(r.was))}<small>${esc(r.ex)}${esc(kind)}, freed ${esc(r.freed.slice(0, 4))}</small></span><span class="fl">${fit(r)}</span></button>
      <div class="more" id="more-${i}"><p>Model: <b>${pct(r.p3m)}</b> in the next 3 months.${isNum(W.base_rate_3m) ? ` An average free ticker: ${pct1(W.base_rate_3m)}.` : ""} Free since ${day(r.freed)} (${esc(why(r.why))}).</p>
      <div class="more2"><div>${reasons(r)}</div><div>${names(r)}<p><button type="button" class="btn alt" data-t="${esc(r.t)}">See who held ${esc(r.t)}</button></p></div></div></div></li>`;
  }
  function add(n) {
    const start = shown;
    shown = Math.min(W.rows.length, shown + n);
    $("board").insertAdjacentHTML("beforeend", W.rows.slice(start, shown).map((r, k) => row(r, start + k)).join(""));
    TA.settleWhenSeen(qa("#board .tk").slice(start));
    $("w-count").textContent = `${fmt(shown)} of ${fmt(W.rows.length)} shown${isNum(W.n_free) ? `, out of ${fmt(W.n_free)} free tickers` : ""}.`;
    $("w-more").hidden = shown >= W.rows.length;
  }
  $("w-more").addEventListener("click", () => {
    const from = shown;
    add(STEP);
    if ($("w-more").hidden) qa("#board button.bd")[from]?.focus({ preventScroll: true });
  });
  /* the button disappears with the click: the keyboard goes on from the first new line */
  const goOn = el => { if (el) { el.tabIndex = -1; el.focus({ preventScroll: true }) } };
  $("board").addEventListener("click", e => {
    const link = e.target.closest("[data-t]"), b = e.target.closest("button.bd");
    if (link) TA.openTicker(link.dataset.t);
    if (!b) return;
    const open = b.getAttribute("aria-expanded") !== "true";
    b.setAttribute("aria-expanded", open);
    $(b.getAttribute("aria-controls")).classList.toggle("open", open);
  });

  /* ---------- wall ---------- */
  /* for the mouse and touch only: the ranking below gives the same tickers to the keyboard and to screen readers */
  function wall() {
    const codes = W.rows.slice(0, WALL), box = q(".wall"), top = Math.sqrt(codes[0].p3m), low = Math.sqrt(codes[codes.length - 1].p3m);
    box.innerHTML = codes.map((r, i) => {
      const o = .06 + .94 * (Math.sqrt(r.p3m) - low) / Math.max(1e-9, top - low);
      return `<span style="--o:${o.toFixed(2)};--c:${o > .56 ? "#000" : "#FFF1D6"};--i:${i}" data-t="${esc(r.t)}">${esc(r.t)}<small>${pct1(r.p3m)}</small></span>`;
    }).join("");
    box.addEventListener("click", e => { const b = e.target.closest("[data-t]"); if (b) TA.openTicker(b.dataset.t) });
    /* the cells light up in the order of the ranking */
    if (TA.still()) return;
    box.classList.add("wait");
    const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); box.classList.replace("wait", "lit") } }, { threshold: .2 });
    io.observe(box);
  }

  /* ---------- taken since the last day of the training data: hits and misses ---------- */
  function taken() {
    const box = $("taken"), list = W.taken_since.slice().sort((a, b) => a.on < b.on ? 1 : -1);
    if (!W.frozen) return;
    box.hidden = false;
    const head = `<h3>Taken since ${day(W.frozen)}</h3>`;
    if (!list.length) { box.innerHTML = head + `<p>None of the free tickers has been taken in our data between ${day(W.frozen)}, the last day of the training data, and ${day(W.data_until) || "the last update"}.</p>`; return }
    const ranked = list.filter(r => isNum(r.rank) && r.n_free > 0), place = r => r.rank / r.n_free;
    const sorted = ranked.map(place).sort((a, b) => a - b), middle = sorted.length ? sorted[Math.floor((sorted.length - 1) / 2)] : null;
    const top = ranked.filter(r => r.rank <= 100).length;
    const line = r => `<tr><td class="t" data-l="Ticker">${esc(r.t)}</td><td class="n" data-l="Taken on">${esc(r.on)}</td><td data-l="By"><span>${esc(title(r.by))}${r.kind ? ` <span class="small">(${esc(KIND[r.kind] || r.kind)})</span>` : ""}</span></td><td data-l="Before">${esc(title(r.was))}</td><td class="n" data-l="Chance">${isNum(r.p3m) ? pct(r.p3m) : ""}</td><td class="n" data-l="Rank">${isNum(r.rank) ? `${fmt(r.rank)} of ${fmt(r.n_free)}` : ""}</td></tr>`;
    box.innerHTML = head + `<p>${list.length === 1 ? "1 ticker that was" : fmt(list.length) + " tickers that were"} free on ${day(W.frozen)} ${list.length === 1 ? "has" : "have"} been taken since. ${ranked.length ? `The model had ${fmt(top)} of them in its top 100.` : ""} ${middle != null && ranked.length > 1 ? `Half of them were in the top ${Math.max(1, Math.ceil(middle * 100))}% of the ranking; by chance it would be the top 50%.` : ""}</p>${W.fixed_on && list.some(r => r.on <= W.fixed_on) ? `<p>The model learned only from data up to ${day(W.frozen)}, but this version was finished on ${day(W.fixed_on)}. So the tickers taken before that day are a check, and only the next ones will be a real forecast.</p>` : ""}
      ${ranked.length ? `<div class="strip" role="img" aria-label="Place of each taken ticker in the ranking, from most likely to least likely">${ranked.map(r => `<i style="left:${(place(r) * 100).toFixed(2)}%" title="${esc(r.t)}: ${fmt(r.rank)} of ${fmt(r.n_free)}"></i>`).join("")}</div><p class="strip-k" aria-hidden="true"><span>most likely</span><span>least likely</span></p>` : ""}
      <div class="scroll"><table class="owners stack"><thead><tr><th>Ticker</th><th>Taken on</th><th>By</th><th>Before that</th><th>Chance given</th><th>Rank</th></tr></thead><tbody>${list.slice(0, SHORT).map(line).join("")}</tbody></table></div>
      ${list.length > SHORT ? `<div class="row"><button type="button" class="btn alt">Show all ${fmt(list.length)}</button></div>` : ""}`;
    q(".btn", box)?.addEventListener("click", e => {
      q("tbody", box).insertAdjacentHTML("beforeend", list.slice(SHORT).map(line).join(""));
      e.target.parentElement.remove();
      goOn(qa("tbody tr", box)[SHORT]);
    });
  }

  /* ---------- unicorns ---------- */
  function unicorns() {
    const box = $("privates"), list = W.unicorns.slice(0, 48);
    if (!list.length) return;
    const item = c => `<li><b class="tk">${esc(c.t)}</b><span>${esc(c.name)}<small>$${c.val} bn, ${esc(c.how)}</small></span><span class="n">${pct(c.p3m)}</span></li>`;
    box.hidden = false;
    box.innerHTML = `<h3>Unicorns, and a free ticker that fits them</h3>
      <p>The biggest private companies on the Wikipedia list, each with one free ticker that fits its name, with three letters or more when there is one: the start of the name, its initials, or its letters in order, the way Airbnb became ABNB. This only compares letters and says nothing about their plans. The percentage is the model's chance for the ticker in the next three months.</p>
      <ul class="uni">${list.slice(0, SHORT).map(item).join("")}</ul>
      ${list.length > SHORT ? `<div class="row"><button type="button" class="btn alt">Show ${list.length - SHORT} more</button></div>` : ""}`;
    q(".btn", box)?.addEventListener("click", e => {
      q(".uni", box).insertAdjacentHTML("beforeend", list.slice(SHORT).map(item).join(""));
      e.target.parentElement.remove();
      goOn(qa(".uni li", box)[SHORT]);
    });
  }

  TA.on("watch", w => {
    W = w;
    if (!W.rows.length) { $("board").innerHTML = "<li><p>The ranking is empty.</p></li>"; return }
    full = Math.max(Math.log(4), ...W.rows.flatMap(telling).map(power));
    texts("");
    TA.on("data", a => texts(a.until));
    add(FIRST);
    wall(); taken(); unicorns();
  });
  TA.on("fail", ({ what }) => { if (what === "watch") $("board").innerHTML = "<li><p>The ranking could not be loaded.</p></li>" });
})();
