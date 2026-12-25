"""Private companies raising money: every SEC Form D since 2009 (DERA quarterly data sets).

A company that sells shares privately files a Form D within 15 days of the first sale. The
SEC publishes all of them as quarterly files, with the issuer name, the filing date, the
industry and the amount sold. This gives a dated list of private companies and their size,
going back to 2009, so a model can use "which private companies fit this symbol" without
looking into the future.

Pooled investment funds (hedge funds, private equity funds) are dropped: they do not list.

    python research/ticker_reuse/collect_form_d.py           # downloads missing quarters only
    python research/ticker_reuse/collect_form_d.py --new     # only quarters after the saved data (daily job)
    (--out PATH writes somewhere else, e.g. research/ticker_reuse/watch/form_d.parquet)
"""
from __future__ import annotations

import io
import itertools
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife.sources.sec import _headers  # noqa: E402

RAW = ROOT / "data" / "raw" / "form_d"
OUT = Path(__file__).resolve().parent / "form_d.parquet"
URL = "https://www.sec.gov/files/{folder}/data/form-d-data-sets/{y}q{q}_d{suffix}.zip"
FOLDERS = ("structureddata", "datastandardsinnovation")      # the second one from 2026 Q2 on
SUFFIXES = ("", "_0")              # some quarters were re-posted with a _0 at the end of the name
FIRST_YEAR = 2009
PAUSE = 0.5


def quarters(today: pd.Timestamp):
    for y in range(FIRST_YEAR, today.year + 1):
        for q in range(1, 5):
            if pd.Timestamp(year=y, month=3 * q, day=1) + pd.offsets.MonthEnd(0) < today:
                yield y, q


def fetch(y: int, q: int) -> Path | None:
    path = RAW / f"{y}q{q}_d.zip"
    if path.exists() and path.stat().st_size > 0:
        return path
    for folder, suffix in itertools.product(FOLDERS, SUFFIXES):
        try:
            req = urllib.request.Request(URL.format(folder=folder, y=y, q=q, suffix=suffix), headers=_headers())
            data = urllib.request.urlopen(req, timeout=120).read()
        except urllib.error.HTTPError as e:
            time.sleep(PAUSE)
            if e.code == 404:
                continue
            print(f"{y}q{q}: HTTP {e.code}, skipped", flush=True)
            return None
        path.write_bytes(data)
        time.sleep(PAUSE)
        return path
    print(f"{y}q{q}: not on the SEC site (yet), skipped", flush=True)
    return None


def read_tsv(z: zipfile.ZipFile, name: str, cols: list[str]) -> pd.DataFrame:
    member = next(n for n in z.namelist() if n.upper().endswith("/" + name) or n.upper() == name)
    return pd.read_csv(io.BytesIO(z.read(member)), sep="\t", usecols=lambda c: c in cols, dtype=str,
                       quoting=3, on_bad_lines="skip", encoding="latin-1")


def parse(path: Path) -> pd.DataFrame:
    z = zipfile.ZipFile(path)
    sub = read_tsv(z, "FORMDSUBMISSION.TSV", ["ACCESSIONNUMBER", "FILING_DATE", "SUBMISSIONTYPE"])
    iss = read_tsv(z, "ISSUERS.TSV", ["ACCESSIONNUMBER", "IS_PRIMARYISSUER_FLAG", "CIK", "ENTITYNAME",
                                      "STATEORCOUNTRY", "YEAROFINC_VALUE_ENTERED"])
    off = read_tsv(z, "OFFERING.TSV", ["ACCESSIONNUMBER", "INDUSTRYGROUPTYPE", "ISPOOLEDINVESTMENTFUNDTYPE",
                                       "REVENUERANGE", "TOTALOFFERINGAMOUNT", "TOTALAMOUNTSOLD"])
    iss = iss[iss["IS_PRIMARYISSUER_FLAG"].str.upper().eq("YES")]
    d = sub.merge(iss, on="ACCESSIONNUMBER").merge(off, on="ACCESSIONNUMBER", how="left")
    d = d[~d["ISPOOLEDINVESTMENTFUNDTYPE"].fillna("").str.lower().isin(["true", "yes", "y", "1"])]
    d = d[d["INDUSTRYGROUPTYPE"].fillna("") != "Pooled Investment Fund"]
    return pd.DataFrame({
        "accession": d["ACCESSIONNUMBER"],
        "cik": pd.to_numeric(d["CIK"], errors="coerce").astype("Int64"),
        "name": d["ENTITYNAME"].str.strip(),
        "file_date": pd.to_datetime(d["FILING_DATE"], errors="coerce", format="mixed"),
        "form": d["SUBMISSIONTYPE"],
        "industry": d["INDUSTRYGROUPTYPE"],
        "revenue_range": d["REVENUERANGE"],
        "amount_sold": pd.to_numeric(d["TOTALAMOUNTSOLD"], errors="coerce"),
        "offering_amount": pd.to_numeric(d["TOTALOFFERINGAMOUNT"], errors="coerce"),
        "state": d["STATEORCOUNTRY"],
    })


def main() -> None:
    args = sys.argv[1:]
    out = Path(args[args.index("--out") + 1]) if "--out" in args else OUT
    RAW.mkdir(parents=True, exist_ok=True)
    old = pd.read_parquet(out) if out.exists() and "--new" in args else None
    todo = list(quarters(pd.Timestamp.today()))
    if old is not None:                         # the quarter holding the last saved filing, and later ones
        last = old["file_date"].max()
        todo = [(y, q) for y, q in todo if (y, q) >= (last.year, (last.month - 1) // 3 + 1)]
    parts, failed = [], 0
    for y, q in todo:
        path = fetch(y, q)
        if path is not None:
            try:
                parts.append(parse(path))
                continue
            except Exception as e:                  # one bad quarter should not stop the rest
                print(f"{y}q{q}: could not parse ({e})", flush=True)
        failed += 1
        if old is not None:                         # but the next run starts at the last saved filing: leave no hole
            break
    if old is not None:
        parts.insert(0, old)
    if not parts:
        print("no Form D data")
        return
    d = pd.concat(parts, ignore_index=True).dropna(subset=["cik", "file_date"])
    d = d.drop_duplicates("accession").sort_values("file_date", kind="stable")   # same rows, same file
    d.to_parquet(out, index=False)
    print(f"{len(d)} Form D filings by {d['cik'].nunique()} private companies, "
          f"{d['file_date'].min():%Y-%m-%d} to {d['file_date'].max():%Y-%m-%d}; {failed} quarters missing")


if __name__ == "__main__":
    main()
