/* The archive: main counts and the notes on coverage. */
(() => {
  const { $, q, fmt, day, owners } = TA;

  TA.on("data", archive => {
    counts(archive);
    notes(archive);
  });
  TA.on("fail", ({ what, error }) => {
    if (what !== "data") return;
    $("built").textContent = location.protocol === "file:" ? "The archive could not be loaded. Open the page through a local web server." : "The archive could not be loaded. Reload the page, or try again later.";
    $("pick-say").textContent = $("tk-say").textContent = q(".lv-n").textContent = $("st-in").textContent = "The archive could not be loaded.";
    console.warn(error);
  });

  function counts({ periods, stocks, byTicker, until, built }) {
    let gone = 0, reused = 0;
    for (const s of stocks.values()) if (!s.active) gone++;
    for (const ps of byTicker.values()) if (owners(ps) > 1) reused++;
    TA.setWhenSeen($("n-stocks"), fmt(stocks.size));
    TA.setWhenSeen($("n-periods"), fmt(periods.length));
    TA.setWhenSeen($("n-dead"), Math.round(100 * gone / stocks.size) + "%");
    TA.setWhenSeen($("n-reused"), fmt(reused));
    $("bar-when").textContent = `Data up to ${day(until)}`;
    $("dl-when").textContent = `Stock history up to ${day(until)}.`;
    $("built").textContent = `Stock history up to ${day(until)}. Page built on ${day(built)}.`;
  }

  function notes({ periods, byTicker, until }) {
    const listed = y => { const d = `${y}-06-30`, s = new Set(); for (const p of periods) if (p.from <= d && p.to >= d) s.add(p.taid); return fmt(Math.round(s.size / 100) * 100) };
    const ended = periods.filter(p => p.rawTo), unknown = ended.filter(p => p.ended === "ended_reason_unknown").length, texas = periods.filter(p => p.active && p.ex === "TXSE").length;
    $("coverage-note").textContent = `The archive has most stocks from the mid-1990s on, some of them in the late 1980s and few before: about ${listed(1985)} stocks tracked in 1985, ${listed(1990)} in 1990, ${listed(1995)} in 1995. For about ${Math.round(100 * unknown / ended.length)}% of the periods that ended, no source says why, so the reason is marked as unknown. Mergers are not told apart from other delistings.${texas ? ` ${texas} stocks that moved to the Texas exchange (TXSE) in 2026 still count as listed.` : ""}`;
    /* the known error on Sprint, shown as long as it is in the data */
    if ((byTicker.get("S") || []).some(p => p.rawTo === "2020-01-02"))
      $("s-example").textContent = "Example: the data ends Sprint's S on 2 January 2020, the real last day is 1 April 2020.";
  }
})();
