/* What was tried on the model, and "Guess the ticker". Everything comes from experiments.json:
   without the file, or without one of its parts, the panel stays hidden. */
(() => {
  const { $, q, qa, esc, fmt, pct, isNum, clamp, day, title } = TA;
  const score = v => isNum(v) ? v.toFixed(3) : "", one = v => isNum(v) ? v.toFixed(1) : "";
  const some = list => Array.isArray(list) && list.length > 0;

  TA.on("tried", x => {
    const steps = (x.steps || []).filter(s => isNum(s.auc)), groups = [["New variables, compared with the first model", x.variables], ["New techniques, compared with XGBoost on the variables kept", x.techniques]].filter(([, l]) => some(l));
    if (steps.length || groups.length) {
      $("tried").hidden = false;
      $("tr-rule").textContent = x.rule || "";
      steps.length > 1 ? line(steps) : $("tr-steps").parentElement.hidden = true;
      test(x.test);
      groups.length ? table(groups, x.folds || []) : $("tr-tools").hidden = $("tr-table").parentElement.hidden = true;
      if (some(x.failed)) { $("tr-failed").hidden = false; q("ul", $("tr-failed")).innerHTML = x.failed.map(t => `<li>${esc(t)}</li>`).join("") }
    }
    if (some(x.guess?.examples)) guess(x.guess);
  });

  /* ---------- the score after each kept idea ---------- */
  function line(steps) {
    const box = $("tr-steps"), svg = q("svg", box), n = steps.length, all = steps.map(s => s.auc), low = Math.min(...all), high = Math.max(...all), pad = Math.max(.002, (high - low) * .18);
    $("tr-cap").textContent = `The score is the AUC: how often the model puts a ticker that was taken above one that was not. It goes from ${score(steps[0].auc)} to ${score(steps[n - 1].auc)}. The scale does not start at zero.`;
    $("tr-steps-list").innerHTML = steps.map(s => `<li>${esc(s.label)}: ${score(s.auc)}</li>`).join("");
    const X = (i, W) => 46 + (W - 52) * (i + .5) / n, Y = (v, H) => 12 + (H - 40) * (1 - (v - low + pad) / (high - low + 2 * pad));
    const draw = () => {
      const W = svg.clientWidth, H = svg.clientHeight, half = (W - 52) / n / 2;
      if (!W) return;
      let g = "";
      const gap = [.001, .002, .005, .01, .02, .05, .1].find(s => (high - low + 2 * pad) / s <= 6) || .2;
      for (let v = Math.ceil((low - pad) / gap) * gap; v <= high + pad; v += gap) g += `<line class="grid" x1="46" x2="${W}" y1="${Y(v, H)}" y2="${Y(v, H)}"/><text x="38" y="${Y(v, H) + 4}" text-anchor="end">${v.toFixed(gap < .01 ? 3 : 2)}</text>`;
      g += `<path d="M${X(0, W) - half} ${Y(all[0], H)}${steps.map((s, i) => `V${Y(s.auc, H)}H${X(i, W) + half}`).join("")}"/>`;
      steps.forEach((s, i) => {
        g += `<circle cx="${X(i, W)}" cy="${Y(s.auc, H)}" r="4"/>`;
        if (half > 38 || !i || i === n - 1) g += `<text class="v" x="${X(i, W)}" y="${Y(s.auc, H) - 10}" text-anchor="middle">${score(s.auc)}</text>`;
        g += `<text x="${X(i, W)}" y="${H - 6}" text-anchor="middle">${i + 1}</text>`;
      });
      svg.innerHTML = g;
    };
    new ResizeObserver(draw).observe(svg);
    TA.cross(box, "The score as ideas are added.", (px, W) => {
      const i = clamp(Math.floor((px - 46) / (W - 52) * n), 0, n - 1), s = steps[i], up = i ? s.auc - steps[i - 1].auc : 0;
      return { x: X(i, W), html: `<b>${i + 1}. ${esc(s.label)}</b><br>score ${score(s.auc)}${i ? `, ${up < 0 ? "-" : "+"}${Math.abs(up).toFixed(3)}` : ""}${isNum(s.top400) ? `<br>${one(s.top400)} hits in the first 400` : ""}` };
    }, n);
  }

  /* ---------- the final test ---------- */
  function test(t) {
    const rows = t?.before && t?.after ? [["AUC", "auc", v => v.toFixed(2)], ["Hits in the first 100", "top100", one], ["Hits in the first 400", "top400", one]].filter(([, k]) => isNum(t.before[k]) && isNum(t.after[k])) : [];
    if (!rows.length) return;
    $("tr-test").hidden = false;
    $("tr-test").innerHTML = `<h4>Before and after, on the test years</h4><table class="cmp"><thead><tr><th></th><th>Before</th><th>After</th></tr></thead><tbody>${rows.map(([name, k, f]) => `<tr><td>${name}</td><td class="n">${f(t.before[k])}</td><td class="n"><b>${f(t.after[k])}</b></td></tr>`).join("")}</tbody></table>`;
  }

  /* ---------- every idea, with one dot per period ---------- */
  function table(groups, periods) {
    const ideas = groups.flatMap(([, l]) => l), every = ideas.flatMap(i => i.folds || []).filter(isNum), low = Math.min(...every), high = Math.max(...every);
    const dots = i => {
      if (!some(i.folds)) return "";
      const text = esc(i.folds.map((v, k) => `${periods[k] ?? k + 1}: ${score(v)}`).join(", "));
      const mark = (v, k) => isNum(v) ? `<i style="left:${((k + .5) / i.folds.length * 100).toFixed(1)}%;top:${((high - v) / Math.max(1e-9, high - low) * 80 + 10).toFixed(0)}%"></i>` : "";
      return `<span class="per" title="${text}"><span class="sr">${text}</span>${i.folds.map(mark).join("")}</span>`;
    };
    const head = periods.length ? `Each period, ${esc(periods[0])} to ${esc(periods[periods.length - 1])}` : "Each period";
    q("thead", $("tr-table")).innerHTML = `<tr><th>Idea</th><th>Score</th><th>Change</th><th>Hits in the first 400</th><th>${head}</th><th>Result</th></tr>`;
    const row = i => `<tr class="${i.kept ? "kept" : "drop"}"><td class="id" data-l="Idea"><b>${esc(i.name)}</b><small>${esc(i.plain)}</small></td><td data-l="Score">${score(i.auc)}</td><td data-l="Change"${i.gain > 0 ? ' class="up"' : ""}>${isNum(i.gain) ? (i.gain ? i.gain < 0 ? "-" : "+" : "") + Math.abs(i.gain).toFixed(3) : ""}</td><td data-l="First 400">${isNum(i.top400) ? i.top400.toFixed(2) : ""}</td><td data-l="Periods">${dots(i)}</td><td data-l="Result"><span class="tag ${i.kept ? "ok" : ""}">${i.kept ? "kept" : "dropped"}</span></td></tr>`;
    const write = show => {
      const fits = i => show === "all" || !!i.kept === (show === "kept"), n = ideas.filter(fits).length;
      q("tbody", $("tr-table")).innerHTML = groups.map(([name, l]) => { const part = l.filter(fits); return part.length ? `<tr><th colspan="6" scope="rowgroup">${name}</th></tr>` + part.map(row).join("") : "" }).join("");
      $("tr-count").textContent = `${fmt(n)} of ${fmt(ideas.length)} ideas shown, ${fmt(ideas.filter(i => i.kept).length)} kept in all. A higher dot is a better score.`;
      qa("[data-show]", $("tr-tools")).forEach(b => b.setAttribute("aria-pressed", b.dataset.show === show));
    };
    $("tr-tools").addEventListener("click", e => { const b = e.target.closest("[data-show]"); if (b) write(b.dataset.show) });
    write("all");
  }

  /* ---------- guess the ticker ---------- */
  function guess(g) {
    const list = g.examples.filter(e => e.company && e.taken && some(e.guesses)), input = $("gs-in"), out = $("gs-out"), empty = out.innerHTML;
    if (!list.length) return;
    let at = -1, answered = false, mine = 0, model = 0, played = 0;
    $("guess").hidden = false;
    const share = v => `${Math.round(v * 100)}%`;
    $("gs-intro").textContent = `Here the question is turned around: from a company, guess the ticker it chooses.${isNum(g.n) && isNum(g.first) ? ` The model was tried on ${fmt(g.n)} companies whose name can give the ticker they took${isNum(g.choices) ? `, with about ${fmt(g.choices)} possible tickers for each` : ""}: its first guess was right ${share(g.first)} of the time${isNum(g.first5) ? `, and the real ticker was in its first five guesses ${share(g.first5)} of the time` : ""}.${isNum(g.readable) ? ` The other ${share(1 - g.readable)} of the companies are not counted, because their ticker does not come from their name.` : ""}` : ""} Can you do better?`;
    function deal() {
      at = (at + 1) % list.length; answered = false;
      $("gs-q").textContent = title(list[at].company); $("gs-next").textContent = at === list.length - 1 ? "Start again" : "Next company";
      if (!at) { mine = model = played = 0; $("gs-score").textContent = "" }
      input.value = ""; input.disabled = q("button", $("gs-form")).disabled = false; $("gs-err").textContent = "";
      out.innerHTML = empty;
    }
    $("gs-form").addEventListener("submit", e => {
      e.preventDefault();
      if (answered) return;
      const t = input.value.trim().toUpperCase(), c = list[at], five = c.guesses.slice(0, 5), top = Math.max(...five.map(x => x[1]));
      if (!/^[A-Z][A-Z.]{0,5}$/.test(t)) { $("gs-err").textContent = "Type a ticker of one to five letters first."; input.focus(); return }
      answered = true; played++;
      $("gs-err").textContent = "";
      const me = t === c.taken, place = five.findIndex(x => x[0] === c.taken);
      if (me) mine++;
      if (!place) model++;
      input.disabled = q("button", $("gs-form")).disabled = true;
      out.innerHTML = `<p class="gs-a">${me ? "Right." : `You said ${esc(t)}.`} The company chose <b>${esc(c.taken)}</b>${c.day ? `, listed on ${day(c.day)}` : ""}. ${place < 0 ? "It is not in the model's first five guesses." : place ? `It is the model's guess number ${place + 1}.` : "It is the model's first guess."}</p>
        <ul class="gs-l">${five.map(([k, p], i) => `<li class="${k === c.taken ? "yes" : ""}"><b>${esc(k)}</b><i aria-hidden="true" style="--w:${(p / top * 100).toFixed(1)}%;--i:${i}"></i><span>${pct(p)}</span></li>`).join("")}</ul>`;
      $("gs-score").textContent = `First guess right: you ${mine} of ${played}, the model ${model} of ${played}.`;
      out.focus({ preventScroll: true });
    });
    $("gs-next").addEventListener("click", () => { deal(); input.focus({ preventScroll: true }) });
    deal();
  }
})();
