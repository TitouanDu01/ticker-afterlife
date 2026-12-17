"""Score-blind metadata audit for a prospective contextual issuer experiment.

No model, prediction, outcome-based row selection or experiment freeze occurs.
Massive supplies query observations and exclusion-only components; it supplies
no candidate identities, aliases or candidate date claims. Registry aliases are
retrospectively maintained SEC names, not proof of investor-time availability.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from ticker_afterlife.symbols import canonical
from prepare_unseen_ml_round4 import alias_keys

ERAS = ((2003, 2009), (2010, 2016), (2017, 2021), (2022, 2026))
FORMER = re.compile(r"\b(?:prior to|formerly|previously|former|changed|until)\b", re.I)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clean_cik(value) -> str:
    text = re.sub(r"\.0$", "", str(value).strip()).lstrip("0")
    return text if re.fullmatch(r"[1-9]\d*", text) else ""


def registry_names(root: Path = ROOT) -> pd.DataFrame:
    profiles = pd.read_parquet(root / "data/release/sec_issuers.parquet", columns=["cik", "name"])
    former = pd.read_parquet(root / "data/release/sec_name_history.parquet", columns=["cik", "name"])
    out = pd.concat([profiles.assign(alias_kind="current_registry_name"),
                     former.assign(alias_kind="former_registry_name")], ignore_index=True).fillna("")
    out["cik"] = out.cik.map(clean_cik)
    return out.loc[out.cik.ne("") & out.name.ne("")].drop_duplicates().reset_index(drop=True)


def consumed_reassignment_ciks(root: Path = ROOT) -> tuple[set[str], dict]:
    """Rebuild only the old experiment's source-identity exclusion graph."""
    path = root / "data/experiments/reassignment_pilot_v1/episodes.csv"
    episodes = pd.read_csv(path, usecols=["component", "split", "old_cik", "return_cik"],
                           dtype=str, keep_default_na=False)
    selected = episodes.loc[episodes.split.isin(["train", "validation", "test"])]
    wanted = set(selected.component)
    reviewed = json.loads((root / "data/experiments/reassignment_pilot_v1/reviewed_exclusions.json").read_text(encoding="utf-8"))
    reviewed_nodes = {item if item.startswith("C:") else "T:" + item for item in reviewed}
    parent = {}

    def find(node):
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for raw in sorted((root / "data/raw/massive_hist").glob("*.parquet")):
        frame = pd.read_parquet(raw, columns=["ticker", "cik"]).fillna("")
        for ticker, cik in frame.itertuples(index=False, name=None):
            a = find("T:" + str(ticker).strip())
            cik = clean_cik(cik)
            if cik:
                b = find("C:" + cik)
                if a != b:
                    parent[max(a, b)] = min(a, b)
    groups = {}
    for node in list(parent):
        groups.setdefault(find(node), []).append(node)
    matched, ciks, reviewed_ciks, reviewed_components = set(), set(), set(), set()
    for nodes in groups.values():
        key = hashlib.sha256("\n".join(sorted(nodes)).encode()).hexdigest()
        if key in wanted:
            matched.add(key)
            ciks.update(node[2:] for node in nodes if node.startswith("C:"))
        if set(nodes) & reviewed_nodes:
            reviewed_components.add(key)
            reviewed_ciks.update(node[2:] for node in nodes if node.startswith("C:"))
    if matched != wanted:
        raise ValueError("Saved reassignment components were not exactly reconstructed")
    displayed = (set(selected.old_cik) | set(selected.return_cik)) - {""}
    return ciks | reviewed_ciks, {"selected_components": len(wanted), "displayed_CIKs": len(displayed),
                  "whole_component_CIKs": len(ciks), "reviewed_components": len(reviewed_components),
                  "reviewed_component_CIKs": len(reviewed_ciks),
                  "saved_component_hashes_reproduced": True}


def build_exclusions(root: Path = ROOT, include_reassignment: bool = True):
    """Return blocked CIKs/aliases and aggregate provenance, never old scores."""
    pool = root / "data/experiments/round4_unseen/pool_historical_stock"
    stage = root / "data/experiments/round5_precision"
    families = pd.read_parquet(pool / "family_components.parquet", columns=["cik", "component_id"]).astype(str)
    blocked = set(pd.read_csv(stage / "excluded_components.csv", dtype=str).component_id)
    for filename in ("new_training.parquet", "validation.parquet", "final_scores.parquet"):
        # Only endpoint exclusion metadata is projected; outcomes/scores are not loaded.
        frame = pd.read_parquet(stage / filename, columns=["component_id_a", "component_id_b"])
        blocked.update(frame.component_id_a)
        blocked.update(frame.component_id_b)
    ciks = set(families.loc[families.component_id.isin(blocked), "cik"])
    aliases = set(json.loads((stage / "excluded_alias_keys.json").read_text(encoding="utf-8")))
    reviewed_path = root / "data/experiments/reassignment_pilot_v1/reviewed_exclusions.json"
    reviewed = json.loads(reviewed_path.read_text(encoding="utf-8"))
    ciks.update(item[2:] for item in reviewed if item.startswith("C:"))
    pilot_info = {"included": False}
    if include_reassignment:
        extra, pilot_info = consumed_reassignment_ciks(root)
        ciks.update(extra)
        pilot_info["included"] = True
    names = registry_names(root)
    by_cik = {}
    for cik, name in names[["cik", "name"]].itertuples(index=False, name=None):
        by_cik.setdefault(cik, set()).update(alias_keys(name))
    owner = families.set_index("cik").component_id.to_dict()
    members = families.groupby("component_id").cik.agg(set).to_dict()
    for iteration in range(25):
        before = len(ciks), len(aliases)
        ciks.update(cik for cik, keys in by_cik.items() if keys & aliases)
        components = {owner[cik] for cik in ciks if cik in owner}
        for component in components:
            ciks.update(members[component])
        for cik in ciks:
            aliases.update(by_cik.get(cik, set()))
        if before == (len(ciks), len(aliases)):
            break
    else:
        raise ValueError("Exclusion closure did not converge")
    metadata = {"blocked_CIKs": len(ciks), "blocked_alias_keys": len(aliases),
                "prior_component_ids": len(blocked), "closure_iterations": iteration + 1,
                "reassignment": pilot_info,
                "reviewed_tickers": sorted(item for item in reviewed if not item.startswith("C:")),
                "scope": "Known cached CIK/alias-family closure, not a complete ultimate-parent map"}
    return ciks, aliases, metadata


def independent_claims(root: Path = ROOT) -> pd.DataFrame:
    """Native SEC observations and filer-stated symbols; no compiled names."""
    source_dir = root / "data/raw/snap/sec_daily"
    parts = []
    for path in sorted(source_dir.glob("*.parquet")):
        frame = pd.read_parquet(path, columns=["ticker", "cik", "name", "exchange"]).fillna("")
        frame["observed_date"] = path.stem
        parts.append(frame)
    sec = pd.concat(parts, ignore_index=True)
    sec["ticker"] = sec.ticker.map(canonical)
    sec["cik"] = sec.cik.map(clean_cik)
    # Identical observed metadata has an observation envelope, never a claimed lifetime.
    sec = sec.groupby(["ticker", "cik", "name", "exchange"], as_index=False).agg(
        first_observed=("observed_date", "min"), last_observed=("observed_date", "max"),
        observations=("observed_date", "size"),
        observed_dates_json=("observed_date", lambda dates: json.dumps(sorted(set(dates)))))
    sec["source"] = "sec_daily"
    sec["date_basis"] = "source_snapshot_observation_envelope_not_continuous_validity"
    sec["source_path"] = source_dir.relative_to(root).as_posix()
    sec["sentence"] = ""
    tenk_path = root / "data/release/tenk_symbol_mentions.parquet"
    tenk = pd.read_parquet(tenk_path).fillna("")
    tenk["ticker"] = tenk.ticker.map(canonical)
    tenk["cik"] = tenk.cik.map(clean_cik)
    tenk = tenk.loc[~tenk.sentence.str.contains(FORMER) & tenk.cik.ne("")
                    & tenk.ticker.str.fullmatch(r"[A-Z]{1,5}(?:\.[A-Z])?")].copy()
    tenk = tenk.drop_duplicates(["cik", "year", "ticker"])
    # Preserve the original collector's conflicting-filer protection.
    tenk = tenk.loc[tenk.groupby(["year", "ticker"]).cik.transform("nunique").eq(1)].copy()
    tenk["first_observed"] = tenk.year.astype(str) + "-01-01"
    tenk["last_observed"] = tenk.year.astype(str) + "-12-31"
    tenk["source"] = "tenk_item5"
    tenk["name"] = ""  # Current SEC names may augment aliases separately, never backdate them.
    tenk["exchange"] = ""
    tenk["observations"] = 1
    tenk["observed_dates_json"] = "[]"  # A report year is not an observed filing day.
    tenk["date_basis"] = "report_year_soft_interval_not_filing_or_publication_date"
    tenk["source_path"] = tenk_path.relative_to(root).as_posix() + "#" + tenk.file.astype(str)
    columns = ["ticker", "cik", "name", "exchange", "source", "first_observed",
               "last_observed", "observations", "observed_dates_json", "date_basis", "source_path", "sentence"]
    return pd.concat([sec[columns], tenk[columns]], ignore_index=True)


def sample_queries(blocked_ciks: set[str], blocked_aliases: set[str], root: Path = ROOT,
                   cap_per_issuer_era: int = 1) -> pd.DataFrame:
    """Aggregate-audit sample only; caller must separately register any experiment."""
    parts = []
    name_cache = {}
    for path in sorted((root / "data/raw/massive_hist").glob("*.parquet")):
        frame = pd.read_parquet(path, columns=["ticker", "cik", "name", "type", "primary_exchange"]).fillna("")
        if frame.empty:
            continue
        frame["cik"] = frame.cik.map(clean_cik)
        frame = frame.loc[frame.ticker.str.fullmatch(r"[A-Z]{1,5}") & frame.cik.ne("")
                          & ~frame.cik.isin(blocked_ciks) & frame.type.isin(["CS", "ADRC"])
                          & frame.primary_exchange.isin(["XNYS", "XNAS"])].copy()
        for name in frame.name.unique():
            name_cache.setdefault(name, bool(alias_keys(name) & blocked_aliases))
        frame = frame.loc[frame.name.map(name_cache).eq(False)].copy()
        frame["date"] = path.stem
        frame["year"] = int(path.stem[:4])
        frame["source_path"] = path.relative_to(root).as_posix()
        frame["era"] = next(f"{start}-{end}" for start, end in ERAS if start <= int(path.stem[:4]) <= end)
        parts.append(frame)
    all_queries = pd.concat(parts, ignore_index=True)
    all_queries["query_hash"] = [hashlib.sha256(("context-audit-v1|" + "|".join(values)).encode()).hexdigest()
                                 for values in all_queries[["cik", "ticker", "date", "name"]].itertuples(index=False, name=None)]
    return all_queries.sort_values("query_hash").groupby(["cik", "era"], group_keys=False).head(cap_per_issuer_era).reset_index(drop=True)


def main():
    ciks, aliases, exclusions = build_exclusions()
    claims = independent_claims()
    claims = claims.loc[~claims.cik.isin(ciks)].copy()
    registry = registry_names()
    registry = registry.loc[~registry.cik.isin(ciks)].copy()
    if any(alias_keys(name) & aliases for name in registry.name):
        raise ValueError("Fresh registry aliases intersect an excluded alias")
    candidates = claims.groupby("ticker").cik.agg(set).to_dict()
    queries = sample_queries(ciks, aliases)
    queries["candidate_count"] = queries.ticker.map(lambda ticker: len(candidates.get(ticker, set())))
    queries["label_available"] = [cik in candidates.get(ticker, set()) for ticker, cik in zip(queries.ticker, queries.cik)]
    def summary(frame):
        return {"queries": len(frame), "target_CIKs": int(frame.cik.nunique()),
                "no_exact_ticker_candidates": int(frame.candidate_count.eq(0).sum()),
                "correct_CIK_in_exact_candidates": int(frame.label_available.sum()),
                "two_or_more_exact_candidates": int(frame.candidate_count.ge(2).sum()),
                "CIKs_with_competing_exact_candidates": int(frame.loc[frame.candidate_count.ge(2), "cik"].nunique())}
    result = {"scope": "Score-blind feasibility only; no scores, fits, saved query cohort or experiment freeze",
              "exclusions": exclusions,
              "catalog": {"fresh_registry_CIKs": int(registry.cik.nunique()), "fresh_registry_name_rows": len(registry),
                          "fresh_native_claims": len(claims), "fresh_ticker_CIK_pairs": len(claims[["ticker", "cik"]].drop_duplicates()),
                          "by_source": claims.source.value_counts().to_dict()},
              "query_sampling": "Lowest SHA per native CIK and era, cap1; actual Massive CS/ADRC bare1-5letter observations only",
              "all": summary(queries), "by_era": {str(era): summary(part) for era, part in queries.groupby("era")},
              "by_selected_year": {str(year): summary(part) for year, part in queries.groupby("year")},
              "quarantined_or_non_native_excluded": ["wb_sec_company_tickers", "sec_fiche", "cmu_2008", "edgar_fts", "regsho", "openfigi_last"],
              "limitations": ["Exact ticker candidate coverage is weak; name-based registry retrieval is proposed but not scored here.",
                              "SEC registry current/former names are retrospective maintained aliases, not contemporaneous stock or publication proof.",
                              "10-K report-year clocks are soft and document ticker extraction can be wrong; own-filer CIK does not prove every mention describes its equity.",
                              "SEC snapshot envelopes are observations, not continuous ownership intervals.",
                              "Complete parent-family exclusions are not established; Massive is wholly absent from candidate identities and aliases."]}
    output = ROOT / "data/validation/contextual_feasibility_20261115.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": output.relative_to(ROOT).as_posix(), "exclusions": exclusions,
                      "catalog": result["catalog"], "by_era": result["by_era"]}, indent=2))


if __name__ == "__main__":
    main()
