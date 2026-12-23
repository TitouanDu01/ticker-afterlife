/* Find a ticker for a company: the free tickers that fit a name, best fit first. */
(() => {
  const { $, esc, pct1, day, title, noDot } = TA;
  const input = $("nm"), say = $("nm-say"), list = $("nm-list"), SHOWN = 6, LONGEST = 4;
  const EMPTY = new Set(["THE", "AND", "OF", "INC", "CORP", "CO", "LTD", "PLC", "LLC", "SA", "AG", "NV", "GROUP", "HOLDING", "HOLDINGS", "COMPANY"]);
  const HOW = { start: "start of the name", initials: "initials", parts: "start of each word", letters: "letters in order" };
  const RANK = { start: 3, initials: 2.6, parts: 2.8, letters: 1 };
  const PLAIN = { Ø: "O", Æ: "AE", Œ: "OE", Ł: "L", Đ: "D", Ð: "D", Þ: "TH" };
  const LOST = "The free tickers could not be loaded. Reload the page to try again.";
  let free = null, archive = null, failed = false;

  const wordsOf = text => {
    const all = text.toUpperCase().replace(/[ØÆŒŁĐÐÞ]/g, c => PLAIN[c]).normalize("NFD").replace(/[\u0300-\u036f'’]/g, "").split(/[^A-Z]+/).filter(Boolean), kept = all.filter(w => !EMPTY.has(w));
    return kept.length ? kept : all;
  };

  /* ticker -> how it fits the name */
  function candidates(words) {
    const found = new Map(), add = (t, how) => { if (t.length > 1 && t.length <= LONGEST && !(RANK[found.get(t)] >= RANK[how])) found.set(t, how) };
    const [first, second = ""] = words;
    for (let n = 2; n <= LONGEST; n++) add(first.slice(0, n), "start");
    if (words.length > 1) add(words.map(w => w[0]).join("").slice(0, LONGEST), "initials");
    for (let i = 1; i < LONGEST; i++) for (let j = 1; i + j <= LONGEST; j++) if (second) add(first.slice(0, i) + second.slice(0, j), i + j > 2 ? "parts" : "initials");
    const rest = (first.slice(1) + second).slice(0, 11);
    for (let i = 0; i < rest.length; i++) for (let j = i + 1; j < rest.length; j++) {
      add(first[0] + rest[i] + rest[j], "letters");
      for (let k = j + 1; k < rest.length; k++) add(first[0] + rest[i] + rest[j] + rest[k], "letters");
    }
    return found;
  }

  /* three or four letters read better than two, and consonants carry a name better than vowels (ABNB, RIVN) */
  const quality = (t, how) => RANK[how] + (t.length > 2 ? .5 : 0) - .25 * (t.slice(1).match(/[AEIOU]/g) || []).length * (how === "letters");

  function find(text) {
    const words = wordsOf(text);
    if (words.join("").length < 2) { say.textContent = "Type a name with at least two letters from A to Z."; list.innerHTML = ""; return }
    if (!free || !archive) { say.textContent = failed ? LOST : "Loading the free tickers."; return }
    const fits = [...candidates(words)], open = fits.filter(([t]) => free.has(t)).sort((a, b) => quality(...b) - quality(...a) || free.get(b[0]).p - free.get(a[0]).p);
    const used = fits.filter(([t, how]) => how !== "letters" && t.length > 2).map(([t, how]) => ({ t, how, now: (archive.byTicker.get(t) || []).find(p => !p.rawTo) })).filter(x => x.now)
      .sort((a, b) => quality(b.t, b.how) - quality(a.t, a.how) || b.t.length - a.t.length)[0];
    const taken = used ? ` ${used.t} is not free: it belongs to ${noDot(title(used.now.name))}.` : "";
    say.textContent = (open.length ? `${open.length === 1 ? "1 free ticker fits" : `${open.length} free tickers fit`} this name${open.length > SHOWN ? `. Here are the ${SHOWN} closest` : ""}.` : "No free ticker in our data fits this name. Try a longer one.") + taken;
    list.innerHTML = open.slice(0, SHOWN).map(([t, how]) => {
      const f = free.get(t);
      return `<li><button type="button" data-t="${esc(t)}"><span class="gt">${esc(t)}</span><span class="how">${HOW[how]}</span><span>Last held by ${esc(title(f.was))}<small>free since ${day(f.freed)}</small></span><span class="ch"><b>${pct1(f.p)}</b> chance that it is taken in 3 months</span></button></li>`;
    }).join("");
  }

  $("nm-form").addEventListener("submit", e => { e.preventDefault(); find(input.value) });
  $("nm-quick").addEventListener("click", e => { const b = e.target.closest("button"); if (b) { input.value = b.textContent; find(b.textContent) } });
  list.addEventListener("click", e => { const b = e.target.closest("button"); if (b) TA.openTicker(b.dataset.t) });
  TA.on("data", a => { archive = a; if (free) find(input.value) });
  TA.on("free", f => { free = f; if (archive) find(input.value) });
  TA.on("fail", ({ what }) => { if (what === "free" || what === "data") { failed = true; say.textContent = LOST } });
  TA.whenNear($("name"), TA.loadFree);
})();
