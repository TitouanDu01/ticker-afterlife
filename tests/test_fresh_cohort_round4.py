"""Fresh-cohort mechanics on synthetic companies, without real held-out rows."""
import importlib.util
import json
from pathlib import Path
import sys

import pandas as pd
import pytest


def sampler():
    folder = Path(__file__).resolve().parents[1] / "scripts"
    sys.path.insert(0, str(folder))
    spec = importlib.util.spec_from_file_location("fresh_cohort_round4_test", folder / "prepare_fresh_unseen_round4.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pool():
    names = ["Quartz Computing Inc", "Quartz Resources Inc", "Amber Computing Inc", "Amber Resources Inc",
             "Marble Devices Inc", "Coral Systems Inc", "Jade Hardware Inc", "Ruby Research Inc"]
    former = ["LegacyAlpha", "LegacyBeta", "LegacyGamma", "LegacyDelta", "LegacyEpsilon", "LegacyZeta", "LegacyEta", "LegacyTheta"]
    return pd.DataFrame([{"cik": str(900001 + i), "name": name, "component_id": f"component{i}",
                          "component_rank": f"{i:064x}", "split": "locked_test",
                          "aliases_json": json.dumps([name, former[i] + " Technologies Inc"])}
                         for i, name in enumerate(names)])


def test_fixed_hash_sampling_reproduces_connected_units_without_input_mutation():
    module = sampler()
    original = pool()
    before = original.copy(deep=True)
    first, metadata = module.select_rows(original, set(), set(), unit_target=2)
    second, _ = module.select_rows(original, set(), set(), unit_target=2)
    pd.testing.assert_frame_equal(first, second)
    pd.testing.assert_frame_equal(original, before)
    assert first.evaluation_group.nunique() == 2
    assert first.label.sum() == 2
    assert first.kind.eq("hash_random_distinct_filer").sum() == 2
    assert first.kind.eq("near_first_core_token").any()
    module.validate_rows(first, original, set(), set())


def test_component_and_every_cached_alias_are_excluded_before_selection():
    module = sampler()
    original = pool()
    blocked_aliases = module.alias_keys("LegacyBeta Technologies Inc")
    frame, metadata = module.select_rows(original, {"component0"}, blocked_aliases, unit_target=1)
    used = set(frame.component_id_a) | set(frame.component_id_b)
    assert not used & {"component0", "component1"}
    assert metadata["extra_alias_overlap_components_rejected"] == 1


def test_wrong_split_alias_or_cross_unit_reuse_cannot_pass_fresh_validation():
    module = sampler()
    original = pool()
    frame, _ = module.select_rows(original, set(), set(), unit_target=2)
    bad = frame.copy()
    bad.loc[0, "split"] = "development"
    with pytest.raises(ValueError, match="wrong-partition"):
        module.validate_rows(bad, original, set(), set())
    bad = frame.copy()
    bad.loc[0, "a"] = "Uncached Name"
    with pytest.raises(ValueError, match="absent from cached"):
        module.validate_rows(bad, original, set(), set())
    duplicate = pd.concat([frame, frame.iloc[[0]].assign(evaluation_group="another_unit", pair_id="another_unit:positive")])
    with pytest.raises(ValueError, match="reused across"):
        module.validate_rows(duplicate, original, set(), set())


def test_insufficient_untouched_components_fails_instead_of_resampling_target():
    module = sampler()
    with pytest.raises(ValueError, match="Only .* units available"):
        module.select_rows(pool().iloc[:3], set(), set(), unit_target=2)
