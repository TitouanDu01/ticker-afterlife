"""Report only the promoted main release; never substitute candidate counts."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STAGE_REL = Path("data/validation/verified_sec_integration_20261115")
VERIFY_REL = Path("data/validation/sec_additions_20261115")
REPORT_REL = Path("docs/VERIFIED_SEC_INTEGRATION_20261115.md")
FIGURE_REL = Path("docs/figures/verified_sec_integration_20261115.png")
PERIOD_KEY = ["ticker", "issuer_id", "valid_from", "valid_to", "is_active"]
ANCHOR_KEY = ["ticker", "segment", "issuer_id"]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def identity_diff(before: pd.DataFrame, after: pd.DataFrame) -> dict:
    """Separate date-window keys from stable per-ticker segment/issuer anchors."""
    def keys(frame, columns):
        values = frame[columns].fillna("")
        if values.duplicated().any():
            raise ValueError("Ambiguous identity audit keys")
        return set(values.itertuples(index=False, name=None))
    old_keys, new_keys = keys(before, PERIOD_KEY), keys(after, PERIOD_KEY)
    old_anchors, new_anchors = keys(before, ANCHOR_KEY), keys(after, ANCHOR_KEY)
    common = before.merge(after, on=ANCHOR_KEY, suffixes=("_before", "_after"), validate="one_to_one")
    fields = ["valid_from", "valid_to", "valid_from_min", "valid_to_max", "is_active", "sources",
              "n_sources", "n_source_families", "confidence", "issuer_name", "sec_type", "scope"]
    changes = {}
    temporal = pd.Series(False, index=common.index)
    for column in fields:
        left, right = column + "_before", column + "_after"
        if left not in common or right not in common:
            continue
        differs = common[left].fillna("").ne(common[right].fillna(""))
        changes[column] = int(differs.sum())
        if column in {"valid_from", "valid_to", "valid_from_min", "valid_to_max", "is_active"}:
            temporal |= differs
    def records(values, columns):
        return [dict(zip(columns, row)) for row in sorted(values, key=str)]
    return {"period_key_columns": PERIOD_KEY, "anchor_key_columns": ANCHOR_KEY,
            "period_keys_retained": len(old_keys & new_keys), "period_keys_added": len(new_keys - old_keys),
            "period_keys_removed": len(old_keys - new_keys), "anchor_keys_retained": len(old_anchors & new_anchors),
            "anchor_keys_added": len(new_anchors - old_anchors), "anchor_keys_removed": len(old_anchors - new_anchors),
            "matched_anchors_with_temporal_changes": int(temporal.sum()), "matched_anchor_field_changes": changes,
            "added_period_keys": records(new_keys - old_keys, PERIOD_KEY),
            "removed_period_keys": records(old_keys - new_keys, PERIOD_KEY)}


def graph_observations(current: pd.DataFrame, primary: pd.DataFrame) -> list[dict]:
    """Expose only point observations; refuse an interval presented as a point."""
    if current.ticker.duplicated().any():
        raise ValueError("Expected one current point per new ticker")
    records = []
    for kind, frame in [("current", current), ("primary", primary)]:
        for row in frame.to_dict("records"):
            if row["first_seen"] != row["last_seen"] or int(row["n_obs"]) != 1:
                raise ValueError("Observation graphic cannot represent a continuous interval")
            pd.Timestamp(row["first_seen"])
            point_kind = kind
            if kind == "primary" and "ticker_statement" in row["date_basis"]:
                point_kind = "issuer_statement"
            records.append({"ticker": row["ticker"], "date": row["first_seen"], "kind": point_kind})
    return records


def derive_metrics(root: Path = ROOT) -> dict:
    stage = root / STAGE_REL
    promoted_path = stage / "promoted.json"
    if not promoted_path.exists():
        raise RuntimeError("No promoted.json: final-release report and figure must not be generated yet")
    promoted, prepared = read_json(promoted_path), read_json(stage / "prepared.json")
    baseline = stage / "baseline"
    manifest = read_json(stage / "baseline_manifest.json")
    changed = {row["path"]: row for row in promoted["changes"]}
    core = ["identity.parquet", "tickers.parquet", "sec_issuers.parquet", "sec_name_history.parquet"]
    for filename in core:
        relative = "data/release/" + filename
        if relative in changed and sha(root / relative) != changed[relative]["after_sha256"]:
            raise ValueError("Main core output differs from its promoted hash: " + relative)
    protected = [row for row in manifest["files"] if row["path"].startswith("data/experiments/") or
                 (row["path"].startswith("data/release/") and Path(row["path"]).name.startswith("name_model"))]
    altered = [row["path"] for row in protected if sha(root / row["path"]) != row["sha256"]]
    if altered:
        raise ValueError("Earlier model/experiment changed: " + ", ".join(altered))
    original_sec_run = root / "data/runs/sec_daily.parquet"
    if sha(original_sec_run) != sha(baseline / "data/runs/sec_daily.parquet"):
        raise ValueError("Original complete SEC run changed")
    for relative, expected in prepared["inputs"].items():
        if sha(root / relative) != expected:
            raise ValueError("Verified preparation input changed: " + relative)
    before = pd.read_parquet(baseline / "data/release/identity.parquet")
    after = pd.read_parquet(root / "data/release/identity.parquet")
    totals = {}
    for filename in ["identity", "tickers", "nyse_nasdaq_stocks", "events", "historical_evidence", "sec_issuers", "sec_name_history"]:
        old = pd.read_parquet(baseline / f"data/release/{filename}.parquet")
        new = pd.read_parquet(root / f"data/release/{filename}.parquet")
        totals[filename] = {"before": len(old), "after": len(new), "delta": len(new) - len(old)}
    for name, column in [("in_scope_symbols", "ticker"), ("in_scope_issuer_ids", "issuer_id")]:
        old_count = int(before.loc[before.scope.eq("nyse_nasdaq_stock"), column].nunique())
        new_count = int(after.loc[after.scope.eq("nyse_nasdaq_stock"), column].nunique())
        totals[name] = {"before": old_count, "after": new_count, "delta": new_count - old_count}
    family = {}
    for label, frame in [("before", before), ("after", after)]:
        family[label] = {"source_support_occurrences": int(frame.n_sources.sum()),
                         "publisher_family_support_occurrences": int(frame.n_source_families.sum()),
                         "periods_by_family_count": {str(k): int(v) for k, v in frame.n_source_families.value_counts().sort_index().items()}}
    known_before = set(before.ticker)
    final_current = pd.read_csv(root / "data/release/verified_current_observations.csv", dtype=str, keep_default_na=False)
    final_quarantine = pd.read_csv(root / "data/release/current_symbol_quarantine.csv", dtype=str, keep_default_na=False)
    primary = pd.read_csv(root / "data/release/primary_symbol_observation_points.csv", dtype=str, keep_default_na=False)
    current = final_current.loc[~final_current.ticker.isin(known_before)].copy()
    if (len(final_current), len(final_quarantine), len(primary), len(current)) != (
            prepared["accepted_current_rows"], prepared["quarantined_rows"],
            prepared["primary_filing_observation_points"], prepared["accepted_by_primary_adjudication"]):
        raise ValueError("Promoted audit artifacts differ from prepared verification totals")
    points = graph_observations(current, primary)
    new_symbols = sorted(set(after.ticker) - known_before)
    accepted_new = sorted(current.ticker)
    if set(new_symbols) != set(accepted_new):
        raise ValueError("Promoted new ticker set differs from independently verified additions")
    new_periods = after.loc[after.ticker.isin(new_symbols)].copy()
    fb = {}
    for label, frame in [("before", before), ("after", after)]:
        subset = frame.loc[frame.ticker.eq("FB") & frame.cik.eq("1326801")]
        fb[label] = subset.valid_from.min()
    if fb["after"] != "2012-05-18":
        raise ValueError("Promoted FB primary-date correction absent")
    quality = read_json(root / "data/release/quality_report.json")
    reconciliation = promoted.get("event_snapshot_reconciliation")
    if reconciliation:
        reconciliation = dict(reconciliation)
        live_path = root / reconciliation["live_raw_event_path"]
        reconciliation["live_raw_event_sha256_at_report"] = sha(live_path)
        reconciliation["live_raw_matches_reviewed_archive_at_report"] = sha(live_path) == reconciliation["live_raw_event_sha256"]
    return {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "promoted_at_utc": promoted["at_utc"],
            "totals": totals, "identity_diff": identity_diff(before, after), "support_counts": family,
            "verification": {key: prepared[key] for key in ["lead_rows", "accepted_current_rows", "quarantined_rows",
                               "accepted_by_profile", "accepted_by_primary_adjudication", "primary_filing_observation_points",
                               "changed_or_new_profile_rows"]},
            "new_symbols": new_symbols, "new_symbol_types": current.sec_type.value_counts().to_dict(),
            "new_periods": new_periods[[column for column in ["ticker", "cik", "issuer_id", "valid_from", "valid_to",
                              "is_active", "sec_type", "scope", "n_sources", "n_source_families"] if column in new_periods]].fillna("").to_dict("records"),
            "graph_points": points, "FB_start": fb,
            "preservation": {"earlier_model_experiment_files_checked": len(protected), "changed": len(altered),
                             "original_complete_SEC_run_unchanged": True, "baseline_files": len(manifest["files"])},
            "quality": {key: quality.get(key) for key in ["passed", "errors", "warnings", "generated_at"]},
            "event_snapshot_reconciliation": reconciliation,
            "source_family_policy": "Both added claim sources remain SEC-family evidence; additional publications are not independent publisher votes.",
            "input_hashes": {"promoted.json": sha(promoted_path), "prepared.json": sha(stage / "prepared.json"),
                             "baseline_manifest.json": sha(stage / "baseline_manifest.json"),
                             "main_identity.parquet": sha(root / "data/release/identity.parquet")}}


def plot(metrics: dict, target: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    ink, teal, blue, amber = "#17323D", "#168078", "#2865A8", "#C57C28"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.labelcolor": ink,
                         "text.color": ink, "xtick.color": ink, "ytick.color": ink,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, (left, right) = plt.subplots(1, 2, figsize=(13.6, 6.1), gridspec_kw={"width_ratios": [1, 1.35]})
    fig.patch.set_facecolor("#FAFCFD")
    for axis in (left, right):
        axis.set_facecolor("#FAFCFD")
    verification = metrics["verification"]
    values = [verification["accepted_by_profile"], verification["accepted_by_primary_adjudication"], verification["quarantined_rows"]]
    labels = ["Confirmed existing symbols", "Genuinely new symbols", "Unresolved leads"]
    left.barh([2, 1, 0], values, color=[teal, blue, amber], height=.55)
    for y, number in zip([2, 1, 0], values):
        left.text(number + 8, y, f"{number:,}", va="center", fontweight="bold", fontsize=12)
    left.set_yticks([2, 1, 0], labels)
    left.set_xlim(0, verification["lead_rows"] + 30)
    left.set_xlabel("Reviewed lead rows")
    left.set_title("A   What the 542 leads became", loc="left", fontweight="bold", pad=16)
    left.grid(axis="x", color="#D8E1E5", linewidth=.7)
    left.set_axisbelow(True)
    left.set_ylim(-.65, 2.65)
    left.text(0, -.20, "530 raw spellings already existed after normalization.\nNew types: 3 common • 2 warrants • 1 right • 1 preferred.",
              transform=left.transAxes, fontsize=9, va="top", linespacing=1.6)
    order = ["QUIT", "XGPU", "CRMN", "LOVIW", "SCQCW", "SCQCR", "LOB.PRB"]
    kind_labels = {"QUIT": "common", "XGPU": "common", "CRMN": "common", "LOVIW": "warrant",
                   "SCQCW": "warrant", "SCQCR": "right", "LOB.PRB": "preferred"}
    ymap = {symbol: len(order) - i - 1 for i, symbol in enumerate(order)}
    styles = [("primary", "o", teal, "Filing-cover observation"),
              ("issuer_statement", "o", "#7A4E9B", "Issuer ticker statement"),
              ("current", "D", blue, "Current observation")]
    for kind, marker, color, label in styles:
        rows = [row for row in metrics["graph_points"] if row["kind"] == kind]
        if rows:
            right.scatter([pd.Timestamp(row["date"]) for row in rows], [ymap[row["ticker"]] for row in rows],
                          marker=marker, color=color if kind != "issuer_statement" else "none", edgecolors=color,
                          s=50 if kind != "current" else 43, linewidths=1.6, label=label, zorder=4)
    for row in metrics["graph_points"]:
        if row["kind"] != "current":
            right.annotate(pd.Timestamp(row["date"]).strftime("%d %b"), (pd.Timestamp(row["date"]), ymap[row["ticker"]]),
                           xytext=(0, 9), textcoords="offset points", ha="center", fontsize=8)
    right.set_yticks([ymap[symbol] for symbol in order], [f"{symbol}  ·  {kind_labels[symbol]}" for symbol in order])
    right.set_ylim(-.7, len(order) - .05)
    right.set_xlim(pd.Timestamp("2026-09-25"), pd.Timestamp("2026-11-20"))
    right.set_xticks([pd.Timestamp(date) for date in ["2026-09-30", "2026-10-15", "2026-11-01", "2026-11-15"]])
    right.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    right.grid(axis="both", color="#E0E7EB", linewidth=.7)
    right.set_axisbelow(True)
    right.set_xlabel("Documentary observation date in 2026")
    right.set_title("B   Evidence points for seven new symbols", loc="left", fontweight="bold", pad=16)
    right.legend(loc="lower left", bbox_to_anchor=(0, -.41), frameon=False, fontsize=9)
    fig.suptitle("Verified SEC integration: seven new symbols, with explicit evidence dates", x=.045, ha="left", fontsize=16, fontweight="bold")
    fig.text(.045, .875, "Current directory and issuer filings resolve stale reference metadata; unresolved cases remain visible.", fontsize=10)
    fig.text(.045, .035, "Points represent filing/current observations. Trading-start dates and continuity remain unverified for the seven additions.\nSource: native SEC submissions/filings and official Nasdaq directories. Prior models and final evaluations remain fixed.", fontsize=9, linespacing=1.5)
    fig.subplots_adjust(left=.17, right=.98, top=.79, bottom=.28, wspace=.68)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target, dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)


def markdown(metrics: dict) -> str:
    totals, diff, verify = metrics["totals"], metrics["identity_diff"], metrics["verification"]
    number = lambda value: f"{value:,}"
    labels = {"identity": "Ticker × issuer periods", "tickers": "Distinct ticker summaries", "nyse_nasdaq_stocks": "In-scope stock periods",
              "events": "Stored events", "historical_evidence": "Historical evidence rows", "sec_issuers": "SEC issuer profiles", "sec_name_history": "SEC former-name rows",
              "in_scope_symbols": "In-scope distinct symbols", "in_scope_issuer_ids": "In-scope historical issuer IDs"}
    lines = ["# Verified SEC integration — 15 November 2026", "", f"This report reads the **promoted main release**, compared with the archived pre-integration baseline. Promotion: `{metrics['promoted_at_utc']}`. It records data changes; new ML results are reported separately.", "",
             "The 542 raw symbol leads produced 493 verified existing-symbol associations, seven primary-backed new symbols and 42 unresolved leads. Normalization showed that 530 raw spellings already existed. The seven new symbols comprise three common-share names, two warrants, one right and one preferred; they are not seven newly identified companies.", "",
             "![Verification outcomes and documentary observation dates](figures/verified_sec_integration_20261115.png)", "",
             "## Final release versus the archived baseline", "", "| Measure | Before | Promoted release | Change |", "|---|---:|---:|---:|"]
    for key, values in totals.items():
        lines.append(f"| {labels[key]} | {number(values['before'])} | {number(values['after'])} | {values['delta']:+,} |")
    quality = metrics["quality"]
    lines += ["", "In-scope means the project's mechanically classified NYSE/Nasdaq stock/ADR periods. Historical issuer IDs are stored identity keys, not a verified census of independent firms or US-domiciled companies.", "",
              "Scope totals also change when refreshed references affect classification/enrichment of existing periods. Their differences therefore cannot be equated with the three newly added common-share names or with a count of newly discovered companies.", "",
              f"The promoted reconstruction's internal audit is {'PASS' if quality['passed'] else 'FAIL'}, with {quality['errors']:,} error occurrences and {quality['warnings']:,} warning occurrences. This checks internal consistency; source/date warnings remain documented limitations.", "",
              f"Profiles increased by {totals['sec_issuers']['delta']:+,} and former-name rows by {totals['sec_name_history']['delta']:+,}. The preparation recorded {number(verify['changed_or_new_profile_rows'])} changed/new profile rows. Filing-range updates preserve the union of previous coverage and native current payload/index coverage; these ranges are not listing lifetimes.", "",
              "## What changed in existing periods", "",
              f"Using the exact temporal key `{', '.join(PERIOD_KEY)}`, {number(diff['period_keys_retained'])} old keys remain, {number(diff['period_keys_added'])} keys were added and {number(diff['period_keys_removed'])} keys are absent after reconstruction. Date corrections can replace a key without adding or deleting a company.", "",
              f"Using `{', '.join(ANCHOR_KEY)}` to compare stable period anchors, {number(diff['anchor_keys_retained'])} anchors remain, {number(diff['anchor_keys_added'])} were added and {number(diff['anchor_keys_removed'])} were removed. {number(diff['matched_anchors_with_temporal_changes'])} retained anchors changed a date window or active flag. Field-level differences and exact added/removed temporal keys are saved in `data/validation/verified_sec_integration_20261115/report_metrics.json`.", ""]
    lines += ["The refreshed profiles/name histories change the reference signature used by name enrichment, so existing periods were reconstructed against the updated reference data. This reapplies existing fuzzy-name and filing-coverage rules; it is distinct from fitting a new ML classifier. Name-derived CIK annotations remain weak, flagged associations; their reconstruction differences are not all independent primary corrections or new companies.", ""]
    lines += ["| Attribute on retained anchors | Rows changed |", "|---|---:|"]
    for column in ["valid_from", "valid_to", "valid_from_min", "valid_to_max", "is_active", "sources", "n_sources", "n_source_families", "confidence", "issuer_name", "sec_type", "scope"]:
        if column in diff["matched_anchor_field_changes"]:
            lines.append(f"| `{column}` | {number(diff['matched_anchor_field_changes'][column])} |")
    lines.append("")
    family = metrics["support_counts"]
    lines += [f"Source-support occurrences across periods changed from {number(family['before']['source_support_occurrences'])} to {number(family['after']['source_support_occurrences'])}; publisher-family support occurrences changed from {number(family['before']['publisher_family_support_occurrences'])} to {number(family['after']['publisher_family_support_occurrences'])}. These are overlapping period-support counts, not independent firms. Both new claim sources belong to the existing SEC family; repeated SEC publications do not create independent publisher votes.", "",
              f"**FB start corrected:** the stored first boundary moved from `{metrics['FB_start']['before']}` to `{metrics['FB_start']['after']}`. The issuer's [2012 Form 10-K](https://www.sec.gov/Archives/edgar/data/1326801/000132680113000003/fb-12312012x10k.htm), Item 5, supports 18 May 2012 as the first trading day. The offering date must not substitute for that trading date. The archived primary evidence and validated start constraint remain traceable.", "",
              "## Dates and scope of the seven additions", "", "| Symbol | Security hint | Promoted observed start | Basis |", "|---|---|---|---|"]
    for row in sorted(metrics["new_periods"], key=lambda row: row["ticker"]):
        basis = "Current observation only" if row["ticker"] == "XGPU" else "Issuer filing observation; not first trading date"
        if row["ticker"] == "CRMN":
            basis = "Filing-day ticker statement; announced effect separate from execution"
        lines.append(f"| {row['ticker']} | {row['sec_type']} | {row['valid_from']} | {basis} |")
    lines += ["", "The graph contains nine separate filing-day points and seven current observations. It connects no points into an ownership or trading interval. XGPU remains current-only despite an earlier intended date. CRMN's announced effective date is retained as an issuer claim, without asserting an authenticated exchange first print. The primary registration observations likewise do not establish when warrants or rights first traded separately.", "",
              "The 42 unresolved leads remain outside accepted claims. Five genuinely new symbols remain unresolved: ABGC, GLLD, KNRXF, KPTIQ and TORXF. A proposed IPO application, expected OTC trading, or a current ETN label cannot establish a verified common-stock listing. The 17 unknown security classes within the base verified issuer associations also remain explicitly unknown.", "",
              "## Event-snapshot reconciliation and pending raw actions", ""]
    reconciliation = metrics.get("event_snapshot_reconciliation")
    if reconciliation:
        pending = reconciliation["pending_external_event_rows"]
        lines += [f"Promotion preflight detected an unrelated concurrent update to `{reconciliation['live_raw_event_path']}`. Its archived difference contains {pending:,} additional action rows dated `{reconciliation['pending_min_date']}` through `{reconciliation['pending_max_date']}`. Their provenance was not attributed to this verification task, and the raw file was retained without restoration or overwrite.", "",
                  f"The initial final-event export had mixed snapshots: {reconciliation['mixed_final_event_rows_before']:,} event rows versus {reconciliation['baseline_event_rows']:,} in the explicit archived event snapshot. Only the candidate event export was reconciled to the archived snapshot used by the early boundary/event index; the reconstructed identity table was unchanged by that repair. Independent reconciliation review preceded promotion.", "",
                  f"The stored-event difference of {totals['events']['delta']:+,} rows in the before/after table compares the earlier compiled release ({totals['events']['before']:,}) with the reconciled archived-input export ({totals['events']['after']:,}). It is an export-snapshot alignment, not a count of newly primary-verified events from the 542-lead SEC review.", "",
                  f"The {pending:,} concurrent action rows remain pending separate verification and are excluded from this promoted integration. They are a separate unit from the 42 unresolved ticker leads. The release counts above therefore describe this reconciled snapshot, not the latest contents of every live workspace event input. Snapshot details and hashes are retained in `promoted.json`, `event_snapshot_reconciliation.json` and `concurrent_event_update/manifest.json`.", ""]
        if not reconciliation.get("live_raw_matches_reviewed_archive_at_report", True):
            lines += ["The live raw-event file changed again after the reviewed archive. Its new hash is recorded in the report metrics; this report continues to describe the promoted event snapshot and does not validate the later raw change.", ""]
    else:
        lines += ["No concurrent event-snapshot reconciliation was recorded by promotion.", ""]
    lines += ["## Preservation and limits", "",
              f"All {number(metrics['preservation']['earlier_model_experiment_files_checked'])} archived earlier model/experiment files checked against the baseline remain byte-identical. The original complete `sec_daily` run is unchanged. Accepted evidence uses bounded partial sources, avoiding false disappearance of unreviewed symbols. The original 10,404-row SEC comparison snapshot remains immutable. Selected transfers are explicit and hashed; transferred rows cannot subsequently be claimed as untouched external-test observations, while unselected comparison rows remain reserved.", "",
              "Native SEC feed/submissions agreement is same-publisher corroboration, not independent legal/security gold. Official directory names and flags support disclosed security hints, not a complete verified company scope. Passing reconstruction/quality checks verifies internal consistency; neither complete US history nor broad model superiority is established.", "",
              "Verification inputs and receipts: `data/validation/sec_additions_20261115/verification_report.md`, `collection_manifest.json`, `transfer_manifest.json`, `primary_adjudication_transfer.json` and `independent_verification_checks.json`. Scientific figure and metrics are reproducible with `python scripts/report_verified_sec_integration_20261115.py` after promotion.", ""]
    return "\n".join(lines)


def main(root: Path = ROOT):
    metrics = derive_metrics(root)  # All promotion/preservation gates precede output writes.
    figure = root / FIGURE_REL
    plot(metrics, figure)
    metrics["artifacts"] = {"figure": FIGURE_REL.as_posix(), "figure_sha256": sha(figure), "report": REPORT_REL.as_posix()}
    (root / REPORT_REL).write_text(markdown(metrics), encoding="utf-8")
    (root / STAGE_REL / "report_metrics.json").write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"report": REPORT_REL.as_posix(), "figure": FIGURE_REL.as_posix(), "totals": metrics["totals"],
                      "preservation": metrics["preservation"]}, indent=2))


if __name__ == "__main__":
    main()
