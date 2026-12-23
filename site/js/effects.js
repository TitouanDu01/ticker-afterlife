/* Effects: the field of reused tickers behind the page, the flaps of the first screen, years that roll like
   a meter, and the light that follows the pointer. Everything moves with transform and opacity only, and
   stops when motion is off. */
(() => {
  const { $, q, qa, owners } = TA;
  const root = document.documentElement, fine = matchMedia("(hover: hover) and (pointer: fine)").matches;
  const pick = list => list[Math.random() * list.length | 0];

  /* ---------- one loop for everything that follows something ---------- */
  const tasks = new Set();
  let looping = false, last = 0;
  const loop = now => {
    const dt = Math.min(.05, (now - last) / 1000);
    last = now;
    for (const t of [...tasks]) if (!t(dt, now)) tasks.delete(t);
    looping = tasks.size > 0;
    if (looping) requestAnimationFrame(loop);
  };
  const run = task => { tasks.add(task); if (!looping) { looping = true; last = performance.now(); requestAnimationFrame(loop) } };
  const toward = (a, b, dt, speed) => a + (b - a) * (1 - Math.exp(-dt * speed));

  /* ---------- years that roll ---------- */
  const DIGITS = "01234567890".split("").join("\n"), meters = new WeakMap();
  TA.roll = (el, value) => {
    let m = meters.get(el);
    if (!m) {
      const n = String(value).length;
      el.innerHTML = `<span class="sr"></span><span class="od" aria-hidden="true">${`<i><b>${DIGITS}</b></i>`.repeat(n)}</span>`;
      m = { at: value, to: value, says: el.firstChild, cols: qa("b", el) };
      m.put = () => {
        let carry = 0;   // a digit turns while the one on its right goes from 9 to 0
        for (let i = m.cols.length - 1, unit = 1; i >= 0; i--, unit *= 10) {
          const v = i === m.cols.length - 1 ? m.at % 10 : Math.floor(m.at / unit) % 10 + carry;
          carry = Math.max(0, v - 9);
          m.cols[i].style.transform = `translate3d(0,${-v}em,0)`;
        }
      };
      m.task = dt => {
        m.at = toward(m.at, m.to, dt, 11);
        const there = Math.abs(m.to - m.at) < .004;
        if (there) m.at = m.to;
        m.put();
        return !there;
      };
      meters.set(el, m);
      m.says.textContent = value; m.put();
      return;
    }
    if (m.to === value) return;
    m.to = value; m.says.textContent = value;
    if (TA.still()) { m.at = value; m.put() } else run(m.task);
  };

  /* ---------- flaps: each one turns through a few letters before the right one ---------- */
  const ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZ", TURN = 105;
  TA.flaps = (box, text) => {
    const was = qa("i", box).map(i => i.dataset.c);
    box.innerHTML = [...text].map(() => `<i><b class="u"></b><b class="d"></b><b class="u f"></b><b class="d f"></b></i>`).join("");
    qa("i", box).forEach((flap, i) => {
      const [up, down, falls, lands] = flap.children, to = text[i], turns = TA.still() ? [] : [...Array(2 + i * 2)].map(() => pick(ABC));
      flap.dataset.c = to;
      let now = was[i] || " ";
      const set = (...els) => c => els.forEach(e => { e.textContent = c });
      set(up, down, falls, lands)(turns.length ? now : to);
      const next = () => {
        if (!turns.length && now === to || !flap.isConnected) return;
        const c = turns.length ? turns.shift() : to, long = turns.length ? TURN : TURN * 2.2;
        falls.textContent = now; up.textContent = c; lands.textContent = c;
        falls.animate([{ transform: "rotateX(0)", filter: "brightness(1)" }, { transform: "rotateX(-90deg)", filter: "brightness(.35)" }], { duration: long / 2, easing: "ease-in", fill: "forwards" });
        lands.animate([{ transform: "rotateX(90deg)", filter: "brightness(1.7)" }, { transform: "rotateX(0)", filter: "brightness(1)" }], { duration: long / 2, delay: long / 2, easing: "ease-out", fill: "both" })
          .finished.then(() => { down.textContent = c; now = c; next() }, () => { });
      };
      if (!TA.still()) next();
    });
  };

  /* ---------- the field: tickers that had several owners, lit around the pointer ---------- */
  const field = document.createElement("div");
  field.id = "field"; field.setAttribute("aria-hidden", "true");
  field.innerHTML = `<canvas></canvas><div class="lamp"><canvas></canvas></div>`;
  document.body.prepend(field);
  const [dim, lit] = qa("canvas", field), lamp = q(".lamp", field), CW = 92, CH = 40, R = 300;
  let codes = [], cells = [], W = 0, H = 0;
  const colour = { rest: "#FFB02E", left: "#FF6F61", taken: "#4FD487" };
  function write(c) {
    for (const [cv, ink] of [[dim, c.state === "rest" ? "#1C160B" : c.state === "left" ? "#4A1F1A" : "#17472C"], [lit, colour[c.state]]]) {
      const g = cv.getContext("2d");
      g.clearRect(c.x, c.y, CW, CH);
      g.fillStyle = ink; g.fillText(c.text, c.x + 10, c.y + CH / 2);
    }
  }
  function lay() {
    if (!codes.length || (W === innerWidth && H >= innerHeight)) return;
    const kept = W === innerWidth ? cells : [];   // a phone hides its address bar: same field, a few rows more
    W = innerWidth; H = innerHeight + (fine ? 0 : 120);
    const k = Math.min(devicePixelRatio || 1, 1.5);
    for (const cv of [dim, lit]) {
      cv.width = W * k; cv.height = H * k; cv.style.width = W + "px"; cv.style.height = H + "px";
      const g = cv.getContext("2d");
      g.scale(k, k); g.font = `600 21px ${getComputedStyle(root).getPropertyValue("--cond")}`; g.textBaseline = "middle";
    }
    cells = [...kept];
    for (let y = kept.length ? kept.at(-1).y + CH : 0; y < H; y += CH) for (let x = 0; x < W; x += CW) cells.push({ x, y, text: pick(codes), state: "rest" });
    cells.forEach(write);
  }
  /* now and then a ticker loses its owner, stays empty, then goes to the next one */
  function handOver() {
    if (TA.still() || document.hidden || !cells.length) return;
    const c = pick(cells);
    if (c.state !== "rest") return;
    c.state = "left"; write(c);
    setTimeout(() => { c.state = "taken"; write(c) }, 1100);
    setTimeout(() => { c.state = "rest"; c.text = pick(codes); write(c) }, 2600);
  }
  let px = innerWidth * .3, py = innerHeight * .4, lx = px, ly = py, moved = -1e9;
  const light = (dt, now) => {
    /* nobody moves the pointer: the lamp walks alone on the first screen and rests further down */
    if (TA.still() || (now - moved > 4000 && scrollY > innerHeight)) return false;
    if (now - moved > 4000) { px = innerWidth * (.5 + .42 * Math.sin(now / 5200)); py = innerHeight * (.5 + .38 * Math.sin(now / 3700 + 1)) }
    lx = toward(lx, px, dt, now - moved > 4000 ? 1.2 : 7); ly = toward(ly, py, dt, now - moved > 4000 ? 1.2 : 7);
    lamp.style.transform = `translate3d(${lx - R}px,${ly - R}px,0)`;
    lit.style.transform = `translate3d(${R - lx}px,${R - ly}px,0)`;
    return true;
  };
  const wake = () => { if (codes.length && !TA.still()) run(light) };
  addEventListener("scroll", () => { if (scrollY <= innerHeight) wake() }, { passive: true });
  TA.on("data", a => {
    codes = [...a.byTicker].filter(([t, ps]) => t.length > 1 && t.length < 6 && owners(ps) > 1).map(([t]) => t);
    lay(); field.classList.add("on");
    setInterval(handOver, 160);
    run(light);
  });
  addEventListener("resize", () => { clearTimeout(lay.later); lay.later = setTimeout(lay, 200) });

  /* ---------- light under the pointer ---------- */
  if (fine) {
    let card = null, ev = null, waiting = false;
    const board = q(".lv-t"), live = $("live");
    let rx = 0, ry = 0, tx = 0, ty = 0;
    const tilt = dt => {
      rx = toward(rx, tx, dt, 8); ry = toward(ry, ty, dt, 8);
      board.style.transform = `perspective(900px) rotateX(${rx.toFixed(3)}deg) rotateY(${ry.toFixed(3)}deg)`;
      return Math.abs(rx - tx) + Math.abs(ry - ty) > .01;
    };
    const lean = (a, b) => { tx = a; ty = b; run(tilt) };
    live.addEventListener("pointerleave", () => lean(0, 0));
    addEventListener("pointermove", e => {
      ev = e; px = e.clientX; py = e.clientY; moved = performance.now();
      wake();
      if (waiting || TA.still()) return;
      waiting = true;
      requestAnimationFrame(() => {
        waiting = false;
        const el = ev.target.closest?.(".panel,.tiles,.wall,.pickt");
        if (card && card !== el) card.classList.remove("lit-up");
        card = el;
        if (!el) return;
        const r = el.getBoundingClientRect();
        el.style.setProperty("--mx", ev.clientX - r.left + "px"); el.style.setProperty("--my", ev.clientY - r.top + "px");
        el.classList.add("lit-up");
        if (el === live) lean(-9 * ((ev.clientY - r.top) / r.height - .5), 12 * ((ev.clientX - r.left) / r.width - .5));
      });
    }, { passive: true });
  }

  /* ---------- titles that print when they come on screen ---------- */
  const seen = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { seen.unobserve(e.target); e.target.classList.add("seen") } }), { rootMargin: "0px 0px -6% 0px" });
  qa(".scene .fn").forEach(e => seen.observe(e));
  /* charts are ready before they are seen: draw them again at that moment */
  const charts = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { charts.unobserve(e.target); TA.redraw(e.target.matches("svg") ? e.target : q("svg", e.target)) }
  }), { threshold: .4 });
  [$("tl"), $("chart")].forEach(e => e && charts.observe(e));
  const h1 = q("h1");
  h1.innerHTML = h1.textContent.split(" ").map((w, i) => `<span class="w"><span style="--i:${i}">${w}</span></span>`).join(" ");

  /* ---------- the mark of the current section slides along the menu ---------- */
  const nav = q("#bar nav"), mark = document.createElement("i");
  mark.className = "at"; mark.setAttribute("aria-hidden", "true"); nav.prepend(mark);
  const place = () => {
    const a = q("a.on", nav);
    mark.style.opacity = a ? 1 : 0;
    if (a) { mark.style.transform = `translate3d(${a.offsetLeft}px,0,0)`; mark.style.width = a.offsetWidth + "px" }
  };
  new MutationObserver(place).observe(nav, { subtree: true, attributes: true, attributeFilter: ["class"] });
  addEventListener("resize", place); place();

  TA.onMotion(still => { if (!still) wake() });
})();
