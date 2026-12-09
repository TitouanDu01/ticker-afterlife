"""Render the bounded round-two source audit; publish only a promoted release.

--preview reads a completed isolated candidate and writes only its validation
directory. Default execution requires promoted.json and verifies main hashes.
No models are loaded, fitted, scored or selected by this report.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STAGE_REL = Path("data/validation/continuation_round2_20261115")
Q_REL = Path("data/validation/quarantine_round2_20261115")
E_REL = Path("data/validation/pending_events_round2_20261115")
REPORT_REL = Path("docs/ROUND2_PRIMARY_HISTORY_20261115.md")
FIGURE_REL = Path("docs/figures/round2_primary_history_20261115.png")
VENUE_FOLLOWUP_REL = Path("data/validation/latest_venue_round2_20261115/followup_restatement.json")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def listing_partition(frame: pd.DataFrame) -> dict:
    """Group document assertions; a proposal is never counted as executed."""
    completed = frame.effective_date_verified_execution.astype(str).str.lower().eq("true")
    groups = {
        "Schedules / proposals": int((~completed).sum()),
        "Completed venue transfers": int((completed & frame.event_type.str.startswith("venue_transfer_completed")).sum()),
        "Completed symbol change": int((completed & frame.event_type.eq("symbol_change_completed")).sum()),
        "Reported trading suspension": int((completed & frame.event_type.eq("trading_suspension_issuer_reported")).sum()),
    }
    if sum(groups.values()) != len(frame):
        raise ValueError("An action claim has no conservative report category")
    return groups


def derive_metrics(root=ROOT, *, preview=False, unit_corrections=None, venue_followup=None):
    stage, q, e = root / STAGE_REL, root / Q_REL, root / E_REL
    prepared = read_json(stage / "prepared.json")
    completed = read_json(stage / "candidate_completed.json")
    promoted_path = stage / "promoted.json"
    if preview:
        release = stage / "candidate/data/release"
        promotion = None
    else:
        if not promoted_path.exists():
            raise RuntimeError("No promoted.json: publish the final round-two report only after promotion")
        promotion = read_json(promoted_path)
        release = root / "data/release"
        changed = {r["path"]: r for r in promotion["changes"]}
        followup_path = Path(venue_followup) if venue_followup else root / VENUE_FOLLOWUP_REL
        if not followup_path.is_absolute(): followup_path = root / followup_path
        followup, effective = None, {}
        if followup_path.exists():
            followup = read_json(followup_path)
            if not followup.get("passed"):
                raise ValueError("Native-venue follow-up has not passed")
            def repo_path(value):
                return value.replace("\\", "/") if value.replace("\\", "/").startswith("data/") else "data/" + value.replace("\\", "/")
            prior = {repo_path(k): v for k, v in followup["before_hashes"].items()}
            effective = {repo_path(k): v for k, v in followup["effective_outputs"].items()}
            for rel, expected in effective.items():
                if rel == "data/release/quality_report.json":
                    # Audit timestamps change on every quality rerun. Canonical
                    # data hashes stay strict; current invariant results are
                    # checked and reported separately below.
                    continue
                if rel in changed and prior.get(rel) != changed[rel]["after_sha256"]:
                    raise ValueError("Follow-up before hash does not match original promoted output: " + rel)
                if sha(root / rel) != expected:
                    raise ValueError("Current output differs from native-venue follow-up: " + rel)
            if not followup.get("all_nonvenue_identity_columns_equal") or followup.get("timeline_rebuild"):
                raise ValueError("Venue follow-up violated the metadata-only contract")
        for name in ["identity.parquet", "identity.csv.gz", "nyse_nasdaq_stocks.parquet", "nyse_nasdaq_stocks.csv.gz",
                     "tickers.parquet", "events.parquet", "current_symbol_quarantine.csv"]:
            rel = "data/release/" + name
            expected = effective.get(rel, changed.get(rel, {}).get("after_sha256"))
            if expected and sha(root / rel) != expected:
                raise ValueError("Promoted main output changed: " + rel)
    for relative, expected in prepared["inputs"].items():
        if sha(root / relative) != expected:
            raise ValueError("Frozen round-two input changed: " + relative)
    transfer = read_json(q / "transfer_manifest.json")
    for row in transfer["files"]:
        if sha(q / row["path"]) != row["sha256"]:
            raise ValueError("Round-two verification transfer hash changed: " + row["path"])
    current, points, actions = [csv(q / name) for name in ["accepted_current_observations.csv", "primary_symbol_observation_points.csv", "primary_listing_actions.csv"]]
    unknown, registry = csv(q / "unresolved_leads.csv"), csv(e / "event_registry.csv")
    e_summary = read_json(e / "audit_summary.json")
    policy = read_json(e / "source_policy_proposal.json")
    if not (points.first_seen == points.last_seen).all():
        raise ValueError("Primary observations must remain isolated points")
    # A provider date explicitly contradicted/corrected by primary evidence is
    # a primary adjudication even though its status retains the word secondary.
    secondary = registry.status.isin(["secondary_provider_action_unconfirmed", "secondary_only_unresolved"])
    dispositions = registry.status.value_counts().to_dict()
    before_path = stage / "baseline/data/release"
    before = pd.read_parquet(before_path / "identity.parquet")
    after = pd.read_parquet(release / "identity.parquet")
    totals = {}
    for name in ["identity", "tickers", "nyse_nasdaq_stocks", "events", "historical_evidence", "sec_issuers", "sec_name_history"]:
        b, a = pd.read_parquet(before_path / (name + ".parquet")), pd.read_parquet(release / (name + ".parquet"))
        totals[name] = {"before": len(b), "after": len(a), "delta": len(a) - len(b)}
    for label, column in [("in_scope_symbols", "ticker"), ("in_scope_issuer_ids", "issuer_id")]:
        b = before.loc[before.scope.eq("nyse_nasdaq_stock"), column].nunique()
        a = after.loc[after.scope.eq("nyse_nasdaq_stock"), column].nunique()
        totals[label] = {"before": int(b), "after": int(a), "delta": int(a-b)}
    actual_new = sorted(set(after.ticker) - set(before.ticker))
    if actual_new != sorted(prepared["new_symbols"]):
        raise ValueError("Final new-symbol set differs from reviewed preparation")
    events = pd.read_parquet(release / "events.parquet")
    stockanalysis = events.source.eq("change_pages") & events.reason.eq("archived page cdx_stockanalysis")
    policy_types = events.loc[stockanalysis, "event_type"].value_counts().to_dict()
    fiche = csv(release / "fiche_extraction_quarantine.csv")
    baseline_manifest = read_json(stage / "baseline_manifest.json")
    protected = [r for r in baseline_manifest["files"] if r["path"].startswith("data/experiments/") or Path(r["path"]).name.startswith("name_model")]
    changed_old = [r["path"] for r in protected if sha(root / r["path"]) != r["sha256"]]
    if changed_old:
        raise ValueError("Consumed experiment/model changed")
    quality = read_json(release / "quality_report.json")
    collection = read_json(q / "collection_manifest.json")
    v3 = root / "data/experiments/audit_priority_pilot_v3/report.md"
    venue_info = None
    if not preview and followup is not None:
        decisions_path = followup_path.parent / "venue_decisions.csv"
        decisions = csv(decisions_path)
        venue_info = {"receipt_path": followup_path.relative_to(root).as_posix(), "receipt_sha256": sha(followup_path),
                      "at_utc": followup["at_utc"], "status": followup["status"],
                      "changed_pairs": followup["changed_pairs"], "decisions": decisions.to_dict("records"),
                      "decisions_sha256": sha(decisions_path), "effective_outputs": effective,
                      "original_promoted_receipt_sha256": sha(promoted_path), "timeline_rebuild": False}
    constraints = read_json(e / "narrow_history_constraints.json")
    checked_floors = {r["ticker"]: r for r in completed.get("floor_checks", [])}
    transition_floors = [{**r, "candidate_floor_check": checked_floors.get(r["ticker"])} for r in constraints]
    unit_info = {"status": "no_correction_transfer_provided", "rows": 0}
    if unit_corrections is None:
        possible = [root / rel for rel in prepared["inputs"] if "unit" in rel.lower() and rel.endswith(".csv") and "correction" in rel.lower()]
        if len(possible) == 1:
            unit_corrections = possible[0]
        elif len(possible) > 1:
            raise ValueError("Specify the one unit-correction transfer explicitly")
        elif prepared.get("unit_classification_corrections", 0):
            unit_corrections = root / "data/validation/unit_classification_round2_20261115/primarydatedcorrections.csv"
    if unit_corrections is not None:
        path = Path(unit_corrections)
        if not path.is_absolute(): path = root / path
        units = csv(path)
        if prepared.get("unit_classification_corrections", len(units)) != len(units):
            raise ValueError("Unit-correction row count differs from checked preparation")
        old_type = next((c for c in ["old_sec_type", "previous_sec_type", "original_sec_type"] if c in units), None)
        new_type = next((c for c in ["new_sec_type", "corrected_sec_type", "sec_type"] if c in units), None)
        unit_info = {"status": "dated_metadata_corrections", "rows": len(units), "path": path.relative_to(root).as_posix(),
                     "sha256": sha(path), "old_types": units[old_type].value_counts().to_dict() if old_type else {},
                     "new_types": units[new_type].value_counts().to_dict() if new_type else {}}
        final_current = csv(release / "verified_current_observations.csv")
        keys = ["source", "ticker", "cik", "first_seen", "last_seen"]
        expected_units = units[keys + [new_type]].rename(columns={new_type: "expected_type"})
        check = expected_units.merge(final_current[keys + ["sec_type"]], on=keys, how="left", validate="one_to_one")
        if len(check) != len(units) or not check.expected_type.eq(check.sec_type).all():
            raise ValueError("Dated unit corrections were not applied to the named current metadata rows")
        unit_info["final_current_metadata_rows_verified"] = len(check)
        receipt_path = path.parent / "independent_unit_audit.json"
        if receipt_path.exists():
            receipt = read_json(receipt_path)
            if not receipt.get("passed") or receipt["output_sha256"] != sha(path):
                raise ValueError("Unit-correction source audit failed or transfer hash changed")
            for rel, expected in receipt["input_hashes"].items():
                if sha(root / rel) != expected:
                    raise ValueError("Unit-correction native evidence changed: " + rel)
            unit_info.update(receipt_path=receipt_path.relative_to(root).as_posix(), receipt_sha256=sha(receipt_path),
                             source_integrity_checks=len(receipt["checks"]), native_CIKs=receipt["native_CIKs"])
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(), "state": "candidate_preview" if preview else
            "promoted_main_release_with_native_venue_metadata_followup" if venue_info else "promoted_main_release",
        "promoted_at_utc": promotion["at_utc"] if promotion else None,
        "candidate_completed_at_utc": completed["at_utc"], "totals": totals,
        "new_symbols": actual_new, "current": {"input": 42, "accepted": len(current), "unresolved": len(unknown),
            "unresolved_symbols": unknown.ticker.tolist(), "security_types": current.sec_type.value_counts().to_dict(),
            "venues": current.exchange.value_counts().to_dict(), "primary_points": len(points),
            "primary_point_symbols": int(points.ticker.nunique()), "listing_action_claims": len(actions)},
        "pending": {"input": len(registry), "primary_adjudications_supporting_or_challenging": int((~secondary).sum()),
            "secondary_only": int(secondary.sum()), "dispositions": dispositions,
            "primary_transfer": e_summary["accepted_primary_transfer_rows"],
            "already_in_consumed_release": e_summary["transfer_exact_actions_already_in_consumed_release"],
            "new_exact_triples": e_summary["accepted_primary_transfer_rows"] - e_summary["transfer_exact_actions_already_in_consumed_release"],
            "browser_adjudications_separate_from_downloaded_bytes": 8},
        "listing_partition": listing_partition(actions),
        "unit_classification_corrections": unit_info,
        "native_venue_followup": venue_info,
        "separate_primary_transition_floors": transition_floors,
        "source_policy": {"StockAnalysis_raw_scope": policy["raw_scope_rows"],
            "StockAnalysis_previously_consumed_scope": policy["consumed_release_scope_rows"],
            "StockAnalysis_final_event_types": policy_types,
            "pending_EOD_claims_quarantined": prepared["secondary_EOD_claims_quarantined"],
            "fiche_metadata_headers_quarantined": len(fiche)},
        "collection": {"response_receipts": len(collection["files"]),
            "HTTP200": sum(r["http_status"] == 200 for r in collection["files"]),
            "HTTP403": sum(r["http_status"] == 403 for r in collection["files"])},
        "preservation": {"protected_prior_model_experiment_files": len(protected), "changed": 0,
            "original_complete_SEC_daily_unchanged": sha(root / "data/runs/sec_daily.parquet") == sha(stage / "baseline/data/runs/sec_daily.parquet")},
        "quality": {k: quality.get(k) for k in ["passed", "errors", "warnings", "generated_at"]},
        "V3_report_exists": v3.exists(),
        "input_hashes": {"prepared.json": sha(stage / "prepared.json"), "transfer_manifest.json": sha(q / "transfer_manifest.json"),
                         "pending_audit_summary.json": sha(e / "audit_summary.json"), "identity.parquet": sha(release / "identity.parquet")},
    }


def draw(metrics, destination):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13.6, 6.2), gridspec_kw={"width_ratios": [1.16, 1]})
    fig.patch.set_facecolor("#fbfaf7")
    for item in [ax, bx]:
        item.set_facecolor("#fbfaf7")
        item.spines["left"].set_visible(False)
        item.spines["bottom"].set_color("#b9bdc1")
        item.grid(axis="x", color="#dce0e2", linewidth=.6, zorder=0)
        item.tick_params(axis="y", length=0)
    fig.suptitle("Primary evidence changes the history we can defend", x=.06, y=.975, ha="left", fontsize=20, weight="bold", color="#152c39")
    fig.text(.06, .915, "Bounded round-two audit | 15 November 2026 | Source assertions and current observations remain separate", fontsize=10.5, color="#55626b")
    ax.set_title("A  Three audits, three different denominators", loc="left", pad=18, fontsize=12, weight="bold")
    rows = [
        ("42 current-symbol leads", [(metrics["current"]["accepted"], "Accepted", "#087f8c"), (metrics["current"]["unresolved"], "Unresolved", "#dd9b43")]),
        ("158 historical-action leads", [(metrics["pending"]["primary_adjudications_supporting_or_challenging"], "Primary reviewed", "#087f8c"), (metrics["pending"]["secondary_only"], "Secondary only", "#d9b987")]),
        ("44 primary action transfers", [(metrics["pending"]["already_in_consumed_release"], "Already stored", "#677e9a"), (metrics["pending"]["new_exact_triples"], "New triples", "#087f8c")]),
    ]
    for y, (label, segments) in enumerate(rows):
        left = 0
        for n, text, color in segments:
            ax.barh(y, n, left=left, height=.35, color=color, zorder=3)
            if n >= 10:
                ax.text(left+n/2, y, str(n), ha="center", va="center", color="white" if color != "#d9b987" else "#263744", weight="bold")
            left += n
        ax.text(0, y-.37, label, color="#223744", weight="bold", fontsize=10)
        ax.text(0, y+.33, "  |  ".join(f"{label}: {n}" for n, label, _ in segments), color="#53616b", fontsize=9)
    ax.set_yticks([])
    ax.set_ylim(2.62, -.7)
    ax.set_xlim(0, 164)
    ax.set_xlabel("Number of rows in each fixed audit")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    bx.set_title("B  13 listing/action document claims", loc="left", pad=18, fontsize=12, weight="bold")
    groups = metrics["listing_partition"]
    labels = list(groups)
    values = list(groups.values())
    colors = ["#dd9b43", "#087f8c", "#087f8c", "#677e9a"]
    bx.barh(range(len(values)), values, color=colors, height=.5, zorder=3)
    for y, count in enumerate(values):
        bx.text(count+.13, y, str(count), va="center", weight="bold", color="#253944")
    bx.set_yticks(range(len(labels)), ["Schedules /\nproposals", "Completed venue\ntransfers", "Completed symbol\nchange", "Reported trading\nsuspension"])
    bx.invert_yaxis()
    bx.set_xlim(0, max(values)+1)
    bx.set_xlabel("Document claims (overlapping events)")
    bx.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    fig.text(.06, .12, "64 isolated ticker observations  •  2 new symbols: TORXF (OTCQX common), GLLD (Arca note)", fontsize=10.5, weight="bold", color="#213a47")
    fig.text(.06, .07, "2,044 StockAnalysis claims retain discovery value but lose exact-boundary authority. 58 pending EOD claims remain quarantined.", fontsize=9, color="#59666e")
    unit_count = metrics.get("unit_classification_corrections", {}).get("rows", 0)
    unit_note = f"{unit_count} unit types corrected. " if unit_count else ""
    fig.text(.06, .035, unit_note + "Two OCR headers are metadata, not issuers. Counts do not establish complete market history or legal identity.", fontsize=9, color="#59666e")
    fig.subplots_adjust(left=.06, right=.97, bottom=.25, top=.81, wspace=.43)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=220, facecolor=fig.get_facecolor())
    plt.close(fig)


def report_text(m):
    totals = m["totals"]
    table = "\n".join(f"| {label} | {totals[key]['before']:,} | {totals[key]['after']:,} | {totals[key]['delta']:+,} |" for key, label in [
        ("identity", "Ticker × issuer periods"), ("tickers", "Distinct symbols"), ("nyse_nasdaq_stocks", "NYSE/Nasdaq stock periods"),
        ("in_scope_symbols", "In-scope symbols"), ("in_scope_issuer_ids", "Mechanical in-scope issuer IDs"),
        ("events", "Dated event rows"), ("historical_evidence", "Historical evidence rows")])
    statuses = "\n".join(f"| `{k}` | {v} |" for k, v in m["pending"]["dispositions"].items())
    v3 = "\nThe separately frozen [new review-prioritization ML report](../data/experiments/audit_priority_pilot_v3/report.md) is available. Its own protocol and results determine its claims; no ML gain is inferred from these data counts.\n" if m["V3_report_exists"] else "\nThe fresh review-prioritization ML study is reported separately when its frozen evaluation is complete. This source report makes no new ML-performance claim.\n"
    u = m["unit_classification_corrections"]
    unit_text = (f"A separate verified transfer corrects **{u['rows']}** older unit-classification metadata rows. "
                 f"Previous types: `{json.dumps(u['old_types'], sort_keys=True)}`; corrected types: `{json.dumps(u['new_types'], sort_keys=True)}`. "
                 "The original raw receipts and older audit are preserved; the reconstructed current metadata is restated. "
                 f"[Correction transfer](../{u['path']}) (SHA256 `{u['sha256']}`).") if u["rows"] else "No separate older-unit correction transfer was supplied to this report invocation."
    transition_text = "; ".join(f"{r['ticker']} ({r['start_date']})" for r in m["separate_primary_transition_floors"])
    venue = m.get("native_venue_followup")
    venue_text = ""
    if venue:
        venue_rows = "\n".join(f"| {r['ticker']} | {r['cik']} | {r['native_last_seen']} | {r.get('selected_group') or r['selected_exchange']} | {r['selection_status']} |" for r in venue["decisions"])
        venue_text = f"""## Follow-up: venue observations have their own clock

A separately checked metadata follow-up stabilizes six existing ticker/CIK venue attributes. The original promotion receipt remains unchanged. The report verifies the follow-up's before hashes against the original promoted hashes and verifies its effective current identity/core/CSV hashes. Dates, CIKs, names, source votes, model parameters and ownership timelines are preserved; exchange_group and scope are derived again from the corrected exchange metadata.

| Symbol | Existing CIK | Latest raw venue observation | Selected venue metadata | Decision |
|---|---|---|---|
{venue_rows}

The source runs for these six pairs were unchanged between baseline and reconstruction. A builder can synthetically widen a RegSHO ownership-support window; that widened end is **not a venue-observation date**. The follow-up selects the last actual recorded nonblank venue, with unresolved equal-clock venue disagreement left ambiguous. It changes the HOFF/NVIV metadata back to NASDAQ; the four other choices are supported by their last recorded venue evidence.

RegSHO lists provide ticker, name, venue and source-list dates. Their CIKs in the compiled runs are name-linked associations, not native filer identifiers. The exact existing effective-CIK filter prevents another reuse of the same ticker from supplying a venue, without treating that linkage as independent legal identity gold. Massive historical query fields are attributed vendor observations. These dates establish **observed venue metadata**, not completed listing/delisting dates, investor-time availability or continuous historical venue lifetimes. A whole-period scope label must not be interpreted as proof that every day of that ownership period traded on its latest observed venue.

[Follow-up contract and effective hashes](../{venue['receipt_path']}) · [Six decisions](../{str(Path(venue['receipt_path']).parent / 'venue_decisions.csv').replace(chr(92), '/')}).

"""
    return f"""# Bounded primary-history review — 15 November 2026

State: **{m['state']}**. Promotion: **{m['promoted_at_utc'] or 'not promoted'}**. This report derives counts from the archived baseline and the checked final tables; it does not substitute candidate totals for an unpromoted main release.

![Bounded source audit](figures/round2_primary_history_20261115.png)

Reviewed all **42** quarantined symbol leads: **39 accepted current associations**, comprising 37 known symbols and two new symbols, **TORXF** and **GLLD**. The three remaining leads are **KPTIQ, KNRXF and ABGC**. The current batch spans 21 preferreds, 13 warrants, 3 units, 1 common share and 1 note. It adds **64 isolated dated symbol observations** and preserves **13 listing/action document claims**, including overlapping source statements and schedules. These are document claims, with repeated stages and sources for the same events.

Both new symbols are outside the NYSE/Nasdaq common-stock scope: TORXF is OTCQX common stock; GLLD is an NYSE Arca unsecured exchange-traded **note**, despite the directory's ETF flag Y. A named unit containing warrant components remains a unit. The three unit corrections have focused regression tests.

{unit_text}

| Release measure | Before | After | Difference |
|---|---:|---:|---:|
{table}

The issuer-ID count is a mechanical representation, not an independently adjudicated firm census. The period change can include corrected boundaries and rejected extraction metadata as well as added observations. It must not be read as a count of newly discovered companies.

{venue_text}

## The fixed 158 historical-action leads

All 158 have a disposition. **44 downloadable-primary action claims** are retained: 42 native FINRA actions and two issuer-hosted filing copies. **42 already occur as exact date/old/new triples in the consumed release; only two exact triples are additional.** These confirmations add provenance without being counted as new actions or independent extra votes. Eight browser-readable primary adjudications remain separately labeled; direct SEC 403 responses are not represented as downloaded native documents or assigned native byte hashes.

| Registry disposition | Rows |
|---|---:|
{statuses}

Primary documents correct HECC→HECCQ to 15 April 2016, LRW→TBI to 18 December 2007 and APAT→CLFD to 2 January 2008. The two latter corrections provide narrow named-filer symbol constraints rather than company IPO dates. ABER→DDC, NEOI→CLBS, NRLS→PALI and CIPH→AWH contain historical-state/date problems. Valid METH→MEI, when-issued BHFWV→BHF and ETF VIXH→DWPP cases retain their separate meanings: none establishes unrelated-issuer ticker reuse. The NYSE Arca fund bulletin establishes unlisted trading privileges; its date cannot be used as a primary-listing start.

Two exact primary transition observations and named-filer lower-bound constraints are separate from the 64 filing/listing points: **{transition_text}**. Their source publications can be retrospective; their effective dates must not become issuer IPO dates or investor-time availability. The metrics retain each corresponding candidate floor check.

## Conservative source policy

The StockAnalysis archive literally supplies later/current symbols beside older dates; replaying its embedded field reproduces all 100 pending StockAnalysis claims. A narrow source predicate retains **{m['source_policy']['StockAnalysis_raw_scope']:,}** raw claims as unconfirmed discovery evidence and withholds exact-boundary authority. It covers 1,944 previously consumed rows plus 100 pending rows. This does not mean all those actions are false, and it does not apply to unrelated Nasdaq/API/EODData routes. Final source event types: `{json.dumps(m['source_policy']['StockAnalysis_final_event_types'], sort_keys=True)}`.

Separately, **{m['source_policy']['pending_EOD_claims_quarantined']}** pending EODData claims remain quarantined pending attributable primary confirmation. **{m['source_policy']['fiche_metadata_headers_quarantined']}** OCR fiscal-year/SIC header rows are quarantined as extraction metadata. They do not identify legal issuers. Raw extracts remain preserved. Suspicious historical S fiche identities and the pre-existing GORO adjudication are not re-adjudicated by this bounded batch.

## Source clocks and security identity

All 64 symbol-history rows are points: first_seen equals last_seen. The 39 current rows use 15 November observation dates; no interval between sparse filings is asserted to be a full listing lifetime. Filing, acceptance, publication, scheduled action, completed action and retrieval clocks are different fields.

CFR.PrB was expected to move NYSE→TXSE on 12 November; an exchange first-day release confirms that calendar-date transfer. The operational alert's 8:00 a.m. ET wording and issuer market-open wording do not establish an exact execution time. Texas Capital's 9 November exchange release retrospectively states its 8 October Nasdaq→TXSE transfer, then confirms TCBI.PRB→TXCP.PRB on 9 November. Its 13 November SEC cover still prints TCBI PRB; the contrary source text remains unchanged. ET Series I's 5 October transfer is scheduled in earlier sources and later TXSE presence is observed; this batch does not force that exact execution date.

The current directory code F is TXSE, distinct from M/NYSE Texas, under the downloaded 2026 protocol versions. That context-specific mapping must not be applied to older F codes. Generic directory definitions omit F; the versioned Nasdaq BBO and NYSE volume specifications supply the code evidence.

GLLD is listed in a 12 November native pricing supplement. The 2 November change announcement is prospective; its 24 February 2023 note-settlement date does not date the new ticker. The same CUSIP/terms support a renamed note. TORXF is current OTCQX in its 10 November native 6-K exhibit; its NYSE TXR start/OTCQX cessation is expected 17 November and is still future at this audit.

KPTIQ's native 8-K only expects OTC trading and warns it may never start; OCC memo 60193 download 403 remains an access failure. KNRXF has no acquired primary current-symbol proof: the 12 November issuer statement reports 11 November suspension while explicitly retaining NYSE American listing during appeal. ABGC's S-1 proposes an IPO; a desired ticker does not establish trading.

## Preservation, checks and reproducibility

The current batch has 79 source/reference receipts, 77 HTTP 200 and two preserved 403 failures, plus 31 reused native SEC profiles. SEC feed, submissions and filing routes are same-publisher corroboration, not independent CIK gold. Exchange listing claims do not create independent CIK labels. Complete existing SEC daily data and raw receipts for the earlier 500 accepted rows are preserved; the additions are partial sources. Reviewed classification metadata can be corrected through the separate dated transfer above.

This report verifies frozen preparation/transfer hashes, final main hashes and **{m['preservation']['protected_prior_model_experiment_files']}** prior model/experiment files; changed prior files: **{m['preservation']['changed']}**. Original complete SEC daily unchanged: **{m['preservation']['original_complete_SEC_daily_unchanged']}**. Final release invariant errors: **{m['quality']['errors']}**, warnings: **{m['quality']['warnings']}**. Internal consistency is not historical accuracy or complete market coverage. The worker's 19 focused regression tests and 11 stage checks cover the new classification/source gates; the integrator separately reports the full project test run.

Reproduce with `python scripts/report_round2_20261115.py` after guarded promotion. A completed isolated candidate can be rendered only into its validation directory with `--preview`. No models are loaded or scored by this generator.
{v3}
Source audit artifacts: [42lead audit](../data/validation/quarantine_round2_20261115/report.md), [158action audit](../data/validation/pending_events_round2_20261115/report.md), [current transfer hashes](../data/validation/quarantine_round2_20261115/transfer_manifest.json), [generated metrics](../data/validation/continuation_round2_20261115/report_metrics.json). Coverage is a bounded reconstruction, not complete US stock/security history or a profitability result.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--unit-corrections", type=Path)
    parser.add_argument("--venue-followup", type=Path)
    args = parser.parse_args()
    metrics = derive_metrics(preview=args.preview, unit_corrections=args.unit_corrections, venue_followup=args.venue_followup)
    stage = ROOT / STAGE_REL
    report = stage / "report_preview.md" if args.preview else ROOT / REPORT_REL
    figure = stage / "figure_preview.png" if args.preview else ROOT / FIGURE_REL
    outmetrics = stage / ("report_metrics_preview.json" if args.preview else "report_metrics.json")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(report_text(metrics), encoding="utf-8")
    draw(metrics, figure)
    outmetrics.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"state": metrics["state"], "report": str(report), "figure": str(figure), "metrics": str(outmetrics)}))


if __name__ == "__main__":
    main()
