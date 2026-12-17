"""FRASER OCR rows (1928-1985) -> unverified archival name evidence.

Cache inputs stay unchanged. Publication months and OCR section labels never
establish listing dates, verified exchanges, or continuous issuer ownership.
There are no ticker mappings in this archive. Whole-name reference matches are
candidate identifiers requiring independent corroboration.

    python scripts/build_fraser.py
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

from ticker_afterlife import config  # noqa: E402
from ticker_afterlife.sources import fraser_quality  # noqa: E402

MIN_ISSUES = 3
MIN_LETTERS = 5
SOURCE_URL = "https://fraser.stlouisfed.org/title/bank-quotation-record-5571"


@dataclass(slots=True)
class NameStats:
    first_month: str
    last_month: str
    month_bits: int
    printed_name: str
    printed_count: int
    variants: dict[str, int] | None = None

    def add(self, month: str, name: str, count: int) -> None:
        self.first_month = min(self.first_month, month)
        self.last_month = max(self.last_month, month)
        self.month_bits |= month_bit(month)
        if self.variants is None and self.printed_name == name:
            self.printed_count += count
        else:
            if self.variants is None:
                self.variants = {self.printed_name: self.printed_count}
            self.variants[name] = self.variants.get(name, 0) + count

    def mode(self) -> str:
        if self.variants is None:
            return self.printed_name
        return min(self.variants, key=lambda n: (-self.variants[n], n))


def month_bit(month: str) -> int:
    # One integer bit per observed month avoids storing millions of Python sets.
    year, number = int(month[:4]), int(month[4:])
    return 1 << ((year - 1928) * 12 + number - 1)


def valid_month(month: str) -> bool:
    return bool(re.fullmatch(r"\d{6}", month)) and 1928 <= int(month[:4]) <= date.today().year and 1 <= int(month[4:]) <= 12


@lru_cache(maxsize=100_000)
def classify_name(name: str) -> tuple[str, str]:
    return fraser_quality.noise_reason(name), fraser_quality.full_name_key(name)


def collect(paths: list[Path], *, progress: bool = True) -> tuple[pd.DataFrame, dict]:
    """Stream one cache file at a time; never concatenate all OCR rows."""
    stats: dict[tuple[str, str], NameStats] = {}
    rejection_counts, rejected_names = Counter(), Counter()
    input_rows, accepted_rows = 0, 0
    issues: set[str] = set()
    processed_files = 0
    for path in paths:
        if not {"issue", "section", "name"} <= set(pq.read_schema(path).names):
            continue
        frame = pd.read_parquet(path, columns=["issue", "section", "name"]).fillna("").astype(str)
        processed_files += 1
        input_rows += len(frame)
        issues.update(frame["issue"].unique())
        frame["month"] = frame["issue"].str[:6]
        # Reduce repeated identical rows before Python classification/aggregation.
        grouped = frame.groupby(["section", "name", "month"], sort=False).size()
        for (section, name, month), count in grouped.items():
            count = int(count)
            reason, key = classify_name(name)
            if section == "NYSE_BONDS":
                reason = "bond_section"
            if not valid_month(month):
                reason = "invalid_issue_month"
            if reason:
                rejection_counts[reason] += count
                rejected_names[name] += count
                continue
            accepted_rows += count
            group_key = (key, section)
            if group_key not in stats:
                stats[group_key] = NameStats(month, month, month_bit(month), name, count)
            else:
                stats[group_key].add(month, name, count)
        if progress and processed_files % 50 == 0:
            print(f"fraser: {processed_files}/{len(paths)} files, {input_rows:,} rows, {len(stats):,} candidate names", flush=True)
    if not processed_files:
        raise ValueError("No compatible FRASER caches; existing release left unchanged")
    records = []
    for (key, section), item in stats.items():
        n_issues = item.month_bits.bit_count()
        if n_issues >= MIN_ISSUES:
            records.append({"key": key, "section": section, "first_month": item.first_month,
                            "last_month": item.last_month, "n_issues": n_issues, "printed_name": item.mode()})
    out = pd.DataFrame(records, columns=["key", "section", "first_month", "last_month", "n_issues", "printed_name"])
    quality = {"input_rows": input_rows, "input_issues": len(issues), "processed_files": processed_files,
               "accepted_candidate_rows": accepted_rows, "rejected_rows": input_rows - accepted_rows,
               "rejection_counts": dict(rejection_counts),
               "top_rejected_names": [{"name": name, "rows": count} for name, count in rejected_names.most_common(30)],
               "distinct_candidate_name_sections_before_recurrence_filter": len(stats),
               "minimum_distinct_months": MIN_ISSUES}
    return out, quality


def reference_names() -> pd.DataFrame:
    parts = []
    for filename in ("sec_issuers.parquet", "sec_name_history.parquet"):
        path = config.OUT / filename
        if path.exists():
            frame = pd.read_parquet(path, columns=["cik", "name"]).fillna("")
            parts.append(pd.DataFrame({"name": frame["name"], "ref": "sec", "id": frame["cik"].astype(str)}))
    path = config.OUT / "ref_wrds_sp500.parquet"
    if path.exists():
        frame = pd.read_parquet(path).fillna("")
        # This source separates former names by semicolons. Commas occur inside
        # legal company names and must never be used to split full-name fields.
        for rec in frame.itertuples(index=False):
            for name in str(rec.names).split(";"):
                parts.append(pd.DataFrame({"name": [name.strip()], "ref": ["wrds_sp500"], "id": [str(rec.permno)]}))
    path = config.OUT / "ritter_ipos.parquet"
    if path.exists():
        frame = pd.read_parquet(path, columns=["name", "permno"]).fillna("")
        parts.append(pd.DataFrame({"name": frame["name"], "ref": "ritter_ipo", "id": frame["permno"].astype(str)}))
    if not parts:
        return pd.DataFrame(columns=["key", "ref", "id"])
    refs = pd.concat(parts, ignore_index=True)
    refs["key"] = refs["name"].map(fraser_quality.full_name_key)
    refs = refs[refs["id"].str.fullmatch(r"\d+") & refs["key"].str.len().ge(MIN_LETTERS)]
    ids = refs.groupby(["key", "ref"])["id"].nunique()
    unique = ids[ids == 1].reset_index()[["key", "ref"]]
    return refs.merge(unique, on=["key", "ref"]).drop_duplicates(["key", "ref"])


def link_candidates(spans: pd.DataFrame, refs: pd.DataFrame) -> pd.DataFrame:
    spans = spans.copy()
    if not refs.empty:
        counts = refs.groupby(["key", "ref"])["id"].nunique()
        unique = counts[counts.eq(1)].reset_index()[["key", "ref"]]
        refs = refs.merge(unique, on=["key", "ref"]).drop_duplicates(["key", "ref"])
        wide = refs.pivot(index="key", columns="ref", values="id").reset_index()
        spans = spans.merge(wide, on="key", how="left")
    spans = spans.fillna("")
    for col in ("sec", "wrds_sp500", "ritter_ipo"):
        if col not in spans:
            spans[col] = ""
    spans = spans.rename(columns={"sec": "candidate_cik", "wrds_sp500": "candidate_permno_sp500",
                                  "ritter_ipo": "candidate_permno_ipo"})
    for col in ("cik", "permno_sp500", "permno_ipo"):
        spans[col] = ""
    has_candidate = spans[["candidate_cik", "candidate_permno_sp500", "candidate_permno_ipo"]].ne("").any(axis=1)
    spans["link_status"] = "unlinked"
    spans.loc[has_candidate, "link_status"] = "name_only_candidate"
    spans["link_method"] = ""
    spans.loc[has_candidate, "link_method"] = "exact_full_name_unique_reference"
    return spans


def main() -> None:
    paths = sorted((config.RAW / "fraser_rows").glob("*.parquet"))
    spans, quality = collect(paths)
    spans = link_candidates(spans, reference_names())
    spans["source"] = "fraser_bank_quotation"
    spans["source_url"] = SOURCE_URL
    spans["evidence_kind"] = "archival_name_evidence"
    spans["date_basis"] = "publication_issue_month"
    spans["date_precision"] = "month"
    spans["continuity_inferred"] = False
    spans["section_is_exchange_verified"] = False
    spans["note"] = ("OCR name evidence only; first/last publication months do not establish continuous listing dates "
                     "or an issuer identity. Section labels are unverified OCR classifications. No ticker mapping "
                     "is inferred. Candidate identifiers require independent corroboration.")
    spans = spans.sort_values(["key", "section"]).reset_index(drop=True)
    config.write_parquet_atomic(spans, config.OUT / "fraser_listings.parquet")
    quality.update({"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "archival_name_evidence_rows": len(spans),
                    "candidate_link_rows": int(spans["link_status"].eq("name_only_candidate").sum()),
                    "confirmed_cik_rows": 0, "ticker_mapping_rows": 0,
                    "date_precision": "month", "continuous_listing_spans_inferred": False})
    path = config.OUT / "fraser_quality.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(quality, indent=2), encoding="utf-8")
    os.replace(tmp, path)
    print(f"fraser: {quality['input_rows']:,} cached rows, {quality['accepted_candidate_rows']:,} accepted, "
          f"{quality['rejected_rows']:,} rejected", flush=True)
    print(f"fraser: {len(spans):,} archival name evidence rows, {quality['candidate_link_rows']:,} candidate name "
          "links, 0 confirmed CIKs, 0 ticker mappings", flush=True)


if __name__ == "__main__":
    main()
