/* Time machine: one cell per stock, played from the year the archive fills up to the last day of the data.
   The cells are drawn by the graphics card (WebGL), or on a plain canvas when there is none. */
(() => {
  const { $, q, qa, esc, fmt, clamp, decimal, title, noDot, day, owners } = TA;
  const box = $("tm"), canvas = $("tm-field"), range = $("tm-range"), play = $("tm-play"), marks = q(".tm-marks");
  const EARLY = 13, RISE = 2.6, SLOW = 1.9, HOLD = .16, HOLD_FOR = 2.6;   // years per second: early years, after the peak, just after a moment. RISE: seconds up to the peak
  const NEVER = 9999;
  let asked = 0;   // a year asked for before the archive was there
  TA.timeTo = v => { asked = v };

  TA.on("data", archive => TA.whenNear($("time"), () => start(archive)));

  /* ---------- the stocks ---------- */
  /* days when a stock is listed, as [from, to] without overlap. A few stocks leave and come back. */
  function spans(ps) {
    const out = [];
    for (const p of ps) {
      const last = out[out.length - 1], to = p.rawTo ? decimal(p.rawTo) : NEVER;
      if (last && decimal(p.from) <= last[1]) last[1] = Math.max(last[1], to);
      else out.push([decimal(p.from), to]);
    }
    return out;
  }
  function read({ periods, stocks }) {
    const of = new Map();
    for (const p of periods) of.has(p.taid) ? of.get(p.taid).push(p) : of.set(p.taid, [p]);
    const cells = [], starts = [], ends = [];
    for (const [taid, ps] of of) {   // in the order of the first day, like periods
      const all = spans(ps);
      for (const [a, b] of all) { starts.push(a); if (b < NEVER) ends.push(b) }
      /* a cell shows two stays at most: the shortest gaps are left out of the picture, not of the counts */
      const two = all.map(s => [...s]);
      while (two.length > 2) {
        let k = 1;
        for (let i = 2; i < two.length; i++) if (two[i][0] - two[i - 1][1] < two[k][0] - two[k - 1][1]) k = i;
        two[k - 1][1] = two[k][1]; two.splice(k, 1);
      }
      cells.push({ s: stocks.get(taid), t: [...two[0], ...(two[1] || [NEVER, NEVER])] });
    }
    const up = (a, b) => a - b;
    return { cells, starts: Float64Array.from(starts).sort(up), ends: Float64Array.from(ends).sort(up), last: cells.map(c => c.s.active ? NEVER : decimal(c.s.to)).sort(up), first: cells.map(c => c.t[0]) };
  }
  /* how many values of a sorted list are < y, or <= y */
  const count = (list, y, equal) => {
    let a = 0, b = list.length;
    while (a < b) { const m = (a + b) >> 1; list[m] < y || (equal && list[m] === y) ? a = m + 1 : b = m }
    return a;
  };

  /* ---------- moments: every fact comes from the archive ---------- */
  function moments({ periods, byTicker, until }, d) {
    const out = [], A = +periods[0].from.slice(0, 4), B = +until.slice(0, 4), name = p => noDot(title(p.name));
    const add = (on, tag, head, text, stocks = []) => out.push({ y: decimal(on), on, tag, head, text, stocks });
    const old = periods[0];
    add(old.from, "first stock", "The oldest stock in the archive", `${name(old)}, ticker ${old.ticker}, is first seen on ${day(old.from)}.`, [old]);

    const years = Array.from({ length: B - A + 1 }, (_, i) => A + i);
    const best = (list, f) => list.reduce((a, b) => f(b) > f(a) ? b : a);
    const on = day => count(d.starts, decimal(day), true) - count(d.ends, decimal(day)), listed = y => on(`${y}-06-30`);
    const top = best(years.slice(0, -1), listed);
    /* the archive fills up in the first year that ends with 5% of the highest number */
    const atEnd = y => on(`${y}-12-31`), fill = years.find(y => atEnd(y) >= listed(top) * .05);
    if (fill > A) add(`${fill}-01-01`, "the archive fills up", `The archive fills up from ${fill}`, `It has few stocks before: ${fmt(atEnd(fill - 1))} at the end of ${fill - 1}. Move the slider to the left to see those years.`);
    d.fill = fill; d.peak = decimal(`${top}-06-30`);
    add(`${top}-06-30`, "most stocks", `The peak: ${fmt(listed(top))} stocks listed`, `This is the highest number of any June in the archive. Today it is ${fmt(d.cells.filter(c => c.s.active).length)}.`);
    const lost = y => count(d.last, y + 1) - count(d.last, y);
    const worst = best(years, lost);
    add(`${worst}-12-31`, "most departures", `${fmt(lost(worst))} stocks are last seen in ${worst}`, "No other year has more. Before 2004 a date can be wrong by a year or more, so some of them may belong to the years around it.");
    const came = y => count(d.first, y + 1) - count(d.first, y);
    const wave = best(years.filter(y => y > 2000), came);
    add(`${wave}-12-31`, "a wave of arrivals", `${fmt(came(wave))} new stocks in ${wave}`, "This is the largest number of arrivals in a year since 2000.");

    /* a ticker that goes from one company to the next */
    const wait = n => n < 730 ? `${fmt(n)} days` : `${(n / 365.25).toFixed(1)} years`;
    const handover = (t, i) => {
      const g = TA.byOwner(byTicker.get(t) || []), p = g[i]?.[0], before = g[i - 1]?.at(-1);
      if (!p || !before) return;
      add(p.from, `${t} again`, `${t} goes to ${name(p)}`, `${day(p.from)}. ${name(before)} ${before.ended === "ended_reason_unknown" ? "was last seen with it on" : "had it until"} ${day(before.rawTo)}${p.free ? `, then nobody on these exchanges for ${wait(p.free)}` : ""}.`, [before, p]);
    };
    const holder = t => {
      const p = byTicker.get(t)?.[0];
      if (p?.rawTo) add(p.from, `first ${t}`, `The first ${t} is ${name(p)}`, `It is first seen with this ticker on ${day(p.from)}, and last seen with it on ${day(p.rawTo)}.`, [p]);
    };
    holder("S"); holder("META"); holder("FB");
    handover("S", 1); handover("GM", 1); handover("FB", 1); handover("S", 2);
    const fb = (byTicker.get("FB") || []).find(p => p.next), after = fb && (byTicker.get(fb.next) || []).find(p => p.taid === fb.taid);
    if (after) add(after.from, `FB becomes ${fb.next}`, `${name(after)} changes its ticker from FB to ${fb.next}`, `${day(after.from)}. It is the same company, so its cell stays lit.${after.free ? ` ${fb.next} had belonged to ${name(byTicker.get(fb.next)[0])} and had been free for ${wait(after.free)}.` : ""}`, [after]);
    add(until, "today", `${fmt(d.cells.filter(c => c.s.active).length)} stocks still listed, ${fmt(d.cells.filter(c => !c.s.active).length)} gone`, `The last day of the data is ${day(until)}.`);
    return out.sort((a, b) => a.y - b.y);
  }

  /* ---------- drawing ---------- */
  const VERTEX = `attribute float n; attribute vec4 t;
uniform vec2 size; uniform vec2 step; uniform float rows,y,glow; varying vec4 c;
void main(){
  float col=floor(n/rows), row=n-col*rows;
  vec2 p=(vec2(col,row)+.5)*step;
  gl_Position=vec4(p.x/size.x*2.-1.,1.-p.y/size.y*2.,0.,1.);
  bool two=y>=t.z; float from=two?t.z:t.x, to=two?t.w:t.y;
  float born=y-from, left=y-to, grain=.82+.18*fract(sin(n*12.9898)*43758.5453);
  float fresh=exp(-born*3.2), hot=exp(-max(left,0.)*2.4), s;
  if(born<0.){ c=vec4(.30,.225,.10,1.); s=.5; }
  else if(left<0.){ c=vec4(mix(vec3(.165,.70,.385)*grain,vec3(.80,1.,.88),fresh),1.); s=.74+fresh*.16; }
  else { c=vec4(mix(vec3(.27,.085,.066)*grain,vec3(1.,.36,.28),hot),1.); s=.6+hot*.4; }
  if(glow>0.){ float g=born<0.?0.:left<0.?fresh*.16:hot*.4; c=vec4(c.rgb*g,0.); s=g>.04?glow:0.; if(s==0.) gl_Position=vec4(2.,2.,2.,1.); }
  gl_PointSize=max(s*step.y,1.);
}`;
  const FRAGMENT = `precision mediump float; varying vec4 c; uniform float soft;
void main(){ if(soft>.5){ float r=length(gl_PointCoord-.5)*2.; float k=max(0.,1.-r); gl_FragColor=c*k*k*.6; } else gl_FragColor=c; }`;

  function withGL(cells) {
    const gl = canvas.getContext("webgl", { alpha: false, antialias: false, powerPreference: "low-power" });
    if (!gl) return null;
    const shader = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s };
    const prog = gl.createProgram();
    gl.attachShader(prog, shader(gl.VERTEX_SHADER, VERTEX)); gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FRAGMENT));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { console.warn("time machine:", gl.getProgramInfoLog(prog)); return null }
    gl.useProgram(prog);
    const buffer = (name, size, data) => {
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
      const at = gl.getAttribLocation(prog, name); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, size, gl.FLOAT, false, 0, 0);
    };
    /* years since 1950, small numbers keep their decimals on the graphics card */
    buffer("n", 1, Float32Array.from(cells, (_, i) => i));
    buffer("t", 4, Float32Array.from(cells.flatMap(c => c.t.map(v => v - 1950))));
    const U = Object.fromEntries(["size", "rows", "step", "y", "glow", "soft"].map(k => [k, gl.getUniformLocation(prog, k)]));
    gl.clearColor(0, 0, 0, 1); gl.blendFunc(gl.ONE, gl.ONE);
    return (y, grid, W, H) => {
      gl.viewport(0, 0, W, H); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform2f(U.size, W, H); gl.uniform1f(U.rows, grid.rows); gl.uniform2f(U.step, grid.stepX, grid.step); gl.uniform1f(U.y, y - 1950);
      gl.disable(gl.BLEND); gl.uniform1f(U.glow, 0); gl.uniform1f(U.soft, 0);
      gl.drawArrays(gl.POINTS, 0, cells.length);
      if (TA.still()) return;
      gl.enable(gl.BLEND); gl.uniform1f(U.glow, 6); gl.uniform1f(U.soft, 1);
      gl.drawArrays(gl.POINTS, 0, cells.length);
    };
  }
  function withCanvas(cells) {
    const g = canvas.getContext("2d");
    return (y, { rows, step, stepX }, W, H) => {
      g.clearRect(0, 0, W, H);
      cells.forEach(({ t }, i) => {
        const born = t[0] <= y, two = y >= t[2], left = y - (two ? t[3] : t[1]), side = step * (!born ? .5 : left < 0 ? .74 : .6);
        g.fillStyle = !born ? "#4D3A1A" : left < 0 ? "#2FB765" : left < .5 ? "#FF5A48" : "#4A1712";
        g.fillRect((i / rows | 0) * stepX, (i % rows) * step, side, side);
      });
    };
  }

  /* ---------- the machine ---------- */
  function start(archive) {
    const d = read(archive), list = moments(archive, d), A = Math.floor(d.first[0]), B = decimal(archive.until);
    const paint = withGL(d.cells) || withCanvas(d.cells), index = new Map(d.cells.map((c, i) => [c.s.taid, i]));
    const RUSH = Math.max(SLOW, (d.peak - d.fill) / RISE);
    let y = d.fill, playing = false, visible = false, hold = 0, rush = false, before = 0, grid = null, moment = -1, started = false;
    $("tm-title").textContent = `Every stock in the archive, from ${A} to ${Math.floor(B)}`;
    range.min = A; range.step = "any"; range.max = B;

    function layout() {
      const dpr = Math.min(devicePixelRatio || 1, 2), W = Math.round(canvas.clientWidth * dpr), H = Math.round(canvas.clientHeight * dpr);
      if (!W) return;
      if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H }
      let rows = Math.max(1, Math.floor(H / Math.sqrt(W * H / d.cells.length)));
      while (Math.ceil(d.cells.length / rows) * (H / rows) > W) rows++;
      const stepX = W / Math.ceil(d.cells.length / rows);   // the columns share the width, so that the field is full
      grid = { rows, step: H / rows, stepX, cw: stepX / dpr, ch: H / rows / dpr };
      /* years under the field: where the stocks first seen that year begin */
      let end = -99, html = "";
      const wide = canvas.clientWidth;
      for (const v of [A, 1980, 1983, 1985, 1988, 1990, 1993, 1995, 1997, 2000, 2003, 2006, 2010, 2015, 2020, 2022, 2025]) {
        const x = (count(d.first, v) / grid.rows | 0) * grid.cw;
        if (x < end || x > wide - 38) continue;
        end = x + (html ? 48 : 118);
        html += `<span style="left:${x.toFixed(1)}px">${html ? v : `first seen in ${v}`}</span>`;
      }
      q(".tm-ax").innerHTML = html;
      area();
    }
    /* the number of stocks listed, month by month, behind the slider */
    function area() {
      const svg = $("tm-area"), W = svg.clientWidth, H = 64, N = 240, max = Math.max(...Array.from({ length: N }, (_, i) => listed(A + (B - A) * i / N)));
      const pts = Array.from({ length: N + 1 }, (_, i) => `${(W * i / N).toFixed(1)} ${(H - 2 - (H - 8) * listed(A + (B - A) * i / N) / max).toFixed(1)}`);
      const path = `M0 ${H}L${pts.join("L")}L${W} ${H}Z`, X = v => (v - A) / (B - A) * W;
      svg.innerHTML = `<path class="all" d="${path}"/><path class="past" d="${path}"/>` + list.map(m => `<line class="mk" x1="${X(m.y)}" x2="${X(m.y)}" y1="0" y2="${H}"/>`).join("");
      q(".tm-yr").innerHTML = TA.years(A, B, W < 500 ? 20 : 10);
    }
    /* a stock that ends on the last day is gone when the slider is at the end, as in the text beside it */
    const listed = v => count(d.starts, v, true) - count(d.ends, v, v >= B);

    function draw() {
      if (!grid) return;
      paint(y, grid, canvas.width, canvas.height);
      const year = Math.floor(y), k = (y - A) / (B - A);
      const put = (id, n) => { const t = fmt(n), e = $(id); if (e.textContent !== t) e.textContent = t };
      TA.roll($("tm-year"), year);
      put("tm-on", listed(y));
      put("tm-in", count(d.first, y, true) - count(d.first, year));
      put("tm-out", count(d.last, y, y >= B) - count(d.last, year));
      put("tm-off", count(d.last, y, y >= B));
      const past = q("#tm-area .past");
      if (past) past.style.clipPath = `inset(0 ${(100 - k * 100).toFixed(2)}% 0 0)`;
      if (document.activeElement !== range || playing) range.value = y;
      range.setAttribute("aria-valuetext", `${year}: ${fmt(listed(y))} stocks listed`);
      /* the text waits for the peak while the field fills */
      const m = list.findLastIndex(m => m.y <= (rush && y < d.peak ? d.fill : y) + 1e-6);
      if (m !== moment) tell(m);
    }
    function tell(m) {
      moment = m;
      const it = list[m], panel = $("tm-moment");
      qa("button", $("tm-list")).forEach((b, i) => i === m ? b.setAttribute("aria-current", "true") : b.removeAttribute("aria-current"));
      const here = q("[aria-current]", $("tm-list"));
      if (here) $("tm-list").scrollTo({ left: here.offsetLeft - 60 });
      q(".d", panel).textContent = it ? it.on.slice(0, 4) : ""; q(".t", panel).textContent = it?.head || ""; q(".x", panel).textContent = it?.text || "";
      panel.classList.remove("sw"); void panel.offsetWidth; panel.classList.add("sw");
      ring(it);
    }
    /* show where the stocks of the moment are in the field */
    function ring(it) {
      const word = p => title(p.name).split(" ")[0], same = it?.stocks.length > 1 && word(it.stocks[0]) === word(it.stocks[1]);
      marks.innerHTML = grid && it ? it.stocks.map(p => {
        const i = index.get(p.taid), x = ((i / grid.rows | 0) + .5) * grid.cw, v = (i % grid.rows + .5) * grid.ch;
        return `<div class="mark${x > canvas.clientWidth - 130 ? " left" : ""}" style="left:${x.toFixed(1)}px;top:${v.toFixed(1)}px"><b>${esc(p.ticker)} ${same ? (p.rawTo ? "until " + p.rawTo.slice(0, 4) : "since " + p.from.slice(0, 4)) : esc(word(p))}</b></div>`;
      }).join("") : "";
    }

    function step(now) {
      if (!playing) return;
      const dt = Math.min(.25, (now - before) / 1000);
      before = now;
      if (visible && !document.hidden) {
        const was = moment;
        rush = y >= d.fill && y < d.peak;
        y = Math.min(B, y + dt * (hold > 0 ? HOLD : rush ? RUSH : y < d.fill ? EARLY : SLOW));
        hold -= dt;
        draw();
        if (moment !== was && y >= d.peak) hold = HOLD_FOR;
        if (y >= B) { stop(); play.textContent = "Play again"; return }
      }
      requestAnimationFrame(step);
    }
    function go() {
      if (y >= B - .01) { y = d.fill; moment = -2 }
      playing = started = true; hold = 0; before = performance.now();
      play.textContent = "Pause";
      requestAnimationFrame(step);
    }
    function stop() { playing = false; play.textContent = "Play" }
    /* the browser keeps 15 digits of the slider's value, so its last position can be a hair before B */
    const to = (v, keep) => { stop(); started = true; rush = false; y = v > B - 1e-6 ? B : Math.max(v, A); if (!keep) range.value = y; draw() };
    TA.timeTo = v => { to(v >= Math.floor(B) ? B : v + .5) };

    play.addEventListener("click", () => playing ? stop() : go());
    range.addEventListener("input", () => to(+range.value, true));
    range.addEventListener("keydown", e => {
      const way = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -10, PageUp: 10 }[e.key];
      if (way) { e.preventDefault(); to(y + way) }
    });
    $("tm-list").innerHTML = list.map(m => `<li><button type="button"><b>${m.on.slice(0, 4)}</b>${esc(m.tag)}</button></li>`).join("");
    $("tm-list").addEventListener("click", e => {
      const b = e.target.closest("button");
      if (!b) return;
      const at = list[qa("button", $("tm-list")).indexOf(b)].y;
      to(Math.min(at + .003, Math.floor(at) + .9995));   // just after it, but in the same year
    });

    /* the stock under the pointer */
    const hx = q(".hx", box), hy = q(".hy", box), tip = q(".tip", box);
    const under = e => {
      const r = canvas.getBoundingClientRect(), c = Math.floor((e.clientX - r.left) / grid.cw), l = Math.floor((e.clientY - r.top) / grid.ch);
      const cell = c >= 0 && l >= 0 && l < grid.rows && d.cells[c * grid.rows + l];
      return cell && cell.t[0] <= y ? { s: cell.s, x: (c + .5) * grid.cw, y: (l + .5) * grid.ch, w: r.width, h: r.height } : null;
    };
    const hide = () => { hx.hidden = hy.hidden = tip.hidden = true };
    canvas.addEventListener("pointermove", e => {
      const o = under(e);
      if (!o) { hide(); return }
      hx.hidden = hy.hidden = tip.hidden = false;
      hx.style.left = o.x + "px"; hy.style.top = o.y + "px";
      tip.innerHTML = `<b>${esc(o.s.ticker)}</b>${esc(title(o.s.name))}<br>${day(o.s.from)} to ${o.s.active ? "today" : day(o.s.to)}`;
      tip.style.left = clamp(o.x > o.w - 300 ? o.x - 12 - tip.offsetWidth : o.x + 12, 0, Math.max(0, o.w - tip.offsetWidth)) + "px";
      tip.style.top = (o.y > o.h - 110 ? o.y - 12 - tip.offsetHeight : o.y + 12) + "px";
    });
    canvas.addEventListener("pointerleave", hide);
    canvas.addEventListener("click", e => { const o = under(e); if (o) TA.openTicker(o.s.ticker) });

    layout(); asked ? TA.timeTo(asked) : draw();
    let W = canvas.clientWidth;
    new ResizeObserver(() => { layout(); draw(); if (canvas.clientWidth !== W) { W = canvas.clientWidth; ring(list[moment]) } }).observe(canvas);
    new IntersectionObserver(es => {
      visible = es.at(-1).isIntersecting;
      if (visible && !started) TA.still() ? to(B) : go();
    }, { threshold: .4 }).observe(canvas);
    TA.onMotion(still => { if (still && playing) stop(); draw() });
  }
})();
