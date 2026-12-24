/* Command line of the top bar: a ticker, a company or a function, with suggestions, and the help window. */
(() => {
  const { $, q, qa, esc, title, owners } = TA;
  const input = $("cmd-in"), list = $("cmd-list"), help = $("help"), SHOWN = 8;
  let archive = null, options = [], at = 0;

  const click = (id, value, go) => { $(id).value = value; $(go).requestSubmit ? $(go).requestSubmit() : $(go).click() };
  /* code -> [section, what it does, what to do with the words after it] */
  const FUNCTIONS = {
    HOME: ["cover", "Back to the first screen"],
    TIME: ["time", "The market year by year", arg => { if (/^\d{4}$/.test(arg)) TA.timeTo(+arg) }],
    WHY: ["lives", "Three companies used the ticker S"],
    ABOUT: ["numbers", "What the archive holds and where it comes from"],
    LOOK: ["lookup", "Who held a ticker", arg => { if (arg) TA.openTicker(arg) }],
    LIST: ["build", "Make a stock list", years],
    CHECK: ["check", "Check your own tickers and dates", arg => { if (arg) { $("chk").value = arg.replace(/\s+/, ", "); $("chk-go").click() } }],
    NEXT: ["watch", "Free tickers most likely to be taken"],
    NAME: ["name", "Find a ticker for a company", arg => { if (arg) click("nm", arg, "nm-form") }],
    MODEL: ["model", "Tests of the model, and a game against it"],
    DATA: ["use", "Download the files"],
    HELP: [null, "How to use this line", () => help.showModal()],
  };
  function years(arg) {
    const [a, b = a] = (arg.match(/\b\d{4}\b/g) || []).slice(0, 2).sort();
    if (!a || !archive) return;
    /* years cut by the first or last day of the data are shortened, years outside get the message of the tool */
    const outside = b + "-12-31" < archive.first || a + "-01-01" > archive.until;
    const inside = d => outside ? d : d < archive.first ? archive.first : d > archive.until ? archive.until : d;
    $("d-from").value = inside(a + "-01-01"); $("d-to").value = inside(b + "-12-31");
    $("d-to").dispatchEvent(new Event("change"));
  }

  /* ---------- what a line means ---------- */
  const func = (code, arg = "") => ({
    code, text: FUNCTIONS[code][1] + (arg && FUNCTIONS[code][2] && code !== "HELP" ? `: ${arg}` : ""), kind: "function",
    run() { const [id, , fn] = FUNCTIONS[code]; if (id) TA.go(id); fn?.(arg) },
  });
  const ticker = t => {
    const ps = archive.byTicker.get(t), live = ps.find(p => !p.rawTo), last = live || ps[ps.length - 1], n = owners(ps);
    return { code: t, text: title(last.name), kind: n > 1 ? `${n} holders` : live ? "listed" : "gone", tone: live ? "live" : "gone", run: () => TA.openTicker(t) };
  };
  const onDay = (t, d) => ({ code: t, text: `Who held it on ${TA.day(d)}`, kind: "check", run() { TA.go("check"); $("chk").value = `${t}, ${d}`; $("chk-go").click() } });

  const realDay = d => { const x = new Date(d + "T00:00:00Z"); return !isNaN(x) && x.toISOString().startsWith(d) };

  function read(text) {
    const line = text.trim().replace(/\s+/g, " "), up = line.toUpperCase(), [first, ...rest] = up.split(" ");
    if (!line) return ["TIME", "LOOK", "LIST", "CHECK", "NEXT", "NAME", "MODEL", "HELP"].map(c => func(c));
    const found = [], add = o => { if (!found.some(x => x.code === o.code && (x.kind === "function") === (o.kind === "function"))) found.push(o) };
    if (FUNCTIONS[first]) add(func(first, line.slice(first.length).trim()));
    if (/^(19|20)\d\d$/.test(up)) add(func("TIME", up));
    if (!archive) return found;
    const has = t => archive.byTicker.has(t);
    const [, t, d] = up.match(/^([A-Z][A-Z.\-/]*)[ ,]+(\d{4}-\d\d-\d\d)$/) || [];
    if (t && realDay(d)) add(onDay(t, d));
    const spaced = up.replace(/[-\/ ]/g, ".");   // BRK B too
    if (rest.length === 1 && has(spaced)) add(ticker(spaced));
    if (!rest.length) {
      const dotted = up.replace(/[-\/]/g, ".");   // BRK-B and BRK/B are BRK.B here
      if (has(up)) add(ticker(up)); else if (has(dotted)) add(ticker(dotted));
      for (const code of Object.keys(FUNCTIONS)) if (code.startsWith(up)) add(func(code));
      /* tickers that start the same way: the shortest first, then those with the most holders */
      const near = [...archive.byTicker.keys()].filter(t => t !== up && t.startsWith(up)).sort((a, b) => a.length - b.length || owners(archive.byTicker.get(b)) - owners(archive.byTicker.get(a)));
      near.slice(0, up.length > 1 ? 3 : 2).forEach(t => add(ticker(t)));
    }
    if (up.length > 2) companies(up).forEach(p => add({ ...ticker(p.ticker), text: title(p.name), kind: p.rawTo ? `until ${p.rawTo.slice(0, 4)}` : "listed", tone: p.rawTo ? "gone" : "live" }));
    if (!found.length) add({ code: up.slice(0, 8), text: "No match. Enter opens Look up", kind: "", run: () => TA.openTicker(line) });
    return found.slice(0, SHOWN);
  }
  /* names are compared without dots and apostrophes: Mr Rooter finds MR. ROOTER, Macys finds Macy's */
  const plain = name => name.toUpperCase().replace(/['’.]/g, "");
  /* periods of the companies whose name holds the text, those still listed first, one per ticker */
  function companies(text) {
    const hits = [], up = plain(text);
    if (!up.trim()) return hits;
    for (const p of archive.periods) {
      const i = p.key.indexOf(up);
      if (i === 0 || (i > 0 && p.key[i - 1] === " ")) hits.push([(i ? 2 : 0) + (p.rawTo ? 1 : 0), p.key.length, p]);
    }
    const first = new Map();
    for (const [, , p] of hits.sort((a, b) => a[0] - b[0] || a[1] - b[1])) if (!first.has(p.ticker)) first.set(p.ticker, p);
    return [...first.values()].slice(0, 5);
  }

  TA.byName = text => archive && text.length > 2 ? companies(text) : [];

  /* ---------- the list ---------- */
  function show() {
    options = read(input.value); at = 0;
    list.innerHTML = options.map((o, i) => `<li role="option" id="cmd-${i}" class="${o.tone || ""}" aria-selected="${!i}"><b>${esc(o.code)}</b><span>${esc(o.text)}</span><small>${esc(o.kind)}</small></li>`).join("");
    list.hidden = !options.length;
    input.setAttribute("aria-expanded", !list.hidden);
    mark();
  }
  function mark() {
    qa("li", list).forEach((li, i) => li.setAttribute("aria-selected", i === at));
    options.length && !list.hidden ? input.setAttribute("aria-activedescendant", "cmd-" + at) : input.removeAttribute("aria-activedescendant");
  }
  function close() { list.hidden = true; input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant") }
  function run(o) {
    const text = input.value.trim();
    close(); input.value = ""; input.blur();
    if (o) o.run(); else if (text) TA.openTicker(text);   // unknown: the look-up explains why nothing is found
  }

  input.addEventListener("focus", show);
  input.addEventListener("input", show);
  input.addEventListener("blur", () => setTimeout(() => { if (document.activeElement !== input) close() }, 120));
  input.addEventListener("keydown", e => {
    if (e.key === "Escape") { e.preventDefault(); input.value = ""; close(); input.blur() }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (list.hidden) { show(); return }
      at = (at + (e.key === "ArrowDown" ? 1 : -1) + options.length) % options.length;
      mark();
    }
  });
  list.addEventListener("pointerdown", e => e.preventDefault());   // keep the focus in the field
  list.addEventListener("click", e => { const li = e.target.closest("li"); if (li) run(options[[...list.children].indexOf(li)]) });
  $("cmd").addEventListener("submit", e => {
    e.preventDefault();
    if (!input.value.trim() && !at) { input.focus(); return }
    run(options[at]);
  });
  addEventListener("keydown", e => {
    if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.("input:not([type=range]):not([type=checkbox]),textarea,select")) return;
    e.preventDefault();
    if (help.open) help.close();
    input.focus();
  });

  /* ---------- help ---------- */
  $("help-open").addEventListener("click", () => help.showModal());
  $("help-close").addEventListener("click", () => help.close());
  help.addEventListener("click", e => {
    const b = e.target.closest("[data-cmd]");
    if (e.target === help) help.close();   // a click outside the window
    if (!b) return;
    help.close();
    read(b.dataset.cmd)[0]?.run();
  });

  TA.on("data", a => {
    archive = a;
    for (const p of a.periods) p.key = plain(title(p.name));
    if (document.activeElement === input) show();
  });
})();
