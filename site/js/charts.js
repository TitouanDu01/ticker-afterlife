/* Pieces shared by the charts: the hover line with its read-out, and the lives of a ticker as bars. */
(() => {
  const { esc, clamp, decimal, title } = TA;

  /* a vertical line that follows the pointer, or the arrow keys.
     read(x, width) -> {x, html}: where the line stands and what it says, or null for nothing */
  TA.cross = (box, label, read, stops = 40) => {
    box.classList.add("cross");
    box.tabIndex = 0; box.setAttribute("role", "group"); box.setAttribute("aria-label", label + " Use the left and right arrow keys to read the values.");
    const line = document.createElement("i"), out = document.createElement("div");
    line.className = "cx"; out.className = "cr"; line.hidden = out.hidden = true;
    out.setAttribute("aria-live", "polite");
    let at = 0;
    const show = x => {
      const W = box.clientWidth, r = read(clamp(x, 0, W), W);
      if (!line.isConnected) box.append(line, out);   // the chart may have been drawn again
      line.hidden = out.hidden = !r;
      if (!r) return;
      at = r.x;
      line.style.left = r.x + "px";
      if (out.innerHTML !== r.html) out.innerHTML = r.html;
      const w = out.offsetWidth;
      out.style.left = clamp(r.x + 10 + w > W ? r.x - 10 - w : r.x + 10, 0, Math.max(0, W - w)) + "px";
    };
    const hide = () => { line.hidden = out.hidden = true };
    box.addEventListener("pointermove", e => show(e.clientX - box.getBoundingClientRect().left));
    box.addEventListener("pointerdown", e => show(e.clientX - box.getBoundingClientRect().left));
    box.addEventListener("pointerleave", hide);
    box.addEventListener("blur", hide);
    box.addEventListener("keydown", e => {
      const way = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      if (!way) return;
      e.preventDefault();
      show(line.hidden ? (way > 0 ? 0 : box.clientWidth) : at + way * box.clientWidth / (typeof stops === "function" ? stops() : stops));
    });
  };

  /* the periods of a ticker, one group per holder, in order */
  TA.byOwner = ps => {
    const m = new Map();
    for (const p of ps) m.set(p.taid, [...(m.get(p.taid) || []), p]);
    return [...m.values()];
  };
  const place = (y, a, b) => clamp((y - a) / (b - a) * 100, 0, 100);
  TA.lanes = (groups, a, b) => groups.map((g, i) => {
    const last = g[g.length - 1];
    const bars = g.map(p => { const l = place(decimal(p.from), a, b), r = p.rawTo ? place(decimal(p.rawTo), a, b) : 100; return `<i style="left:${l.toFixed(2)}%;width:${Math.max(.6, r - l).toFixed(2)}%;--i:${i}"></i>` }).join("");
    return `<div class="lane1 ${last.rawTo ? "x" : ""}"><span class="co">${esc(title(last.name))}</span><span class="yy">${g[0].from.slice(0, 4)} to ${last.rawTo ? last.rawTo.slice(0, 4) : "now"}</span><span class="trk">${bars}</span></div>`;
  }).join("");
  /* years written under a track */
  TA.years = (a, b, every) => {
    let out = "";
    for (let y = Math.ceil(a / every) * every; y < b - every * .3; y += every) out += `<span style="left:${place(y, a, b).toFixed(2)}%">${y}</span>`;
    return out;
  };
})();
