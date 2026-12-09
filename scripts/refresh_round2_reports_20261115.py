"""Publish current release facts and saved review-ML results without fitting."""
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
STAGE = ROOT / "data/validation/continuation_round2_20261115"

def load(p):
    return json.loads(p.read_text(encoding="utf-8"))

def note(filename, title, text):
    path = DOCS / filename
    marker = "\n<!-- current-primary-round2 -->\n"
    body = path.read_text(encoding="utf-8").split(marker)[0].rstrip()
    path.write_text(body + marker + "\n## " + title + "\n\n" + text.strip() + "\n", encoding="utf-8")

def main():
    checks = load(STAGE / "latest_checks.json")
    if not checks["passed"]:
        raise RuntimeError("No passing final release checks")
    metrics = load(STAGE / "report_metrics.json")
    mlroot = ROOT / "data/experiments/audit_priority_pilot_v3"
    ml = load(mlroot / "summary.json")
    decision = load(mlroot / "decision.json")
    quality = load(ROOT / "data/release/quality_report.json")
    prepared = load(STAGE / "prepared.json")
    mainml = ml["metrics"]["review_ML"]
    selected = ml["metrics"][ml["selected_baseline"]]
    low = ml["metrics"]["low_confidence"]
    composite = ml["metrics"]["composite_conflict"]
    delta = ml["paired_review_yield_difference"]
    totals = metrics["totals"]
    archive = STAGE / "prior_reports"
    archive.mkdir(exist_ok=True)
    for filename in ["RESULTS.md", "STATUS.md"]:
        if not (archive / filename).exists():
            shutil.copy2(DOCS / filename, archive / filename)
    count = lambda key: f"{totals[key]['after']:,}"
    unit = prepared.get("unit_classification_corrections", 0)
    venue_path = ROOT / "data/validation/latest_venue_round2_20261115/followup_restatement.json"
    venue = load(venue_path) if venue_path.exists() else None
    venue_text = ("A separate six-case market-metadata check found that widened issuer-coverage dates were being used to choose a venue. "
        "The bounded correction uses original observation dates, retains every conflicting observation, and changes only venue fields and derived stock-scope labels. "
        "HOFF and NVIV return to the latest source-reported NASDAQ label; AAII, MCEL and UCBH retain the later OTC observations, and DMPI retains NASDAQ. "
        "Reg SHO records have compiled, name-linked CIKs; the market observations do not establish native legal identifiers, executed listing transitions or a full as-of venue history. "
        "The rule covers these six reviewed pairs, with fingerprints that require new review if the underlying evidence changes. "
        "[Decisions and observation dates](../data/validation/latest_venue_round2_20261115/venue_decisions.csv) · "
        "[Metadata-only receipt](../data/validation/latest_venue_round2_20261115/followup_restatement.json).") if venue else ""
    later_path = STAGE / "live_event_policy_reconciliation_final.json"
    later = load(later_path) if later_path.exists() else {}
    later_text = ("After the original 158-row event batch was frozen, 15 further feed claims arrived. Eleven repeat action triples already in the release; four require primary effective-date verification. "
        "These later arrivals are preserved separately and were not added to the released history or the consumed ML experiment. The four unmatched keys are blocked from setting boundaries in future rebuilds. "
        "[Later-arrival registry](../data/validation/continuation_round2_20261115/postfreeze_15_action_registry.csv).") if later.get("new_claims") == 15 else ""
    missing_candidates = round(mainml["all_queries"] * (1 - mainml["candidate_coverage"]))
    mltext = (f"The new review-priority experiment uses a fixed SEC-only company linker and predicts disagreement with the native query publisher CIK. "
        f"Its untouched final contains **{mainml['all_queries']} historical records / {mainml['target_families']} issuer families**. "
        f"At the same 20-record review cost, the DEV-selected `{decision['selected']['option']}` finds **{mainml['source_mismatches_found']} source disagreements**, "
        f"versus **{selected['source_mismatches_found']}** for the DEV-selected `{ml['selected_baseline']}` rule; "
        f"random selection would find {mainml['random_expected_mismatches_same_mandatory_cost']:.2f} on average. "
        f"This surfaces {mainml['source_mismatch_recall_at20']:.1%} of the {mainml['source_mismatches']} source disagreements within 20 checks, against {selected['source_mismatch_recall_at20']:.1%} for the selected rule. "
        f"The paired family-bootstrap difference is {delta['point']:+d} records, with a descriptive 95% range of {delta['descriptive95pct']}. "
        f"\n\nAverage precision on assigned records is {mainml['average_precision_assigned']:.3f} for ML and {selected['average_precision_assigned']:.3f} for the selected rule. "
        f"The other registered rules find {low['source_mismatches_found']}/20(low-confidence) and {composite['source_mismatches_found']}/20(composite). "
        f"Low-confidence has higher overall AP({low['average_precision_assigned']:.3f}) than ML, so the result does not establish broader ranking superiority. The review-yield interval includes zero. "
        "This measures retrospective source agreement, not primary-adjudicated legal errors, financial returns or future-market performance. "
        "Rows have unknown native security type and venue; the actual cohort covers 2003–2016. "
        "\n\nThe selected small decision tree uses the gap between the two best company matches and two measures of name similarity. Its leaf scores are review priorities, not calibrated probabilities of legal error. "
        f"The fixed linker still has {missing_candidates} missing-reference candidate cases and {mainml['source_mismatches'] - missing_candidates} other wrong assignments; the reviewer prioritizes checks rather than repairing these links. "
        "No automatic acceptance or operational identity-model promotion follows.")
    labels = {"identity": "Ticker × issuer periods", "tickers": "Distinct symbols",
        "nyse_nasdaq_stocks": "NYSE/Nasdaq stock-labelled periods", "events": "Event records, including unconfirmed claims",
        "historical_evidence": "Historical evidence rows", "sec_issuers": "SEC issuer profiles",
        "sec_name_history": "Former-name observations", "in_scope_symbols": "Stock-labelled distinct symbols",
        "in_scope_issuer_ids": "Stock-labelled issuer IDs"}
    table = "\n".join(f"| {labels.get(key, key)} | {r['before']:,} | {r['after']:,} | {r['delta']:+,} |" for key, r in totals.items())
    result = f"""# Ticker Afterlife — current results

Audited local release: {datetime.now(timezone.utc).isoformat()}. The project reconstructs ticker-to-issuer history and helps users find company links worth checking before financial modelling. Historical coverage remains partial and source-dependent.

## Primary-source corrections and historical database

All 42 remaining leads and all 158 pending historical events have explicit audit outcomes. **39 current associations accepted; 3 remain unresolved: KPTIQ, KNRXF, ABGC.** Of the 39, 37 symbols were already known. TORXF is an OTC common share; GLLD is a NYSE Arca note/ETN, outside the common-stock study universe. Only two canonical symbols are new.

The release adds 64 isolated filing/listing observations and two separately documented symbol-transition observations. Of 44 primary historical action receipts, 42 action triples were already present; two corrected triples are additional. LRW→TBI is 18 December 2007; APAT→CLFD is 2 January 2008. Explicit issuer-scoped floors prevent current-symbol back-projection. HECC→HECCQ is 15 April 2016 and already existed. Thirteen listing-action document claims retain proposed/completed status and distinct publication, filing, scheduled and executed clocks.

Two OCR fiscal-year/SIC headers no longer become issuer claims or historical sightings; original extracts are retained. {unit} previously accepted unit classifications are corrected with original official-directory evidence. The underlying old audit receipts remain unchanged.

| Measure | Previous release | Current release | Change |
|---|---:|---:|---:|
{table}

2,044 StockAnalysis retrospective actions and the exact 58 pending EOD secondary claims remain visible as unconfirmed evidence. They cannot fix exact identity boundaries. This is a source-evidence safeguard; individual claims may still be correct. Other provider routes remain separate. Current display names, security types and venues must not be treated as complete historical security/venue intervals; dated observations are supplied separately.

{venue_text}

{later_text}

![Primary source audit](figures/round2_primary_history_20261115.png)

Detailed evidence: [primary/history report](ROUND2_PRIMARY_HISTORY_20261115.md), [all 42 dossiers](../data/validation/quarantine_round2_20261115/report.md), [all 158 actions](../data/validation/pending_events_round2_20261115/report.md), [one updated audit table for all 542 original leads](../data/release/current_symbol_audit_542.csv).

## New ML: which links should be checked first?

{mltext}

Exactly three registered reviewers were fitted on 543 training records and selected on 242 development records. Queries whose candidates crossed reserved family splits were removed in full. The locked final required a documented deterministic recomputation after an export failure lost the first volatile score vectors, before any final metrics were exposed; no fit, model choice or threshold changed. Reporting replays saved arithmetic. Earlier V1/V2/name-model files remain unchanged. V2 remains a separate consumed experiment; its poor audit queue is not reused for tuning or a cross-cohort gain claim.

![Review yield, overall ranking and uncertainty](figures/review_tradeoffs_20261115.png)

[Complete ML protocol, results and limitations](../data/experiments/audit_priority_pilot_v3/report.md) · [saved review queues](../data/experiments/audit_priority_pilot_v3/final_queue_review_ML.csv).

## Validation and reproducibility

**{checks['tests']} regression tests; {checks['test_failures']} failures/errors.** Release invariants: {quality['errors']} errors and {quality['warnings']:,} warning occurrences. All {checks['earlier_experiment_files_guarded']} guarded earlier experiment/model files remain unchanged. The interval probe, source diagnostics and offline wheel installation checks pass. Passing software checks does not certify historical identity accuracy.

The reconstruction uses immutable input snapshots; live raw event stores are preserved and never overwritten by promotion. The old complete SEC daily source remains intact. Deterministic name lookup matches 10,830 cached decisions and 40 old/new candidate-order comparisons; the small cold-query timing sample improved about 9× without changing matching decisions. No new external subscription or authenticated market history was obtained.

[Check receipt](../data/validation/continuation_round2_20261115/latest_checks.json) · [primary identity data](../data/release/identity.csv.gz) · [independent candidate review](../data/validation/continuation_round2_20261115/independent_completed_candidate_review.json).
"""
    (DOCS / "RESULTS.md").write_text(result, encoding="utf-8")
    status = f"""# Data status

Latest audited local primary-source release: {load(STAGE / 'promoted.json')['at_utc']}.

| Measure | Value |
|---|---:|
| Ticker × issuer periods | {count('identity')} |
| Distinct tickers | {count('tickers')} |
| NYSE/Nasdaq stock-labelled periods | {count('nyse_nasdaq_stocks')} |
| Historical events, including unconfirmed evidence | {count('events')} |
| Remaining current-symbol leads | 3 |
| Full regression tests passed | {checks['tests']} |

42/42 leads and 158/158 pending actions audited; 39 associations accepted, 2 new symbols. 64 separate filing observations, 2 primary transition observations and {unit} unit-type corrections. Full daily SEC universe retained; partial observations do not define complete listing histories.

{mltext}

[Current results](RESULTS.md) · [primary/history evidence](ROUND2_PRIMARY_HISTORY_20261115.md) · [ML report](../data/experiments/audit_priority_pilot_v3/report.md) · [data quality](DATA_QUALITY.md).
"""
    (DOCS / "STATUS.md").write_text(status, encoding="utf-8")
    common = "The latest round is documented in [current results](RESULTS.md) and [primary/history evidence](ROUND2_PRIMARY_HISTORY_20261115.md). Earlier dated sections remain historical experiment records, not current counts."
    note("AUDIT.md", "15 November2026 — primary history and review-priority audit", common + "\n\n" + mltext)
    note("METHOD.md", "15 November 2026 — event clocks and error-review learning", "Retrospective StockAnalysis actions are unconfirmed; 58 exact pending EOD keys are separately quarantined. Only attributed primary actions constrain exact dates. Two exact ticker/CIK transition floors override unsupported early back-projection. Two OCR fiscal/SIC headings are excluded from both fiche ownership and sightings, with raw evidence retained. SEC routes share one publisher-family maximum vote.\n\n" + venue_text + "\n\n" + mltext)
    note("SOURCE_REVIEW.md", "15 November2026 — bounded primary-source additions", common + f"\n\n39/42 current associations are corroborated by native filings and official directories; 3 remain unknown. 64 filing observations and 13 listing-action claims retain native dates and provenance. 44 downloaded-primary action receipts add only 2 new action triples. {unit} prior unit labels are corrected from original official-directory composition text; no extra companies are claimed. 2,102 identified secondary actions cannot pin exact boundaries. Current venues/types are separate from full historical security identity.\n\n" + venue_text)
    note("OPEN_QUESTIONS.md", "15 November 2026 — updated unresolved questions", "Q040 now has 539 accepted current associations from the original 542 raw leads, with 3 unresolved (KPTIQ/KNRXF/ABGC); canonical aliases are not new issuers. Q042 now has a new independently registered review-priority experiment; see its heldout results rather than comparing different cohorts. Q043 has 2 explicit fiche-header quarantines and 2 primary transition floors; historical class/venue completeness and other OCR identities remain open.\n\nAdditional issue: synthetic issuer-coverage endpoints must not choose venue metadata. Six reviewed pairs now use native observation clocks; extending this beyond the bounded six-pair contract and reconstructing full security/venue timelines remain open.\n\n" + later_text + "\n\n" + common)
    note("HISTORICAL_COVERAGE_EXPLAINED.md", "Latest audited release —15 November2026", f"Current reconstruction: {count('tickers')} symbols / {count('identity')} ticker×issuer periods. Primary corrections stop CLFD before2January2008 and TBI/CIK768899 before18December2007; other users of TBI are untouched. Historical reconstruction remains the core contribution, with partial observed dates, inferred intervals and unconfirmed claims explicitly distinguished. {common}")
    statepath = ROOT / "data/state/last_update.json"
    state = load(statepath)
    completed = load(STAGE / "candidate_completed.json")
    state["rebuilt_utc"] = completed.get("timeline_reconstruction_at_utc", completed["at_utc"])
    state["primary_round2_audited_utc"] = load(STAGE / "promoted.json")["at_utc"]
    state["review_priority_v3_final_utc"] = load(mlroot / "completed.json")["at"]
    if venue:
        state["native_venue_clock_review_utc"] = venue["at_utc"]
    entry = f"Primary round2:42 leads audited,39 accepted/3 unresolved,64 filing observations+2 transition observations,45 unit labels corrected;158 pending actions audited. Full sec_daily retained."
    if entry not in state.setdefault("log", []):
        state["log"].append(entry)
    temporary = statepath.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    temporary.replace(statepath)
    print("Current results, status, method, source review and history notes updated from saved receipts")

if __name__ == "__main__":
    main()
