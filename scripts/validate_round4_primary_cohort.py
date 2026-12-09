"""Offline integrity checks for score-blind primary company adjudications.

Default mode checks the readable development cohort and hashes every cached
primary source without decrypting the locked test.  --released-test checks the
byte-identical, subsequently authorized full test packet as well.  This tool
never loads a model, makes an HTTP request, or prints held-out identities.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

from lxml import html

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ticker_afterlife.matching import normalize_name


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def alias_keys(name: str) -> set[str]:
    raw = " ".join(re.sub(r"[^A-Z0-9]+", " ", name.upper()).split())
    core = normalize_name(name)
    return {"raw:" + raw, "core:" + core,
            "sorted_core:" + " ".join(sorted(core.split()))} - {"raw:", "core:", "sorted_core:"}


def inside(root: Path, value: str) -> Path:
    path = (root / value).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("Artifact path escapes the declared repository")
    return path


def counts(rows: list[dict]) -> dict:
    groups = {str(row["evaluation_group"]) for row in rows}
    companies = {str(row[key]) for row in rows for key in ("cik_a", "cik_b")}
    return {"pairs": len(rows), "units": len(groups), "companies": len(companies),
            "positive_pairs": sum(int(row["label"]) == 1 for row in rows),
            "negative_pairs": sum(int(row["label"]) == 0 for row in rows)}


def visible(body: bytes) -> str:
    document = html.fromstring(body)
    for node in document.xpath('//*[contains(name(),":header") or contains(name(),":hidden") '
                               'or name()="style" or name()="script"]'):
        if node.getparent() is not None:
            node.getparent().remove(node)
    return " ".join(" ".join(document.itertext()).split())


def validate_cards(rows: list[dict], adjudications: dict, sources: dict, root: Path,
                   *, strict: bool = True) -> int:
    """Check exact documentary locators, without claiming automatic truth review."""
    endpoints = {str(row[key]) for row in rows for key in ("cik_a", "cik_b")}
    cards = adjudications["company_cards"]
    for index, cik in enumerate(sorted(endpoints, key=int)):
        card = cards.get(cik)
        if card is None or not card.get("listing_adjudicated"):
            raise ValueError(f"Endpoint proof {index}: missing manually adjudicated stock proof")
        for key in ("registry_source", "listing_source"):
            proof = card[key]
            source = sources.get(proof["raw_path"])
            if source is None or source["sha256"] != proof["sha256"]:
                raise ValueError(f"Endpoint proof {index}: source absent from hashed inventory")
        listing = card["listing_source"]
        if f"/data/{int(cik)}/" not in urlparse(listing["source_url"]).path:
            raise ValueError(f"Endpoint proof {index}: filing URL belongs to another registrant")
        quote = " ".join(listing["short_excerpt"].split())
        if not quote or quote not in visible(inside(root, listing["raw_path"]).read_bytes()):
            raise ValueError(f"Endpoint proof {index}: documentary excerpt not found")
        if strict and not card.get("ein_corroborated"):
            raise ValueError(f"Endpoint proof {index}: strict cover identity corroboration absent")
    return len(endpoints)


def validate_rows(rows: list[dict], *, split: str, pool: dict, old_ciks: set,
                  old_aliases: set, registry: dict, strict: bool = True) -> dict:
    """Validate endpoint novelty and official exact name-chain membership."""
    seen_pairs, component_units = set(), {}
    required = {"a", "b", "label", "cik_a", "cik_b", "evaluation_group",
                "component_id_a", "component_id_b", "split", "source_urls_json"}
    for index, row in enumerate(rows):
        prefix = f"{split} row {index}"
        if not required.issubset(row):
            raise ValueError(prefix + ": missing required columns")
        if row["split"] != split or int(row["label"]) not in {0, 1}:
            raise ValueError(prefix + ": invalid partition or label")
        same = str(row["cik_a"]) == str(row["cik_b"])
        if same != (int(row["label"]) == 1):
            raise ValueError(prefix + ": label and legal registrant IDs disagree")
        if strict and row.get("cohort_stratum", "strict") != "strict":
            raise ValueError(prefix + ": secondary case in strict cohort")
        urls = json.loads(row["source_urls_json"])
        if not isinstance(urls, list) or not urls:
            raise ValueError(prefix + ": missing source URLs")
        for url in urls:
            parsed = urlparse(url)
            if parsed.scheme != "https" or parsed.hostname not in {"www.sec.gov", "data.sec.gov"}:
                raise ValueError(prefix + ": unsupported primary source URL")
        for side, name in (("a", row["a"]), ("b", row["b"])):
            cik = str(row["cik_" + side])
            if not cik.isdigit() or cik in old_ciks or alias_keys(name) & old_aliases:
                raise ValueError(prefix + ": old CIK/name overlap")
            candidate = pool.get(cik)
            if (candidate is None or candidate["split"] != split
                    or candidate["component_id"] != row["component_id_" + side]):
                raise ValueError(prefix + ": frozen reservation mismatch")
            component = candidate["component_id"]
            prior = component_units.setdefault(component, row["evaluation_group"])
            if prior != row["evaluation_group"]:
                raise ValueError(prefix + ": component reused across units")
            profile = registry.get(cik)
            if profile is None:
                raise ValueError(prefix + ": missing authenticated registry source")
            names = {profile["name"]} | {item["name"] for item in profile.get("formerNames", [])}
            if name not in names:
                raise ValueError(prefix + ": name lacks exact official registry locator")
        pair = tuple(str(row[key]) for key in ("a", "b", "cik_a", "cik_b"))
        if pair in seen_pairs:
            raise ValueError(prefix + ": duplicate directed pair")
        seen_pairs.add(pair)
    return counts(rows)


def validate_manifest(manifest_path: Path, *, root: Path = ROOT,
                      released_test: Path | None = None) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    base = manifest_path.parent
    for name, metadata in manifest["files"].items():
        path = (base / name).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError("Manifest artifact escapes repository")
        expected = metadata if isinstance(metadata, str) else metadata["sha256"]
        if not path.is_file() or digest(path) != expected:
            raise ValueError("Manifest artifact hash mismatch")
        if isinstance(metadata, dict) and path.stat().st_size != metadata["bytes"]:
            raise ValueError("Manifest artifact byte count mismatch")
    source_inventory = json.loads((base / "source_inventory.json").read_text(encoding="utf-8"))
    registry, raw_seen, sources = {}, set(), {}
    for index, source in enumerate(source_inventory["sources"]):
        path = inside(root, source["raw_path"])
        if source["raw_path"] in raw_seen:
            raise ValueError("Duplicate raw inventory path")
        raw_seen.add(source["raw_path"])
        sources[source["raw_path"]] = source
        if (not path.is_file() or path.stat().st_size != int(source["bytes"])
                or digest(path) != source["sha256"]):
            raise ValueError(f"Raw source {index}: size/hash mismatch")
        parsed = urlparse(source["source_url"])
        if parsed.scheme != "https" or parsed.hostname not in {"www.sec.gov", "data.sec.gov"}:
            raise ValueError(f"Raw source {index}: unsupported primary URL")
        if parsed.hostname == "data.sec.gov" and "/submissions/CIK" in parsed.path:
            profile = json.loads(path.read_text(encoding="utf-8"))
            cik = str(int(profile["cik"]))
            if f"CIK{int(cik):010}.json" not in parsed.path:
                raise ValueError(f"Raw source {index}: registry URL/CIK mismatch")
            registry[cik] = profile
    for index, receipt in enumerate(source_inventory["receipt_files"]):
        path = inside(root, receipt["path"])
        if not path.is_file() or digest(path) != receipt["sha256"]:
            raise ValueError(f"Acquisition receipt {index}: hash mismatch")
    protocol = base / "adjudication_protocol.json"
    if digest(protocol) != manifest["adjudication_protocol_sha256"]:
        raise ValueError("Pre-score protocol hash mismatch")
    pool_path = base / "reserved_pool.csv"
    pool = {row["cik"]: row for row in csv.DictReader(pool_path.open(encoding="utf-8-sig", newline=""))}
    old_path = root / manifest["old_ciks_path"]
    old_ciks = {str(int(row["cik"])) for row in csv.DictReader(old_path.open(encoding="utf-8-sig"))}
    old_aliases = set(json.loads((root / manifest["old_alias_keys_path"]).read_text(encoding="utf-8")))
    dev_rows = list(csv.DictReader((base / "development_pairs.csv").open(encoding="utf-8-sig", newline="")))
    dev = validate_rows(dev_rows, split="development", pool=pool, old_ciks=old_ciks,
                        old_aliases=old_aliases, registry=registry)
    dev_proofs = json.loads((base / "development_adjudications.json").read_text(encoding="utf-8"))
    development_document_endpoints = validate_cards(dev_rows, dev_proofs, sources, root)
    if dev != manifest["strict_counts"]["development"]:
        raise ValueError("Development counts differ from immutable freeze")
    secondary_dev_rows = list(csv.DictReader((base / "secondary_development_pairs.csv").open(encoding="utf-8-sig", newline="")))
    secondary_dev = validate_rows(secondary_dev_rows, split="development", pool=pool,
                                  old_ciks=old_ciks, old_aliases=old_aliases,
                                  registry=registry, strict=False)
    validate_cards(secondary_dev_rows, dev_proofs, sources, root, strict=False)
    if secondary_dev != manifest["secondary_counts"]["development"]:
        raise ValueError("Secondary development counts differ from immutable freeze")
    test, secondary_test = None, None
    if released_test is not None:
        if digest(released_test) != manifest["locked_plaintext_sha256"]:
            raise ValueError("Released full test packet differs from original sealed bytes")
        payload = json.loads(released_test.read_bytes())
        test = validate_rows(payload["rows"], split="locked_test", pool=pool,
                             old_ciks=old_ciks, old_aliases=old_aliases, registry=registry)
        if test != manifest["strict_counts"]["locked_test"]:
            raise ValueError("Test counts differ from immutable freeze")
        validate_cards(payload["rows"], payload, sources, root)
        secondary_test = validate_rows(payload["secondary_rows"], split="locked_test", pool=pool,
                                       old_ciks=old_ciks, old_aliases=old_aliases,
                                       registry=registry, strict=False)
        validate_cards(payload["secondary_rows"], payload, sources, root, strict=False)
        if secondary_test != manifest["secondary_counts"]["locked_test"]:
            raise ValueError("Secondary test counts differ from immutable freeze")
    return {"validated_at_utc": datetime.now(timezone.utc).isoformat(), "passed": True,
            "manifest_sha256": digest(manifest_path), "raw_sources_hashed": len(raw_seen),
            "acquisition_receipts_hashed": len(source_inventory["receipt_files"]),
            "registry_sources_parsed": len(registry), "development": dev, "locked_test": test,
            "development_document_endpoints": development_document_endpoints,
            "secondary_development": secondary_dev, "secondary_locked_test": secondary_test,
            "locked_test_decrypted": False,
            "locked_test_semantics": "checked authorized released bytes" if test is not None else "sealed; not inspected",
            "limits": ["Hashes prove cache integrity, not original source truth or exhaustive family coverage.",
                       "Human stock/legal/family adjudication is recorded separately; no model predictions are read."]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/experiments/round4_unseen/primary_cohort/cohort_manifest.json")
    parser.add_argument("--released-test", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = validate_manifest(args.manifest, released_test=args.released_test)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
