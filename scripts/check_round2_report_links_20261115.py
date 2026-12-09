"""Check downloadable report/figure links in the current publication set."""
import json
from pathlib import Path
import re
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
FILES = [ROOT / "docs" / name for name in ["RESULTS.md", "STATUS.md", "DATA_QUALITY.md", "AUDIT.md", "METHOD.md", "SOURCE_REVIEW.md", "OPEN_QUESTIONS.md", "HISTORICAL_COVERAGE_EXPLAINED.md", "ROUND2_PRIMARY_HISTORY_20261115.md"]]
FILES += [ROOT / "data/experiments/audit_priority_pilot_v3/report.md", ROOT / "data/validation/quarantine_round2_20261115/report.md", ROOT / "data/validation/pending_events_round2_20261115/report.md"]

def main():
    links, bad = [], []
    for document in FILES:
        if not document.exists():
            bad.append({"document": str(document), "missing_document": True})
            continue
        for target in re.findall(r"\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
            target = target.strip().strip("<>").split("#", 1)[0]
            if not target or re.match(r"^(?:https?://|mailto:|codex:|plugin:|app:)", target):
                continue
            path = document.parent / unquote(target)
            row = {"document": document.relative_to(ROOT).as_posix(), "target": target, "exists": path.exists()}
            links.append(row)
            if not row["exists"]:
                bad.append(row)
    receipt = {"documents": len(FILES), "local_links": len(links), "broken_links": bad, "passed": not bad}
    path = ROOT / "data/validation/continuation_round2_20261115/report_link_check.json"
    path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt))
    if bad:
        raise SystemExit(1)

if __name__ == "__main__": main()
