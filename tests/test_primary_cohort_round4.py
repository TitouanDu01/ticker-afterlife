"""Integrity guards using synthetic companies; no held-out labels are opened."""
import copy
import importlib.util
import json
from pathlib import Path

import pytest


def validator():
    path = Path(__file__).resolve().parents[1] / "scripts/validate_round4_primary_cohort.py"
    spec = importlib.util.spec_from_file_location("primary_cohort_validator_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixture():
    pool = {"900001": {"cik": "900001", "component_id": "one", "split": "development"},
            "900002": {"cik": "900002", "component_id": "two", "split": "development"}}
    registry = {"900001": {"name": "Quartz Computing Inc", "formerNames": [{"name": "Amber Devices Inc"}]},
                "900002": {"name": "Quartz Resources Inc", "formerNames": []}}
    row = {"a": "Quartz Computing Inc", "b": "Amber Devices Inc", "label": 1,
           "cik_a": "900001", "cik_b": "900001", "component_id_a": "one", "component_id_b": "one",
           "evaluation_group": "unit1", "split": "development", "cohort_stratum": "strict",
           "source_urls_json": json.dumps(["https://data.sec.gov/submissions/CIK0000900001.json"])}
    return row, dict(split="development", pool=pool, old_ciks=set(), old_aliases=set(), registry=registry)


def test_exact_registry_name_chain_is_valid_but_uncited_alias_is_not():
    module = validator()
    row, kwargs = fixture()
    assert module.validate_rows([row], **kwargs)["units"] == 1
    row["b"] = "Imagined Uncited Company"
    with pytest.raises(ValueError, match="exact official registry locator"):
        module.validate_rows([row], **kwargs)


def test_old_alias_overlap_and_cross_partition_endpoint_are_rejected():
    module = validator()
    row, kwargs = fixture()
    kwargs["old_aliases"] = module.alias_keys("Amber Devices Incorporated")
    with pytest.raises(ValueError, match="old CIK/name overlap"):
        module.validate_rows([row], **kwargs)
    kwargs["old_aliases"] = set()
    kwargs["pool"]["900001"]["split"] = "locked_test"
    with pytest.raises(ValueError, match="reservation mismatch"):
        module.validate_rows([row], **kwargs)


def test_same_component_cannot_be_reused_as_another_evaluation_unit():
    module = validator()
    row, kwargs = fixture()
    other = dict(row, evaluation_group="unit2", a="Amber Devices Inc", b="Quartz Computing Inc")
    with pytest.raises(ValueError, match="component reused"):
        module.validate_rows([row, other], **kwargs)


def test_secondary_case_and_same_business_different_filer_cannot_pass_as_positive():
    module = validator()
    row, kwargs = fixture()
    with pytest.raises(ValueError, match="secondary case"):
        module.validate_rows([dict(row, cohort_stratum="secondary")], **kwargs)
    other = dict(row, cik_b="900002", component_id_b="two", b="Quartz Resources Inc")
    with pytest.raises(ValueError, match="legal registrant IDs disagree"):
        module.validate_rows([other], **kwargs)


def test_document_excerpt_must_exist_and_filing_belong_to_endpoint(tmp_path):
    module = validator()
    row, _ = fixture()
    raw = tmp_path / "annual.htm"
    raw.write_text("<html><body>Common stock listed on Nasdaq.</body></html>")
    source = {"raw_path": "annual.htm", "sha256": module.digest(raw),
              "source_url": "https://www.sec.gov/Archives/edgar/data/900001/report.htm"}
    card = {"listing_adjudicated": True, "ein_corroborated": True,
            "registry_source": source, "listing_source": dict(source, short_excerpt="Common stock listed on Nasdaq.")}
    data = {"company_cards": {"900001": card}}
    assert module.validate_cards([row], data, {"annual.htm": source}, tmp_path) == 1
    broken = copy.deepcopy(data)
    broken["company_cards"]["900001"]["listing_source"]["short_excerpt"] = "An invented stock listing."
    with pytest.raises(ValueError, match="excerpt not found"):
        module.validate_cards([row], broken, {"annual.htm": source}, tmp_path)
    card["listing_source"]["source_url"] = "https://www.sec.gov/Archives/edgar/data/900002/report.htm"
    with pytest.raises(ValueError, match="another registrant"):
        module.validate_cards([row], data, {"annual.htm": source}, tmp_path)
