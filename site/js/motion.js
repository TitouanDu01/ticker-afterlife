/* Motion: the button that turns it off, frames that draw themselves, numbers that run, moving between
   sections, and the place of the reader in the top bar.
   TA.still() says whether motion is off, TA.onMotion(fn) runs on each change. */
(() => {
  const { $, q, qa, fmt } = TA;
  const root = document.documentElement;
  const ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZ", anyLetter = () => ABC[Math.random() * 26 | 0];

  /* ---------- motion switch ---------- */
  const button = $("motion"), listeners = [];
  let saved = null;
  try { saved = localStorage.getItem("motion") } catch (e) { /* storage blocked: follow the system setting */ }
  let still = saved ? saved === "off" : matchMedia("(prefers-reduced-motion: reduce)").matches;
  function setStill(v) {
    still = v;
    root.classList.toggle("still", v);
    button.classList.toggle("off", v);
    button.setAttribute("aria-label", v ? "Play motion" : "Pause motion");
    q("span", button).textContent = v ? "Play motion" : "Pause motion";
    listeners.forEach(fn => fn(v));
  }
  button.addEventListener("click", () => {
    setStill(!still);
    try { localStorage.setItem("motion", still ? "off" : "on") } catch (e) { /* not saved, still works */ }
  });
  TA.still = () => still;
  TA.onMotion = fn => listeners.push(fn);
  setStill(still);

  /* ---------- frames that draw themselves when they come on screen ---------- */
  const frames = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { frames.unobserve(e.target); e.target.classList.add("drawn") }
  }), { rootMargin: "0px 0px -15% 0px" });
  qa(".panel,.tiles,#tr-steps").forEach(e => frames.observe(e));

  /* what is off screen stops moving */
  const away = new IntersectionObserver(es => es.forEach(e => e.target.classList.toggle("away", !e.isIntersecting)), { rootMargin: "120px" });
  away.observe($("live"));

  /* ---------- numbers ---------- */
  /* write a value: the figure runs from the old one to the new one, then lights up for a moment */
  const running = new WeakMap();
  TA.set = (el, text) => {
    text = String(text);
    const now = el.dataset.v ?? "", parts = s => s.match(/^([\d,]+)(%?)$/);
    if (now === text) return;
    el.dataset.v = text;
    cancelAnimationFrame(running.get(el));
    const a = parts(now), b = parts(text);
    if (still || !b) { el.textContent = text; return }
    const from = a ? +a[1].replace(/,/g, "") : 0, to = +b[1].replace(/,/g, ""), t0 = performance.now(), long = a ? 420 : 1100;
    const step = t => {
      const k = Math.min(1, Math.max(0, (t - t0) / long));
      el.textContent = fmt(Math.round(from + (to - from) * (1 - (1 - k) ** 3))) + b[2];
      if (k < 1) { running.set(el, requestAnimationFrame(step)); return }
      el.classList.remove("flash"); void el.offsetWidth; el.classList.add("flash");
    };
    step(t0);
  };
  /* the same, but only once the figure can be seen */
  TA.setWhenSeen = (el, text) => {
    const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); TA.set(el, text) } });
    io.observe(el);
  };

  /* replay the drawing animation of a chart after its content changed */
  TA.redraw = svg => {
    if (!svg || still) return;
    svg.classList.remove("draw"); void svg.getBoundingClientRect(); svg.classList.add("draw");
  };
  /* a code that settles letter by letter, like a departure board */
  const settle = el => {
    const to = el.dataset.to || (el.dataset.to = el.textContent), t0 = performance.now();
    if (still) return;
    (function step(t) {
      const n = Math.floor((t - t0) / 60);
      if (n >= to.length + 2) { el.textContent = to; return }
      el.textContent = [...to].map((c, i) => i < n - 1 ? c : anyLetter()).join("");
      requestAnimationFrame(step);
    })(t0);
  };
  const settling = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { settling.unobserve(e.target); settle(e.target) } }), { threshold: .6 });
  TA.settleWhenSeen = els => els.forEach(e => settling.observe(e));

  /* ---------- moving between sections ---------- */
  /* the page glides to a section. The goal is read again at each frame, because the blocks above can change
     height, and any gesture of the reader stops it */
  let gliding = 0;
  const glide = el => {
    cancelAnimationFrame(gliding);
    const css = getComputedStyle(el), room = parseFloat(getComputedStyle(root).scrollPaddingTop) + (parseFloat(css.scrollMarginTop) || 0);
    const goal = () => Math.min(root.scrollHeight - innerHeight, Math.max(0, scrollY + el.getBoundingClientRect().top - room));
    const from = scrollY, t0 = performance.now(), long = Math.min(1150, 420 + Math.abs(goal() - from) * .09);
    const step = t => {
      const k = Math.min(1, Math.max(0, (t - t0) / long)), e = k < .5 ? 8 * k ** 4 : 1 - (-2 * k + 2) ** 4 / 2;
      scrollTo({ top: from + (goal() - from) * e, behavior: "instant" });
      if (k < 1) gliding = requestAnimationFrame(step);
    };
    step(t0);
  };
  for (const e of ["wheel", "touchstart", "keydown", "pointerdown"]) addEventListener(e, ev => { if (!ev.repeat) cancelAnimationFrame(gliding) }, { passive: true });   // a key held down is one gesture
  let moved = false;   // the reader has scrolled or clicked
  /* entries of the history written by the page. An address typed by the reader has no such mark */
  const OURS = { ours: true };
  TA.address = hash => history.replaceState(OURS, "", hash);
  TA.address(location.href);
  /* the place of the reader: a section and the distance to its top, because the blocks above can change height */
  const top = el => el.getBoundingClientRect().top;
  const place = () => { const el = qa("main>section").filter(s => top(s) <= innerHeight / 2).pop(); return el ? { id: el.id, far: -top(el) } : null };
  const restore = () => {
    if (!history.state?.ours) return;   // typed by hand: the browser goes to the section
    cancelAnimationFrame(gliding);
    const at = history.state.at, id = location.hash.slice(1), el = $(at ? at.id : id.startsWith("t=") ? "lookup" : id || "cover");
    TA.drawAll();
    if (at && el) scrollTo(0, scrollY + top(el) + at.far); else el?.scrollIntoView({ behavior: "auto" });
  };
  history.scrollRestoration = "manual";
  addEventListener("popstate", () => setTimeout(restore));                     // after the look-up has changed its ticker
  addEventListener("pagehide", () => { history.scrollRestoration = "auto" });   // a reload keeps its place
  addEventListener("pageshow", () => { history.scrollRestoration = "manual" });
  /* hash: what the address bar shows afterwards, #id by default */
  TA.go = (id, hash = "#" + id) => {
    const el = $(id);
    if (!el) return;
    TA.drawAll();
    /* before the page moves, so that the back button returns to the same place */
    if (location.hash !== hash) {
      history.replaceState({ ...OURS, at: place() }, "");
      history.pushState(OURS, "", hash);
    }
    still ? el.scrollIntoView({ behavior: "auto" }) : glide(el);
    moved = false;
    /* move the keyboard focus too */
    el.tabIndex = -1; el.focus({ preventScroll: true });
  };
  document.addEventListener("click", e => {
    const a = e.target.closest('#bar a[href^="#"],a[data-go]');
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    TA.go(a.hash.slice(1));
  });

  /* ---------- link to a section: the page grows while the data load, so go back to it ---------- */
  for (const e of ["wheel", "touchstart", "keydown", "pointerdown"]) addEventListener(e, () => { moved = true }, { passive: true });
  const land = () => {
    const id = location.hash.slice(1), el = id && !id.startsWith("t=") && $(id);
    if (!el || moved) return;   // the reader has already moved
    TA.drawAll();
    el.scrollIntoView({ behavior: "auto" });
  };
  for (const name of ["data", "watch", "duel", "tried", "free"]) TA.on(name, () => setTimeout(land));

  /* ---------- top bar: current section and progress ---------- */
  const links = qa("#bar nav a"), bar = $("bar");
  const here = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    for (const a of links) {
      const on = a.hash === "#" + e.target.id;
      a.classList.toggle("on", on);
      on ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current");
      if (on) a.parentElement.scrollTo({ left: a.offsetLeft - 60 });
    }
  }), { rootMargin: "-45% 0px -50% 0px" });
  qa("main>section").forEach(s => here.observe(s));

  let queued = false;
  addEventListener("scroll", () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {
      queued = false;
      bar.style.setProperty("--p", (scrollY / Math.max(1, root.scrollHeight - innerHeight)).toFixed(4));
    });
  }, { passive: true });
})();
