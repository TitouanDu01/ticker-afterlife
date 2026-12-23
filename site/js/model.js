/* The model: test results, "Beat the model", hits per quarter, how it was built. Every number comes
   from watchlist.json (model) or duel.json, and a part is left out when its numbers are missing. */
(() => {
  const { $, q, esc, fmt, clamp, pct, pct1, isNum, day, title, noDot } = TA;
  const in100 = v => Math.round(+v.toFixed(2) * 100);      // same rounding as the 0.70 of the tables
  const one = v => (Math.round(v * 10) / 10).toFixed(1);
  const range = (ci, f) => Array.isArray(ci) && ci.length === 2 && ci.every(isNum) ? ` (95% range: ${f(ci[0])} to ${f(ci[1])})` : "";
  const signed = v => (v < 0 ? "-" : "+") + Math.abs(v).toFixed(2);
  const has = (list, k) => list.some(x => isNum(x[k]));
  const sum = a => a.reduce((x, y) => x + y, 0);
  const table = (cols, rows) => `<div class="over"><table class="cmp"><thead><tr>${cols.map(c => `<th>${c}</th>`).join("")}</tr></thead><tbody>${rows.map(r => `<tr${r.on ? ' class="on"' : ""}>${r.cells.map((c, i) => `<td${i ? ' class="n"' : ""}>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  const show = (id, html) => { $(id).hidden = !html; $(id).innerHTML = html };

  TA.on("watch", w => {
    const m = w.model;
    if (!m) {
      for (const id of ["m-score", "m-chart"]) $(id).hidden = true;
      $("m-test").textContent = "The test results are not in this version of the ranking file.";
      return;
    }
    score(m); chart(m); tested(m, w.frozen); removed(m); compare(m); uses(m); calibration(m);
  });

  function score(m) {
    const tiles = [];
    if (isNum(m.top100)) tiles.push([one(m.top100), `of the model's top 100 were taken within three months, on average per quarter${range(m.top100_ci, one)}. Picking 100 at random gives ${isNum(m.random_top100) ? one(m.random_top100) : "almost none"}.`]);
    if (isNum(m.top400)) tiles.push([one(m.top400), `of its first 400 were taken${range(m.top400_ci, one)}.${isNum(m.random_top400) ? ` Picking 400 at random gives ${one(m.random_top400)}.` : ""}`]);
    if (isNum(m.auc)) tiles.push([`${in100(m.auc)} in 100`, `times, the model puts a ticker that was taken above one that was not${range(m.auc_ci, in100)}. A coin flip gives 50. This share is the AUC.`]);
    const wide = isNum(m.share_found_400), found = wide ? m.share_found_400 : m.share_found;
    if (isNum(found)) tiles.push([pct(found), `of all the tickers taken were in the ${wide ? "first 400" : "top 100"}. The model misses the others.`]);
    $("m-score").classList.toggle("three", tiles.length === 3);
    $("m-score").innerHTML = tiles.map(([n, text]) => `<div class="fig1"><b>${n}</b><span>${text}</span></div>`).join("");
    if (m.test_from && m.test_until) $("m-lede").textContent = `The model was tested on ${m.by_quarter?.length ? m.by_quarter.length + " " : ""}past quarters that were not used to train it, from ${day(m.test_from)} to ${day(m.test_until)}.`;
  }

  /* hits per quarter, one column each: in the first 100, then in the first 400 when the file has them */
  function chart(m) {
    const qs = m.by_quarter || [], box = $("m-chart");
    if (!qs.length) { box.hidden = true; return }
    box.innerHTML = "";
    bars(box, qs, "hits", 100, m.random_top100);
    if (has(qs, "hits400")) bars(box, qs, "hits400", 400, m.random_top400);
  }
  function bars(box, qs, key, first, rnd) {
    const part = document.createElement("div"), name = first === 100 ? "top 100" : `first ${first}`;
    part.innerHTML = `<h3>Hits in the ${name}, each quarter</h3><p class="cap">Out of the ${first} tickers ranked first, how many were taken within three months.</p><div class="chart"><svg aria-hidden="true"></svg></div>
      ${isNum(rnd) ? `<p class="key"><span><i class="dash"></i>${first} tickers picked at random: ${one(rnd)}</span></p>` : ""}
      <table class="sr"><caption>Hits in the ${name} per quarter</caption><thead><tr><th>Quarter</th><th>Hits in the ${name}</th><th>Tickers taken in all</th></tr></thead><tbody>${qs.map(d => `<tr><td>${esc(d.q)}</td><td>${d[key]}</td><td>${d.reuses}</td></tr>`).join("")}</tbody></table>`;
    box.append(part);
    const svg = q("svg", part), max = Math.max(5, ...qs.map(d => d[key]));
    const draw = () => {
      const W = svg.clientWidth, H = svg.clientHeight, t = 22, b = 24, slot = W / qs.length, bar = Math.min(24, slot - 4), Y = v => t + (H - t - b) * (1 - v / max);
      if (!W) return;
      let g = `<line x1="0" x2="${W}" y1="${Y(0)}" y2="${Y(0)}" class="grid"/>`, over = "";
      qs.forEach((d, i) => {
        const v = d[key], x = slot * i + (slot - bar) / 2, y = Y(v), h = Y(0) - y, c = x + bar / 2;
        g += h > 0 ? `<rect class="a" x="${x}" y="${y}" width="${bar}" height="${h}"/>` : "";
        over += `<text class="v" x="${c}" y="${(isNum(rnd) && y - 18 < Y(rnd) && y + 2 > Y(rnd) ? Y(rnd) : y) - 6}" text-anchor="middle">${v}</text>`;
        const [year, quarter] = String(d.q).split(" ");
        if (quarter === "Q1" || (!i && quarter !== "Q4")) g += `<text x="${slot * i + 2}" y="${H - 6}">${esc(year)}</text>`;
      });
      if (isNum(rnd)) g += `<line x1="0" x2="${W}" y1="${Y(rnd)}" y2="${Y(rnd)}" stroke="#E9E4D8" stroke-width="1.5" stroke-dasharray="6 4"/>`;
      svg.innerHTML = g + over;
    };
    new ResizeObserver(draw).observe(svg);
    TA.cross(svg.parentElement, `Hits in the ${name}, each quarter.`, (px, W) => {
      const i = clamp(Math.floor(px / W * qs.length), 0, qs.length - 1);
      return { x: (i + .5) * W / qs.length, html: `<b>${esc(qs[i].q)}</b><br>${qs[i][key]} of the ${qs[i].reuses} tickers taken<br>were in the ${name}` };
    }, qs.length);
  }

  function tested(m, frozen) {
    const parts = [`Every three months, one question is asked for each free ticker: was it taken in the next three months?`];
    if (m.fit_until) parts.push(`For this test, the model learned only on answers known up to ${day(m.fit_until)}.`);
    if (m.trials) parts.push(`${fmt(m.trials)} versions of the settings were compared on the years before the test.`);
    const now = frozen ? ` The model behind today's ranking has the same settings and was then trained again on all the data, up to ${day(frozen)}.` : "";
    if (isNum(m.n) && isNum(m.events)) parts.push(`The test has ${fmt(m.n)} questions. For ${fmt(m.events)} of them (${pct1(m.base_rate ?? m.events / m.n)}), the ticker was taken.`);
    $("m-test").textContent = parts.join(" ") + now;
    const k = m.takers, total = k ? sum(Object.values(k).filter(isNum)) : 0;
    if (total) {
      const share = v => Math.round((v || 0) / total * 100) + "%";
      $("m-test").insertAdjacentHTML("afterend", `<p>Who took them: funds and exchange-traded notes ${share(k.fund)}, companies ${share(k.company)}, SPACs ${share(k.spac)}, others ${share(k.other)}.</p>`);
    }
    if (m.label_check?.n) $("m-labels").textContent += ` ${fmt(m.label_check.n)} answers drawn at random were compared with outside sources: ${fmt(m.label_check.wrong)} were wrong.`;
  }

  function removed(m) {
    const list = m.removed || [];
    if (!list.length) return;
    show("m-removed", `<h3>What was removed, and why</h3><p>Some variables of earlier versions partly showed which source a date came from. A ticker that was taken again often has its dates from another source than one that stayed free, so these variables gave part of the answer away. They were taken out, and every result on this page is without them.</p>
      <ul class="gone-list">${list.map(r => `<li><b>${esc(r.name)}</b><span>${esc(r.why)}</span></li>`).join("")}</ul>`);
  }

  /* a table of scores: a column without any value is left out */
  const COLUMNS = [["Validation", "valid_ap", v => (100 * v).toFixed(2) + "%"], ["Top 100", "top100", one], ["First 400", "top400", one], ["AUC", "auc", v => v.toFixed(2)]];
  const scores = (head, rows) => {
    const cols = COLUMNS.filter(([, k]) => has(rows, k));
    return table([head, ...cols.map(c => c[0])], rows.map(r => ({ on: r.on, cells: [esc(r.name), ...cols.map(([, k, f]) => isNum(r[k]) ? f(r[k]) : "")] })));
  };

  function compare(m) {
    const marks = m.benchmarks || [], sets = m.sets || [], picked = sets.find(s => s.chosen), filings = sets.find(s => s.reads_filings);
    const better = picked && sets.some(s => !s.reads_filings && s.top100 > picked.top100), tuned = has(sets, "valid_ap");
    let html = "";
    if (marks.length) {
      const own = { name: "This model", on: true, top100: m.top100, top400: m.top400, auc: m.auc };
      const rows = [...marks.map(({ name, top100, top400, auc }) => ({ name, top100, top400, auc })), own].sort((a, b) => (b.top100 || 0) - (a.top100 || 0));
      html += `<div><h3>Against simpler rules</h3><p>Same test, same tickers.</p>${scores("Ranking by", rows)}<p class="small">Top 100${has(rows, "top400") ? " and first 400" : ""}: how many of them were taken, on average per quarter.</p>${gap(m)}</div>`;
    }
    if (sets.length > 1) {
      const near = sets.filter(s => !s.reads_filings && isNum(s.auc)).map(s => s.auc), close = near.length > 1 && Math.max(...near) - Math.min(...near) < .02;
      html += `<div><h3>Other versions of the model</h3><p>The version used here was chosen on ${tuned ? "2021-2022, the validation years," : "the years before the test"} and not on the test years${better ? ", so it is kept even if another one does better in the test" : ""}.${filings ? ` "${esc(filings.name)}" is shown for comparison and could not be chosen: a filing that names the ticker nearly gives the answer.` : ""}</p>` +
        scores("Version", sets.map(s => ({ ...s, on: s.chosen, name: s.name + (s.chosen ? " (used here)" : "") }))) +
        `<p class="small">${tuned ? "Validation is the average precision on 2021-2022. It is high when the tickers that were really taken are near the top of the list." : ""}${close ? ` The gaps between the ${filings ? "versions that do not read filings" : "versions"} are small and can be luck.` : ""}${isNum(m.ap) ? ` The average precision ${tuned ? "in the test" : "says if the tickers that were taken are near the top of the list. In the test it"} is ${pct1(m.ap)}${range(m.ap_ci, pct1)}${isNum(m.base_rate) ? `, against ${pct1(m.base_rate)} for a random order` : ""}.` : ""}</p></div>`;
    }
    show("m-cmp", html && `<div class="cols2">${html}</div>`);
  }
  /* the model minus the rule "most common in English texts first", on the same draws */
  function gap(m) {
    const d = m.minus_rule, rule = (m.benchmarks || []).find(b => /english/i.test(b.name));
    const parts = !d ? [] : [["auc", "AUC", signed], ["top100", "hits in the top 100", one], ["top400", "hits in the first 400", one]].filter(([k]) => isNum(d[k]))
      .map(([k, name, f]) => `<li>${name}: ${k === "auc" ? f(d[k]) : (d[k] < 0 ? "" : "+") + f(d[k])}${range(d[k + "_ci"], f)}${d[k + "_ci"]?.[0] <= 0 && d[k + "_ci"]?.[1] >= 0 ? ", this gap can be luck" : ""}</li>`);
    return parts.length ? `<p>The model minus ${rule ? `the rule "${esc(rule.name)}"` : "the best simple rule"}:</p><ul class="gap">${parts.join("")}</ul>` : "";
  }

  function uses(m) {
    const list = (m.families || []).filter(f => f.share > 0).sort((a, b) => b.share - a.share).slice(0, 8);
    if (!list.length) return;
    const total = sum(list.map(f => f.share)) > 1.5 ? 100 : 1, max = list[0].share;
    show("m-uses", `<h3>What the score uses</h3><p>Share of each group of variables in the score.</p><ul class="fam">${list.map(f => `<li><span>${esc(f.label)}</span><i aria-hidden="true"><b style="width:${(f.share / max * 100).toFixed(1)}%"></b></i><span class="n">${Math.round(f.share / total * 100)}%</span></li>`).join("")}</ul>`);
  }

  /* predicted against observed, for the tickers scored 1% or more */
  function calibration(m) {
    const high = (m.calibration || []).filter(b => b.from >= .01 && b.n), n = sum(high.map(b => b.n));
    if (!n) return;
    const mean = k => sum(high.map(b => b.n * b[k])) / n;
    $("m-cal").textContent = `How far to trust the percentages: in the test, the tickers scored 1% or more had an average score of ${pct1(mean("pred"))}, and ${pct1(mean("obs"))} of them were taken (${fmt(n)} cases).`;
  }

  /* ---------- beat the model ---------- */
  TA.on("fail", ({ what }) => { if (what === "watch") $("m-lede").textContent = "The test results could not be loaded." });

  TA.on("duel", d => {
    const pairs = (d.pairs || []).filter(p => p.a && p.b && (p.taken === "a" || p.taken === "b"));
    if (!pairs.length) return;
    const cards = [...document.querySelectorAll(".pickt")], next = $("duel-next"), mine = [], model = [];
    let order = [], pair = null;

    $("duel").hidden = false;
    if (isNum(d.auc)) $("duel-auc").textContent = `Over all the pairs of the test, the model picks the right one ${in100(d.auc)} times in 100. That share is what the AUC measures.`;

    const shuffled = () => pairs.map(p => [Math.random(), p]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
    const face = t => `<span class="gt" style="--len:${Math.max(2, t.t.length)}">${esc(t.t)}</span><span class="pw">${esc(title(t.was))}<small>free since ${day(t.freed)}</small></span>`;
    function deal() {
      if (!order.length) order = shuffled();
      pair = order.pop();
      $("duel-q").textContent = `On ${day(pair.day)}, these two tickers were free. One was taken within three months, the other was not. Which one was taken?`;
      cards.forEach(c => { c.className = "pickt"; c.disabled = false; c.innerHTML = face(pair[c.dataset.side]) });
      $("duel-say").textContent = "";
      next.disabled = true;
    }
    const tally = (id, list) => {
      $(id).textContent = `${list.filter(Boolean).length} of ${list.length}`;
      $(id + "-p").innerHTML = list.slice(-10).map(ok => `<i class="${ok ? "on" : ""}"></i>`).join("");
    };
    function answer(side) {
      const win = pair.taken, choice = pair.a.p === pair.b.p ? null : pair.a.p > pair.b.p ? "a" : "b";
      mine.push(side === win); model.push(choice === win);
      cards.forEach(c => {
        const s = c.dataset.side, t = pair[s];
        c.disabled = true;
        c.classList.add(s === win ? "won" : "lost");
        c.insertAdjacentHTML("beforeend", `<span class="pr">${s === win ? `Taken on ${day(pair.on)} by ${esc(noDot(title(pair.by)))}` : "Nobody took it in those three months"}</span><span class="tags">${s === side ? "<em>your pick</em>" : ""}${s === choice ? "<em>model's pick</em>" : ""}<span>model: ${(t.p * 100).toFixed(2)}%</span></span>`);
      });
      const m = choice === null ? "The model gave both the same chance." : `The model was ${choice === win ? "right" : "wrong"}.`;
      $("duel-say").textContent = `${side === win ? "Right" : "Wrong"}: ${pair[win].t} was taken. ${m}`;
      tally("duel-you", mine); tally("duel-mod", model);
      next.disabled = false; $("duel-f").hidden = false;
      next.focus({ preventScroll: true });
    }
    cards.forEach(c => c.addEventListener("click", () => answer(c.dataset.side)));
    next.addEventListener("click", () => { deal(); cards[0].focus({ preventScroll: true }) });
    deal();
  });
})();
