"""Write docs/STATUS.md from data/state/last_update.json (committed daily)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ticker_afterlife import config  # noqa: E402
import pandas as pd


def _scope_lines() -> list[str]:
    path = config.OUT / "identity.parquet"
    if not path.exists():
        return []
    frame = pd.read_parquet(path)
    if "scope" not in frame:
        return []
    core = frame[frame["scope"] == "nyse_nasdaq_stock"]
    counts = frame["scope"].value_counts()
    return ["", "## Project scope: stocks on the NYSE or the NASDAQ", "",
            "| Measure | Value |", "|---|---|",
            f"| Periods in scope | {len(core):,} |",
            f"| Tickers in scope | {core['ticker'].nunique():,} |",
            f"| Issuers in scope | {core['issuer_id'].nunique():,} |",
            f"| In-scope periods open in the release | {int(core['is_active'].sum()):,} |",
            f"| In-scope periods starting before 1993 | {int((core['valid_from'] < '1993-01-01').sum()):,} |",
            f"| Periods with unknown exchange or security type | {int(counts.get('unknown', 0)):,} |",
            f"| Periods on another venue (OTC, NYSE American, Arca, Cboe) | {int(counts.get('other_venue', 0)):,} |",
            f"| Other securities (funds, warrants, units, preferred) | {int(counts.get('other_security', 0)):,} |"]


def main() -> None:
    status = json.loads((config.STATE / "last_update.json").read_text())
    audit_path = config.OUT / "quality_report.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.exists() else {}
    # Local rebuilds and backfills also change the release. Derive sizes from
    # current artifacts instead of repeating stale counts from a daily run.
    for filename, column, key in [("identity", None, "identity_rows"), ("tickers", None, "tickers"),
                                  ("events", None, "events"), ("identity", "is_active", "active_segments"),
                                  ("tickers", "reused", "reused_tickers")]:
        path = config.OUT / f"{filename}.parquet"
        if path.exists():
            frame = pd.read_parquet(path, columns=[column] if column else None)
            status[key] = int(frame[column].sum()) if column else len(frame)
    lines = [
        "# Data status", "",
        f"Last source-update run: **{status['updated_utc']}**", "",
        *([f"Last audited local rebuild: **{status['rebuilt_utc']}**", ""] if status.get("rebuilt_utc") else []),
        *([f"Latest release audit: **{audit['generated_utc']}**", ""] if audit.get("generated_utc") else []),
        "| Measure | Value |", "|---|---|",
        f"| Ticker x issuer periods | {status['identity_rows']:,} |",
        f"| Distinct tickers | {status['tickers']:,} |",
        f"| Tickers used by 2+ different companies | {status['reused_tickers']:,} |",
        f"| Periods open in the release | {status['active_segments']:,} |",
        f"| Dated events | {status['events']:,} |",
        f"| Changes detected in this run | {status['changes_today']:,} |",
        *_scope_lines(),
        "", "## Run log", "", *[f"- {line}" for line in status["log"]], "",
    ]
    universe_path = config.OUT / "universe.parquet"
    if universe_path.exists():
        universe = pd.read_parquet(universe_path, columns=["has_resolved_identity", "vendor_delisted_unconfirmed"])
        lines += ["## Discovery inventory", "",
                  f"- Unique evidenced or observed tickers: {len(universe):,}",
                  f"- Evidence-only tickers: {int((~universe['has_resolved_identity']).sum()):,}",
                  f"- Unconfirmed vendor-delisted flags: {int(universe['vendor_delisted_unconfirmed'].sum()):,}", "",
                  "Inventory counts do not establish exhaustive market coverage or confirmed delistings.", ""]
    ftd_path = config.OUT / "ftd_evidence.parquet"
    if ftd_path.exists():
        ftd = pd.read_parquet(ftd_path, columns=["ticker", "cusip"])
        lines += ["## Additional evidence and reviewed security examples", "",
                  f"- SEC settlement evidence envelopes: {len(ftd):,}",
                  f"- Symbols in these envelopes: {ftd['ticker'].nunique():,}",
                  f"- CUSIPs in these envelopes: {ftd['cusip'].nunique():,}"]
        for table, label in (("security_events", "Reviewed security events"),
                             ("security_episodes", "Bounded security/venue episodes"),
                             ("symbol_gap_exclusions", "Primary-verified issuer-scoped ticker exclusions")):
            path = config.OUT / f"{table}.parquet"
            if path.exists():
                lines.append(f"- {label}: {len(pd.read_parquet(path)):,}")
        lines += ["", "Settlement observations are not trading records. Curated security examples "
                  "do not constitute a complete security master or an independent benchmark.", ""]
    historical_path = config.OUT / "historical_document_evidence.parquet"
    if historical_path.exists():
        historical = pd.read_parquet(historical_path)
        lines += ["## Historical document additions", "",
                  f"- Attributed publication claims: {len(historical):,}",
                  f"- Distinct symbols in these claims: {historical['ticker'].nunique():,}",
                  "", "Mailing-list inventories and NMS status notices add discovery evidence. "
                  "They do not establish CIKs, complete listing histories or trading boundaries.", ""]
    nyse_path = config.OUT / "nyse_action_evidence.parquet"
    if nyse_path.exists():
        frame = pd.read_parquet(nyse_path, columns=["ticker"])
        lines += ["## Bounded primary NYSE action sample", "",
                  f"- Accepted action claims: {len(frame):,}",
                  f"- Distinct symbols in these claims: {frame.ticker.nunique():,}", "",
                  "Effective action dates are distinct from source-update and original publication clocks. "
                  "Complex symbols remain quarantined and the bounded queries do not establish complete exchange history.", ""]
    integration = config.DATA / "validation/verified_sec_integration_20261115/promoted.json"
    if integration.exists():
        detail = json.loads(integration.read_text(encoding="utf-8"))
        lines += ["## Verified SEC additions — 15 November 2026", "",
                  f"Integrated at **{detail['at_utc']}**. Reviewed all 542 raw-symbol leads; 530 were already known after spelling normalization. "
                  "Admitted 500 current associations, including seven actual new symbols; retained 42 unresolved leads. "
                  "Nine filing-date observations are separate from current retrieval dates. Old full sec_daily runs remain unchanged.", "",
                  "[Source integration and graph](VERIFIED_SEC_INTEGRATION_20261115.md). "
                  "[Historical coverage and its limits](HISTORICAL_COVERAGE_EXPLAINED.md).", ""]
    current_ml = config.DATA / "experiments/contextual_issuer_pilot_v2/summary.json"
    if current_ml.exists():
        result = json.loads(current_ml.read_text(encoding="utf-8"))["metrics"]
        machine, rule = result["contextual_ML"], result["same_K_rule"]
        lines += ["## Fresh external-exchange ML study", "",
                  f"NYSE American/AMEX test: ML {machine['correct_issuer_assignments']}/{machine['all_queries']} "
                  f"source-CIK agreements versus {rule['correct_issuer_assignments']}/{rule['all_queries']} for the DEV-selected same-candidate rule. "
                  "This is a new exchange cohort, not a direct improvement percentage over the earlier NYSE/Nasdaq test. "
                  "Abstentions never count as issuer-correct; source agreement is not independently verified legal/security identity.", "",
                  "[Frozen protocol, results and graph](../data/experiments/contextual_issuer_pilot_v2/report.md).", ""]
    (config.ROOT / "docs" / "STATUS.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
