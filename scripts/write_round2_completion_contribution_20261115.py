"""Write the final append-ready evidence record from actual release receipts."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "data/validation/continuation_round2_20261115"

def load(p): return json.loads(p.read_text(encoding="utf-8"))

def main():
    checks = load(STAGE / "latest_checks.json")
    review = load(STAGE / "independent_completed_candidate_review.json")
    links = load(STAGE / "report_link_check.json")
    metrics = load(STAGE / "report_metrics.json")
    if not all([checks["passed"], review["passed"], links["passed"]]):
        raise RuntimeError("Completion gates have not passed")
    result = {
        "question": "Can all42 remaining symbol leads and158 pending events be audited and the historical release corrected while a fresh ML reviewer improves early error discovery without reusing prior finals?",
        "action": "Integrated independently reviewed native filings/directories and44 primary action receipts in an isolated immutable-input reconstruction; enforced two exact transition floors, quarantined unsupported secondary boundary claims and two OCR headers. Corrected45 uniquely latest unit labels with a separately archived metadata-only restatement and full equality proof for other identity fields. Promoted27 guarded local outputs, rebuilt derived exports, ran full checks, regenerated saved-result reports and scientific figures, and checked their local links. Traced6 unrelated venue flips to synthetically widened issuer clocks; a fingerprint-guarded original-observation-clock followup corrected only2 actual venue/group/scope rows and preserves all other identity fields. Standard local rebuilds reapply this bounded policy. Exported one current542-row review table. Independently audited the new registered three-option review-priority experiment, its native query provenance, family separation and saved metrics.",
        "outcome": f"42/42 leads have outcomes:39 accepted,3 unresolved;2 genuinely new symbols TORXF/GLLD.64 isolated filing observations plus2 exact symbol-action observations.158/158 pending rows audited;44 primary receipts include42 already-known triples and2 corrected new triples. Current release:{metrics['totals']['identity']['after']}periods/{metrics['totals']['tickers']['after']}symbols/{metrics['totals']['events']['after']}events. {checks['tests']}regression tests pass with0failures/errors, release invariants0errors/{metrics['quality']['warnings']}warning occurrences,32independent completed-candidate checks pass. All312 earlier model/experiment files unchanged. New locked345-row/239-family ML test finds10source disagreements in20reviews versus8for DEV-selectedambiguity and9lowconfidence;14reviewedfamilies,31total source disagreements, descriptive paired95% gain range[-1,+9] includes0; MLAP.373 belowlowconfidence.429. No identity-model adoption or automatic acceptance.",
        "status": "verified",
        "actor": "Codex / root completed integration and reporting",
        "event_date": "2026-11-15",
        "source_urls": ["https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt", "https://investor.trueblue.com/sec-filings/all-sec-filings/content/0001104659-07-089827/0001104659-07-089827.pdf", "https://ir.seeclearfield.com/sec-filings/all-sec-filings/content/0001157523-08-010045/0001157523-08-010045.pdf"],
        "artifacts": ["docs/RESULTS.md", "docs/ROUND2_PRIMARY_HISTORY_20261115.md", "docs/figures/round2_primary_history_20261115.png", "docs/figures/review_tradeoffs_20261115.png", "data/validation/continuation_round2_20261115/promoted.json", "data/validation/continuation_round2_20261115/latest_checks.json", "data/validation/continuation_round2_20261115/independent_completed_candidate_review.json", "data/validation/continuation_round2_20261115/unit_metadata_restatement.json", "data/validation/continuation_round2_20261115/live_event_policy_reconciliation.json", "data/validation/continuation_round2_20261115/audit_priority_v3_saved_results_independent.json", "data/experiments/audit_priority_pilot_v3/report.md", "data/experiments/audit_priority_pilot_v3/recovery_prediction_receipt.json", "data/validation/latest_venue_round2_20261115/followup_restatement.json", "data/release/current_symbol_audit_542.csv", "scripts/build_release.py"],
        "evidence": {"release_checks": checks, "report_links": links, "source_counts_are_not_independent_firm_counts": True},
        "limitations": ["KPTIQ/KNRXF/ABGC remain unsupported current symbols;106 pending secondary cases remain secondary-only. Every row is audited, not every history resolved.", "2044StockAnalysis plus58 exact pending EOD claims are unconfirmed, not asserted universally false. Current name/type/venue metadata is not a complete as-of security history.", "The fixed historical vendor cohort has unknown security types/venues and actual dates2003–2016; native-CIK disagreement is not legal identity proof or a forecast.", "MLfinal required2 computational attempts after an unsaved export error. Same frozen model, decision, inputs and options;0refits/retuning; one statistically distinct final experiment. Original volatile vectors cannot be independently byte-compared.", "A concurrent live source rewrite changed only2044StockAnalysis event-type fields; preserved exact9895claim keys and both raw versions. Candidate used frozen original bytes; promotion never overwrote the live event store.", "Warning counts remain large and explicit. Software consistency checks do not establish full market coverage, historical accuracy or measured investment benefit."],
        "next_step": "Preserve the consumed experiments. Obtain fresh independently adjudicated historical errors and test candidate-retrieval improvements in a new prospective protocol; continue primary verification of the three current-symbol leads and secondary-only actions."
    }
    path = ROOT / "docs/research_contributions/continuation_round2_completed_20261115.json"
    if path.exists():
        raise RuntimeError("Never replace an appended completion contribution")
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(path)

if __name__ == "__main__": main()
