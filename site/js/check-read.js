/* Reads the table a visitor gives to "Check your data": from bytes to text, to cells, to tickers and dates.
   Nothing here touches the page, so tests/test_check_read.py can run this file alone with node. */
TA.sheet = (() => {
  const SAMPLE = 400, HEAD_ROWS = 15, MAX_CELL = 20000;
  const MISSING = /^(|na|n\.?a\.?|#?n\/a|#n\/a n\/a|nan|<na>|nat|null|none|nil|missing|-+|\.|\?|#(ref|value|null)!|#name\?)$/i;
  const missing = c => MISSING.test(c);
  const isNumber = c => /^[-+(]?[$€£]?\s?\d*[.,]?\d[\d., ]*(e[-+]?\d+)?\s?%?\)?$/i.test(c);
  const plain = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");

  /* ---------- from bytes to text ---------- */
  const SIGNS = [
    [[0x50, 0x4B, 3, 4], "is an Excel workbook or a zip file, not a text file. In Excel, choose Save as, then CSV, and open the CSV here. Or copy the cells in Excel and paste them in the box."],
    [[0xD0, 0xCF, 0x11, 0xE0], "is an old Excel workbook. In Excel, choose Save as, then CSV, and open the CSV here. Or copy the cells in Excel and paste them in the box."],
    [[0x89, 0x50, 0x4E, 0x47], "is a picture. Open the table itself, saved as CSV."],
    [[0xFF, 0xD8, 0xFF], "is a picture. Open the table itself, saved as CSV."],
    [[0x47, 0x49, 0x46, 0x38], "is a picture. Open the table itself, saved as CSV."],
    [[0x25, 0x50, 0x44, 0x46], "is a PDF. Copy the table into Excel and save it as CSV."],
    [[0x1F, 0x8B], "is compressed. Unzip it first, then open the CSV."],
    [[0x50, 0x41, 0x52, 0x31], "is a Parquet file. Save it as CSV first, for example with to_csv in pandas."],
  ];

  /* {text} or {problem} */
  function decode(bytes) {
    if (!bytes.length) return { problem: "is empty." };
    const sign = SIGNS.find(([s]) => s.every((b, i) => bytes[i] === b));
    if (sign) return { problem: sign[1] };
    const as = (code, strict) => new TextDecoder(code, { fatal: !!strict }).decode(bytes);
    if (bytes[0] === 0xFF && bytes[1] === 0xFE) return { text: as("utf-16le") };
    if (bytes[0] === 0xFE && bytes[1] === 0xFF) return { text: as("utf-16be") };
    const head = bytes.subarray(0, 2000), zeros = [0, 0];
    head.forEach((b, i) => { if (!b) zeros[i % 2]++ });
    if (zeros[1] > head.length / 5 && zeros[0] < zeros[1] / 5) return { text: as("utf-16le") };
    if (zeros[0] > head.length / 5 && zeros[1] < zeros[0] / 5) return { text: as("utf-16be") };
    if (head.filter(b => b < 9 || b > 13 && b < 32).length > head.length / 100) return { problem: "is not a text file. Save the table as CSV first." };
    let text;
    try { text = as("utf-8", true) } catch { text = as("windows-1252") }
    if (/^\s*(<!doctype|<html|<\?xml)/i.test(text)) return { problem: "is a web page, not a table. Open it in Excel, choose Save as, then CSV, and open the CSV here." };
    if (/^\s*(\{|\[\s*[[{])/.test(text)) return { problem: "is a JSON file. Save the table as CSV first, for example with to_csv in pandas." };
    return { text };
  }

  /* ---------- from text to rows of cells ---------- */
  const SPLITS = { "  ": /\s{2,}|\t/, " ": /\s+/ };
  /* one record that has quotes: "a, b" is one cell, "" is a quote, and a cell can run over several lines */
  function quoted(text, at, sep) {
    const cells = [];
    for (let i = at; ;) {
      while (text[i] === " ") i++;
      let cell = "";
      if (text[i] === '"') {
        let end = i + 1;
        while ((end = text.indexOf('"', end)) >= 0 && text[end + 1] === '"') end += 2;
        /* a quote that is never closed, or that closes in the middle of another line, is an ordinary character */
        let next = end + 1;
        while (text[next] === " ") next++;
        const closed = end > 0 && end - i < MAX_CELL && (next >= text.length || text[next] === sep || text[next] === "\n" || !text.slice(i, end).includes("\n"));
        if (closed) { cell = text.slice(i + 1, end).replace(/""/g, '"'); i = end + 1 }
      }
      const from = i;
      while (i < text.length && text[i] !== sep && text[i] !== "\n") i++;
      cells.push((cell + text.slice(from, i)).trim());
      if (text[i] !== sep) return [cells, i];
      i++;
    }
  }
  /* GE, March 2, 2015: the last comma belongs to the date */
  const LONG_DATE = /\b([A-Za-z]{3,9})\.? (\d{1,2}),\s*((?:19|20)\d\d)(?=\s*(?:,|$))/g;
  const loose = line => line.replace(/["']/g, " ").trim().split(/[\s,;|]+/);
  function* records(text, sep) {
    for (let at = 0; at < text.length;) {
      let end = text.indexOf("\n", at);
      if (end < 0) end = text.length;
      const line = text.slice(at, end);
      let cells;
      if (SPLITS[sep]) cells = line.trim().split(SPLITS[sep]).map(c => c.replace(/^["']|["']$/g, ""));
      else if (line.includes('"')) [cells, end] = quoted(text, at, sep);
      else cells = (sep === "," ? line.replace(LONG_DATE, (all, word, d, y) => month(word) ? `${word} ${d} ${y}` : all) : line).split(sep).map(c => c.trim());
      /* a pasted line written in another way than the others: "GE 2015-03-02" among "GE, 2015-03-02" */
      if (cells.length === 1 && cells[0]) { const again = loose(cells[0]); if (again.length > 1 && readDate(again[1])?.iso) cells = again }
      yield cells;
      at = end + 1;
    }
  }
  const tidy = text => { text = text.replace(/^\uFEFF/, ""); return text.includes("\r") ? text.replace(/\r\n?/g, "\n") : text };

  /* the separator that gives a ticker column and a date column, and lines of the same length */
  function separator(text, known) {
    const said = text.match(/^"?sep=(.)"?\n/i);
    if (said) return { sep: said[1], skip: said[0].length };
    const cut = text.length > 60000 ? text.lastIndexOf("\n", 60000) : text.length, start = text.slice(0, cut > 0 ? cut : 60000);
    let best = { sep: ",", score: 0 };
    for (const sep of ["\t", ";", "|", ",", "  ", " "]) {
      if (!start.trim().includes(sep)) continue;
      const rows = [];
      for (const r of records(start, sep)) { if (r.some(Boolean)) rows.push(r); if (rows.length > 60) break }
      const p = plan(rows, known), widths = {};
      for (const r of rows) widths[r.length] = (widths[r.length] || 0) + 1;
      const share = Object.entries(widths).filter(([w]) => w > 1).reduce((m, [, n]) => Math.max(m, n), 0) / rows.length;
      const score = share && share + (p.date >= 0 ? 2 : 0) + (p.tick >= 0 || p.kind === "columns" ? 2 : 0);
      if (score > best.score + .15) best = { sep, score };
    }
    return { sep: best.sep, skip: 0 };
  }

  /* ---------- dates ---------- */
  const two = n => String(n).padStart(2, "0");
  const DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  const lastDay = (y, m) => m === 2 && (y % 4 === 0 && y % 100 !== 0 || y % 400 === 0) ? 29 : DAYS[m - 1];
  const iso = (y, m, d) => m >= 1 && m <= 12 && d >= 1 && d <= lastDay(y, m) ? `${y}-${two(m)}-${two(d)}` : "";
  const MONTHS = [["january", "janvier"], ["february", "fevrier"], ["march", "mars"], ["april", "avril"], ["may", "mai"], ["june", "juin"], ["july", "juillet"], ["august", "aout"], ["september", "septembre"], ["october", "octobre"], ["november", "novembre"], ["december", "decembre"]];
  const month = word => { const w = plain(word); return w.length < 3 ? 0 : MONTHS.findIndex(names => names.some(n => n.startsWith(w))) + 1 };
  /* 15 is 2015 and 98 is 1998 */
  const SOON = (new Date().getUTCFullYear() + 3) % 100;
  const fullYear = y => y.length > 2 ? +y : +y + (+y > SOON ? 1900 : 2000);
  const ofUnix = ms => new Date(ms).toISOString().slice(0, 10);
  const WORD = "([a-z\\u00c0-\\u024f]{3,10})", GAP = "[ \\-/.,]*", WEEKDAY = "(?:[a-z]{3,9}[.,]* )?", ORD = "(?:st|nd|rd|th|er)?";
  const DAY_MONTH = new RegExp(`^${WEEKDAY}(\\d{1,2})${ORD}${GAP}${WORD}${GAP}(\\d{4}|\\d{2})(?=$|[ T:,])`, "i");
  const MONTH_DAY = new RegExp(`^${WEEKDAY}${WORD}${GAP}(\\d{1,2})${ORD}[ \\-/,]+(\\d{4})(?=$|[ T:,])`, "i");
  const YEAR_WORD = new RegExp(`^(\\d{4})[ \\-/.]${WORD}[ \\-/.](\\d{1,2})(?=$|[ T])`, "i");
  const WORD_YEAR = new RegExp(`^${WORD}${GAP}(\\d{4}|\\d{2})$`, "i");

  /* text -> {kind, iso}. iso is "" when the day does not exist. null: this is not a date.
     kind "slash" (02/03/2015) also gives a and b: which one is the day depends on the column */
  function readDate(text, order = "M") {
    text = text.replace(/^'|'$/g, "");
    let m;
    if ((m = text.match(/^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?=$|[T ])/) || text.match(/^((?:19|20)\d\d)(\d\d)(\d\d)(?:$|\.0+$|[T ]|\d{4}$|\d{6}$)/))) return { kind: "iso", iso: iso(+m[1], +m[2], +m[3]) };
    if ((m = text.match(/^(\d{1,2})([-/.])(\d{1,2})\2(\d{4}|\d{2})(?=$|[T ,])/))) {
      const a = +m[1], b = +m[3], y = fullYear(m[4]);
      return { kind: "slash", a, b, y, iso: order === "D" ? iso(y, b, a) : iso(y, a, b) };
    }
    return /[a-z\u00c0-\u024f]/i.test(text) ? readWords(text) : readBare(text);
  }
  function readWords(text) {
    let m, k;
    if ((m = text.match(DAY_MONTH)) && (k = month(m[2]))) return { kind: "named", iso: iso(fullYear(m[3]), k, +m[1]) };
    if ((m = text.match(MONTH_DAY)) && (k = month(m[1]))) return { kind: "named", iso: iso(+m[3], k, +m[2]) };
    if ((m = text.match(YEAR_WORD)) && (k = month(m[2]))) return { kind: "named", iso: iso(+m[1], k, +m[3]) };
    if ((m = text.match(WORD_YEAR)) && (k = month(m[1]))) { const y = fullYear(m[2]); return { kind: "month", iso: iso(y, k, lastDay(y, k)) } }
    if ((m = text.match(/^((?:19|20)\d\d)[- ]?Q([1-4])$/i))) return { kind: "month", iso: iso(+m[1], m[2] * 3, lastDay(+m[1], m[2] * 3)) };
    return null;
  }
  /* numbers and months without a day */
  function readBare(text) {
    let m;
    const end = (y, k) => ({ kind: "month", iso: k >= 1 && k <= 12 ? iso(y, k, lastDay(y, k)) : "" });
    if ((m = text.match(/^((?:19|20)\d\d)[-/.](\d{1,2})$/) || text.match(/^((?:19|20)\d\d)(0[1-9]|1[0-2])$/))) return end(+m[1], +m[2]);
    if ((m = text.match(/^(\d{1,2})[-/.]((?:19|20)\d\d)$/))) return end(+m[2], +m[1]);
    if (/^(19|20)\d\d(\.0)?$/.test(text)) return { kind: "year", iso: "" };
    /* Excel counts the days from 30 December 1899 */
    if (/^[1-7]\d{4}(\.\d+)?$/.test(text)) return { kind: "serial", iso: ofUnix((Math.floor(+text) - 25569) * 864e5) };
    if (/^\d{9,10}(\.\d+)?$/.test(text)) return { kind: "unix", iso: ofUnix(+text * 1000) };
    if (/^\d{12,13}$/.test(text)) return { kind: "unix", iso: ofUnix(+text) };
    return null;
  }

  /* 02/03/2015: does the day or the month come first? cells: every different date of the column.
     {order: "D" or "M", sure, why, example}, or null if the column has no such date */
  function dateOrder(cells, dayByHabit) {
    const seen = [];
    for (const c of cells) { const d = readDate(c); if (d?.kind === "slash") seen.push({ c, ...d }) }
    if (!seen.length) return null;
    const day = seen.filter(s => s.a > 12 && s.b <= 12), mon = seen.filter(s => s.b > 12 && s.a <= 12), example = seen.find(s => s.a <= 12 && s.b <= 12 && s.a !== s.b);
    if (day.length || mon.length) {
      const D = day.length >= mon.length, proof = (D ? day : mon)[0].c;
      return { order: D ? "D" : "M", sure: true, example, why: `${proof} can only be read that way` + (day.length && mon.length ? ". Some dates of the file are written the other way round" : "") };
    }
    if (!example) return { order: "M", sure: true, example: null, why: "" };
    const weekend = order => seen.filter(s => { const d = readDate(s.c, order).iso; return d && new Date(d).getUTCDay() % 6 === 0 }).length;
    const wd = weekend("D"), wm = weekend("M");
    /* markets are closed on weekends: one or two such dates are a hint, three are enough */
    const off = Math.max(wd, wm);
    if (Math.min(wd, wm) === 0 && off) return { order: wd ? "M" : "D", sure: off > 2, example, why: `the other way, ${off === 1 ? "one date" : off + " dates"} would fall on a weekend` };
    return { order: dayByHabit || example.c.includes(".") ? "D" : "M", sure: false, example, why: "" };
  }

  /* ---------- tickers ---------- */
  const words = s => new Set(s.split(" "));
  const US = words("N O OQ K US UN UW UQ UR UA UP UV UF UD PK OB NYSE NASDAQ NASDAQGS NASDAQGM NASDAQCM NASDAQNM NASDAQSC NAS NASD NSDQ NSQ NMS NGM NCM NYS NYQ XNYS XNAS ARCX NYSEARCA ARCA AMEX NYSEAMERICAN NYSEMKT ASE ASQ BATS CBOE OTC OTCMKTS OTCPK OTCBB OTCQB OTCQX PINK PNK USA TXSE");
  const ABROAD = words("L PA DE F T HK TO V AS MI MC SW VX S BR ST OL CO HE AX SS SZ KS KQ NS BO SA MX TW TWO VI LS IR SI JK BK NZ WA PR AT LN FP GR GY GF JP JT CN CT AU SM IM NA SW SE BB PL ID FH DC NO SP IN IJ TB MK PM NZ GB UK FR JPN CA CH IT ES NL BE LSE LON EPA TSE TYO ETR FRA HKG HKEX TSX TSXV CVE ASX BIT BME AMS EBR ELI STO CPH HEL OSL SWX VTX NSE BSE SHA SHE SSE SZSE KRX SGX EURONEXT XETR XETRA XLON XPAR XETR XTKS XHKG XTSE XASX XAMS XMIL XMAD XSWX");
  const FORM = /^[A-Z][A-Z0-9]{0,5}(\.[A-Z]{1,2})?$/;

  /* what is written -> {t: ticker} or {t: "", why}. known(ticker): is it in the archive?
     NYSE:GE, GE US Equity, GE.N, $GE and General Electric (GE) are GE. BRK-B, BRK/B and BRK B are BRK.B */
  function readTicker(text, known) {
    let s = text.trim().replace(/\s+/g, " ");
    const inside = s.match(/\(([A-Za-z .:\-/]{1,24})\)$/);
    if (inside) s = inside[1];
    s = s.replace(/^["'$`#]+|["'`*:;,]+$/g, "").trim();
    /* Reuters writes BRKb.N for class B, and TWTR.N^J22 for a stock that is gone */
    s = s.replace(/\^[A-L]\d\d$/, "").replace(/^([A-Z]{2,})([a-z])(?=$|\.[A-Z]{1,2}$)/, (m, a, b) => `${a}.${b.toUpperCase()}`).toUpperCase();
    if (known(s)) return { t: s };
    if (missing(s)) return { t: "", why: "none" };
    const pair = s.match(/^([A-Z][A-Z ]*?) ?: ?([A-Z0-9][A-Z0-9 .\-/]*)$/);
    if (pair) {
      const [a, b] = [pair[1].replace(/ /g, ""), pair[2]];
      if (US.has(a)) return stem(b, known);
      if (ABROAD.has(a) || ABROAD.has(b)) return { t: "", why: "abroad" };
      return US.has(b) ? stem(a, known) : { t: "", why: "bad" };
    }
    return stem(s, known);
  }
  function stem(s, known) {
    const equity = / (EQUITY|EQ)$/.test(s);
    s = s.replace(/ (EQUITY|EQ)$/, "");
    const dotted = s.replace(/[-/_ ]/g, ".");
    if (known(dotted)) return { t: dotted };
    const m = s.match(/^(.+)([ .\-_/])([A-Z]{1,8})$/), base = m && m[1].replace(/[-/_ ]/g, ".");
    /* one letter is an exchange only after a dot (GE.N). BAC-PA is a preferred share, not a stock in Paris */
    const place = m && (m[3].length > 1 ? !(m[2] === "-" && /^([PW].|CO|CL)$/.test(m[3])) : m[2] === ".");
    if (place && US.has(m[3])) return FORM.test(base) ? { t: base } : { t: "", why: /^\d{6,7}D$/.test(base) ? "bloomberg" : "bad" };
    if (place && FORM.test(base) && (ABROAD.has(m[3]) || equity)) return { t: "", why: "abroad" };
    return FORM.test(dotted) && !/ ..+/.test(s) ? { t: dotted } : { t: "", why: "bad" };
  }

  /* ---------- which column is what ---------- */
  const TICK_NAMES = new Set(["ticker", "tickers", "symbol", "symbols", "symbole", "symboles", "sym", "tic", "tickersymbol", "stockticker", "stocksymbol", "tradingsymbol", "tsymbol", "ric", "mnemo", "mnemonique"]);
  const DATE_NAMES = new Set(["date", "dates", "day", "jour", "datadate", "tradedate", "tradingday", "tradingdate", "datetime", "timestamp", "caldt", "dlycaldt", "mthcaldt", "eventdate", "dateseance", "seance", "rdq", "yyyymmdd", "ymd", "dt"]);
  const tickName = n => TICK_NAMES.has(n) ? 1 : /ticker|symbol|mnemo/.test(n) ? .8 : /^(code|stock|security|instrument|valeur|titre|action|asset|share|id|identifier)s?$/.test(n) ? .3 : 0;
  const dateName = n => DATE_NAMES.has(n) ? 1 : /date|jour|timestamp|seance/.test(n) ? .8 : /^(day|time|period|periode|month|mois)/.test(n) ? .4 : 0;
  const DATE_WORTH = { iso: 1, named: 1, slash: 1, month: .8, serial: .6, unix: .6, year: .2 };
  const PRICE_WORDS = words("OPEN HIGH LOW CLOSE VOLUME ADJCLOSE ADJ PRICE RET RETURN VOL");

  const some = rows => { const step = Math.max(1, Math.floor(rows.length / SAMPLE)); return rows.filter((r, i) => i % step === 0).slice(0, SAMPLE + 1) };
  const filled = (rows, i) => rows.map(r => r[i] || "").filter(c => c && !missing(c));
  const mean = (list, f) => list.length ? list.reduce((s, x) => s + f(x), 0) / list.length : 0;

  function dateScore(cells, name) {
    return mean(cells, c => { const d = readDate(c); return !d ? 0 : name === 0 && /serial|unix|year/.test(d.kind) || name === 0 && d.kind === "month" && /^\d+$/.test(c) ? 0 : DATE_WORTH[d.kind] });
  }
  const tickScore = (cells, known) => mean([...new Set(cells)], c => { const { t } = readTicker(c, known); return !t ? 0 : known(t) ? 1 : .3 });

  /* the best column for a score between 0 and 1 that adds to the worth of its name */
  function pick(width, score, skip) {
    let best = -1, top = 0;
    for (let i = 0; i < width; i++) { if (i === skip) continue; const s = score(i); if (s > top + 1e-9) { top = s; best = i } }
    return best;
  }

  /* rows without blank ones, forced: {tick, date} chosen by the visitor
     -> {kind: "long" | "columns" (one column per ticker) | "rows" (one column per date), head (index of the line of names, or -1), names, width, tick, date, series} */
  function plan(rows, known, forced = {}) {
    const top = rows.slice(0, HEAD_ROWS), body = some(rows), width = body.reduce((m, r) => Math.max(m, r.length), 1);
    const real = c => { const d = c && readDate(c); return !!d && /iso|named|slash/.test(d.kind) };
    let head = top.findIndex(r => (r.length > 1 || width === 1) && !r.some(real) && r.some(c => { const n = plain(c); return tickName(n) >= .8 || dateName(n) >= .8 }));
    const name = i => head < 0 ? null : plain(rows[head][i] || "");
    const inBody = () => head < 0 ? body.slice(body.length > 1 ? 1 : 0) : some(rows.slice(head + 1));
    let data = inBody();
    const findDate = () => forced.date ?? pick(width, i => { const n = name(i), d = dateScore(filled(data, i), n === null ? null : dateName(n)); return d > .2 || n !== null && dateName(n) >= .8 ? d + (n === null ? 0 : dateName(n)) : 0 });
    let date = findDate();
    if (date < 0 && head < 0) { data = body; date = findDate() }

    const wide = forced.tick == null && (byColumn(rows, known, date, data) || byRow(rows, known));
    if (wide) return { width, tick: -1, date, ...wide, names: rows[wide.head] };

    if (head < 0 && date >= 0) {
      const first = rows[0], c = first[date] || "";
      /* no known name on top, but words where the others have a date, and no ticker: these are names too */
      if (c && !missing(c) && !readDate(c) && !first.some((x, i) => i !== date && x === x.toUpperCase() && known(x))) { head = 0; data = inBody(); date = findDate() }
      else data = body;
    }
    const tick = forced.tick ?? pick(width, i => { const n = name(i), w = n === null ? 0 : tickName(n), s = tickScore(filled(data, i), known); return w >= .8 || s >= (date < 0 ? .35 : .15) ? s + w : 0 }, date);
    return { kind: "long", head, names: head < 0 ? null : rows[head], width, tick, date };
  }

  /* AAPL.Close, "AAPL Adj Close" and ('Close', 'AAPL') are AAPL */
  const bareHead = c => c.replace(/^\('[^']*', '([^']*)'\)$/, "$1").replace(/\.\d+$/, "").replace(/[ ._\-](open|high|low|close|volume|adjusted|adj\.? ?close|price|px_?last|last_?price|ret|returns?)$/i, "");

  /* a price table: dates down, one column per ticker */
  function byColumn(rows, known, date, data) {
    if (date < 0 || rows[0].some((_, i) => i !== date && tickScore(filled(data, i), known) >= .5)) return null;
    for (let h = 0; h < Math.min(5, rows.length - 1); h++) {
      const cells = rows[h].map((c, i) => ({ i, c: bareHead(c) })).filter(x => x.i !== date && x.c && !missing(x.c));
      const prices = cells.filter(x => PRICE_WORDS.has(plain(x.c).toUpperCase())).length;
      const read = cells.map(x => ({ ...x, ...readTicker(x.c, known) })), hits = read.filter(x => x.t && known(x.t));
      if (!hits.length || hits.length < cells.length * .6 || prices >= 3 || prices > cells.length / 3) continue;
      if (hits.length < 3 && hits.some(x => x.c !== x.c.toUpperCase())) continue;
      if (rows[h][date] && readDate(rows[h][date])) continue;
      const values = data.flatMap(r => hits.slice(0, 20).map(x => r[x.i] || "")).filter(c => !missing(c));
      if (!values.length || mean(values, c => isNumber(c) ? 1 : 0) < .8) continue;
      const series = new Map();
      for (const x of read) if (x.t) (series.get(x.t) || series.set(x.t, []).get(x.t)).push(x.i);
      return { kind: "columns", head: h, series };
    }
    return null;
  }
  /* the same table turned: tickers down, one column per date */
  function byRow(rows, known) {
    for (let h = 0; h < Math.min(5, rows.length - 1); h++) {
      const days = rows[h].map((c, i) => [i, c]).filter(([, c]) => c && /iso|named|slash|month/.test(readDate(c)?.kind));
      if (new Set(days.map(([, c]) => c)).size < 2 || days.length < rows[h].filter(Boolean).length * .6) continue;
      const taken = new Set(days.map(([i]) => i)), body = some(rows.slice(h + 1)), width = rows[h].length;
      if (mean(body.flatMap(r => days.slice(0, 20).map(([i]) => r[i] || "")).filter(c => !missing(c)), c => isNumber(c) && !/iso|month/.test(readDate(c)?.kind) ? 1 : 0) < .8) continue;
      const tick = pick(width, i => taken.has(i) ? 0 : tickScore(filled(body, i), known));
      if (tick >= 0) return { kind: "rows", head: h, tick, days };
    }
    return null;
  }

  /* ---------- back to a file ---------- */
  /* a cell that starts with = + - or @ can run as a formula in Excel: a quote in front stops it. Numbers stay as they are */
  function cell(v, sep) {
    v = String(v ?? "");
    if (/^[=+\-@\t\r]/.test(v) && !/^[-+]?[\d.,\s]*(e[-+]?\d+)?\s?%?$/i.test(v)) v = "'" + v;
    /* Excel cuts a comma file at the semicolons in some countries, and the reverse: guard these pieces too */
    v = v.replace(sep === "," ? /([;\n])(?=[=@]|[+\-][^\d.\s])/g : /([,\n])(?=[=@]|[+\-][^\d.\s])/g, "$1'");
    return v.includes(sep) || /["\r\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v;
  }
  const line = (cells, sep) => cells.map(c => cell(c, sep)).join(sep);

  return { decode, tidy, separator, records, readDate, dateOrder, readTicker, plan, missing, line };
})();
