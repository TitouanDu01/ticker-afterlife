"""Download the OCR text of every Bank and Quotation Record issue (FRASER, 1928-1985).

Issue ids were read from the FRASER title pages (fraser.stlouisfed.org/title/5571).
For each id the IIIF manifest (iiif.slf.digirati.io) gives the text-file URL; the
text is fetched with curl over HTTP/1.1 (FRASER resets HTTP/2 script connections).
Files are stored gzipped in data/raw/fraser/<YYYYMM(DD)>_<id>.txt.gz (resumable).
PDFs are not downloaded (tens of MB each, too big for this disk).

    python scripts/backfill_fraser.py
"""
from __future__ import annotations

import gzip
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ticker_afterlife import config, http  # noqa: E402

OUT = config.RAW / "fraser"
OUT.mkdir(parents=True, exist_ok=True)
RANGES = [(553169, 553596), (709072, 709260), (709413, 709454)]
SINGLES = [709266, 709271, 709277, 709283, 709289, 709295, 709300, 709306, 709311, 709317, 709322, 709327,
           709331, 709336, 709341, 709346, 709351, 709356, 709361, 709366, 709371, 709376, 709382, 709388,
           709394, 709401, 709407]
MANIFEST = "https://iiif.slf.digirati.io/presentation/item/{i}"
TXT_RE = re.compile(r"https://fraser\.stlouisfed\.org/files/text/publications/cfc/bankquotation/cfc_(\w+?)_bq\.txt")


def ids() -> list[int]:
    out = [i for a, b in RANGES for i in range(a, b + 1)] + SINGLES
    return sorted(set(out))


def main() -> None:
    rows = []
    for i in ids():
        if list(OUT.glob(f"*_{i}.txt.gz")):
            continue
        try:
            manifest = http.get(MANIFEST.format(i=i), headers={"User-Agent": config.BROWSER_UA}, tries=3).text
        except http.FetchError as exc:
            print(f"  skip {i}: {exc}", flush=True)
            continue
        m = TXT_RE.search(manifest)
        if not m:
            continue                                   # id is not a Bank and Quotation Record issue
        url, stamp = m.group(0), m.group(1)
        tmp = OUT / f"{stamp}_{i}.txt"
        proc = subprocess.run(["curl", "-sS", "--http1.1", "--fail", "-A", config.BROWSER_UA, "-o", str(tmp), url],
                              capture_output=True, text=True)
        if proc.returncode != 0 or not tmp.exists():
            print(f"  skip {i} {stamp}: curl {proc.returncode}", flush=True)
            continue
        data = tmp.read_bytes()
        (OUT / f"{stamp}_{i}.txt.gz").write_bytes(gzip.compress(data, 6))
        tmp.unlink()
        rows.append({"id": i, "stamp": stamp, "bytes": len(data)})
        print(f"{stamp} id {i}: {len(data) / 1e6:.1f} MB", flush=True)
        time.sleep(1.0)                                # be gentle with FRASER
    files = sorted(OUT.glob("*.txt.gz"))
    pd.DataFrame({"file": [f.name for f in files]}).to_csv(OUT / "index.csv", index=False)
    print(f"exit backfill_fraser done: {len(files)} issues on disk", flush=True)


if __name__ == "__main__":
    main()
