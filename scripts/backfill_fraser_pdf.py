"""Bank and Quotation Record (FRASER, 1928-1985): PDF -> table rows -> delete PDF.

For each issue: read the PDF URL from its IIIF manifest, download the PDF (100-300 MB)
to a temp file, rebuild table rows from the OCR words' positions (words on the same
baseline form one row), tag each page with its section (NYSE, American / Curb, OTC,
regional exchanges, bonds, banks...), pull the security name out of each row, save
data/raw/fraser_rows/<stamp>_<id>.parquet, delete the PDF. Resumable, one PDF on disk
at a time.

    python scripts/backfill_fraser_pdf.py
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import fitz  # noqa: E402  (PyMuPDF)
import pandas as pd  # noqa: E402

from backfill_fraser import MANIFEST, ids  # noqa: E402
from ticker_afterlife import config, http  # noqa: E402

OUT = config.RAW / "fraser_rows"
OUT.mkdir(parents=True, exist_ok=True)
PDF_RE = re.compile(r"https://fraser\.stlouisfed\.org/files/docs/publications/cfc/bankquotation/cfc_(\w+?)_bq\.pdf")
ROW_TOLERANCE = 2.5          # points: words whose centers are this close share a row
SECTIONS = [                 # first match in the page's top lines wins
    ("NYSE_BONDS", r"NEW YORK STOCK EXCHANGE.{0,40}BOND"),
    ("NYSE", r"NEW YORK STOCK EXCHANGE"),
    ("AMEX", r"AMERICAN STOCK EXCHANGE|NEW YORK CURB"),
    ("OTC", r"OVER.THE.COUNTER|NASDAQ|NATIONAL MARKET|UNLISTED"),
    ("REGIONAL", r"BOSTON|CHICAGO|MIDWEST|PACIFIC|PHILADELPHIA|DETROIT|CINCINNATI|PITTSBURGH|"
                 r"SAN FRANCISCO|LOS ANGELES|CLEVELAND|BALTIMORE|SPOKANE|SALT LAKE|ST\. LOUIS"),
    ("BANKS", r"BANKS AND TRUST|BANK STOCKS|TRUST COMPANIES"),
    ("INSURANCE", r"INSURANCE STOCKS"),
    ("INDUSTRIAL", r"INDUSTRIAL STOCKS|INDUSTRIAL AND MISCELLANEOUS"),
    ("UTILITY", r"PUBLIC UTILITY"),
    ("RAILROAD", r"RAILROAD"),
]
NUMERIC = re.compile(r"^[\d,.$%/\-—–*'\"]+$|^(Sale|Sales|Va|Vs|Vz|%)$", re.I)


def page_rows(page) -> list[str]:
    words = sorted(page.get_text("words"), key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    rows: list[list] = []
    for w in words:
        yc = (w[1] + w[3]) / 2
        if rows and abs(rows[-1][0] - yc) < ROW_TOLERANCE:
            rows[-1][1].append(w)
        else:
            rows.append([yc, [w]])
    return [" ".join(t[4] for t in sorted(r[1], key=lambda t: t[0])) for r in rows]


def section_of(rows: list[str], previous: str) -> str:
    head = " ".join(rows[:8]).upper()
    for name, pattern in SECTIONS:
        if re.search(pattern, head):
            return name
    return previous                       # continuation pages keep the last section


def security_name(row: str) -> str:
    """Skip leading volume numbers, keep words until the first price-like token."""
    toks = row.split()
    i = 0
    while i < len(toks) and NUMERIC.match(toks[i]):
        i += 1
    name = []
    for t in toks[i:]:
        if NUMERIC.match(t) and name:
            break
        name.append(t)
    text = re.sub(r"[_\-—–=<~.]{2,}.*$", "", " ".join(name))      # dotted leaders / OCR dashes
    text = re.sub(r"[^A-Za-z0-9&'., ]", " ", text)
    return re.sub(r"\s+", " ", text).strip(" .,'")


def extract(pdf_path: Path) -> pd.DataFrame:
    doc = fitz.open(pdf_path)
    out, section = [], ""
    for pno in range(len(doc)):
        rows = page_rows(doc[pno])
        section = section_of(rows, section)
        for r in rows:
            name = security_name(r)
            if len(re.sub(r"[^A-Za-z]", "", name)) >= 4:          # needs real letters
                out.append({"page": pno + 1, "section": section, "name": name, "row": r[:200]})
    doc.close()
    return pd.DataFrame(out)


def main() -> None:
    tmpdir = Path(tempfile.gettempdir()) / "ta_fraser"
    tmpdir.mkdir(exist_ok=True)
    for i in ids():
        if list(OUT.glob(f"*_{i}.parquet")):
            continue
        try:
            manifest = http.get(MANIFEST.format(i=i), headers={"User-Agent": config.BROWSER_UA}, tries=3).text
        except http.FetchError as exc:
            print(f"  skip {i}: {exc}", flush=True)
            continue
        m = PDF_RE.search(manifest)
        if not m:
            continue
        url, stamp = m.group(0), m.group(1)
        pdf = tmpdir / f"{stamp}_{i}.pdf"
        t0 = time.time()
        proc = subprocess.run(["curl", "-sS", "--http1.1", "--fail", "--retry", "5", "--retry-all-errors", "-A", config.BROWSER_UA,
                               "-o", str(pdf), url], capture_output=True, text=True)
        try:
            if proc.returncode != 0 or not pdf.exists():
                print(f"  skip {stamp} {i}: curl {proc.returncode}", flush=True)
                continue
            size = pdf.stat().st_size
            frame = extract(pdf)
            if frame.empty:                                         # scan without a text layer
                print(f"  no text rows {stamp} {i} ({size / 1e6:.0f} MB), not saved", flush=True)
                continue
            frame.insert(0, "issue", stamp)
            frame.to_parquet(OUT / f"{stamp}_{i}.parquet", index=False, compression="zstd")
            print(f"{stamp} id {i}: {size / 1e6:.0f} MB pdf, {len(frame)} rows, "
                  f"{frame['section'].value_counts().head(4).to_dict()} in {time.time() - t0:.0f}s", flush=True)
        except Exception as exc:                                    # noqa: BLE001  keep going
            print(f"  failed {stamp} {i}: {type(exc).__name__}: {exc}", flush=True)
        finally:
            pdf.unlink(missing_ok=True)                             # never keep the PDF
    print(f"exit backfill_fraser_pdf done: {len(list(OUT.glob('*.parquet')))} issues", flush=True)


if __name__ == "__main__":
    main()
