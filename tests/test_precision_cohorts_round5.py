"""Synthetic cohort guards, without any real round-five test identities."""
import importlib.util
import json
from pathlib import Path
import sys

from cryptography.fernet import Fernet
import pandas as pd
import pytest


def sampler():
    folder = Path(__file__).resolve().parents[1] / "scripts"
    sys.path.insert(0, str(folder))
    spec = importlib.util.spec_from_file_location("round5_cohort_test", folder / "prepare_precision_cohorts_round5.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pool():
    names = ["Quartz Computing", "Quartz Resources", "Amber Computing", "Amber Resources",
             "Coral Systems", "Marble Devices", "Jade Hardware", "Ruby Research",
             "Diamond Components", "Ivory Services", "Opal Electronics", "Topaz Materials"]
    result = []
    for split, offset in [("development", 0), ("locked_test", 100)]:
        for i, name in enumerate(names):
            name += " Inc" if not offset else " International Inc"
            former = "Former" + chr(65+i) + ("Development" if not offset else "Locked") + " Technologies Inc"
            result.append({"cik": str(900000 + offset + i), "component_id": f"component{offset+i}",
                           "component_rank": f"{i:064x}", "name": name, "split": split,
                           "aliases_json": json.dumps([name, former])})
    return pd.DataFrame(result)


def mocked_aliases(module, original):
    return lambda components: {row.component_id: set().union(*(module.alias_keys(n) for n in json.loads(row.aliases_json)))
                               for row in original.itertuples() if row.component_id in components}


def test_original_rank_stream_assigns_train_then_validation_without_mutating_pool():
    module = sampler()
    original = pool()
    before = original.copy(deep=True)
    frame = module.construct_units(original, set(), "development", [("training", 2), ("validation", 1)])
    replay = module.construct_units(original, set(), "development", [("training", 2), ("validation", 1)])
    pd.testing.assert_frame_equal(frame, replay)
    pd.testing.assert_frame_equal(original, before)
    assert frame.drop_duplicates("evaluation_group").split.tolist() == ["training", "training", "validation"]
    assert frame.original_pool_split.eq("development").all()


def test_cross_cohort_components_and_undisplayed_cached_alias_overlap_are_rejected():
    module = sampler()
    original = pool()
    frame = module.construct_units(original, set(), "development", [("training", 2), ("validation", 1)])
    frames = {role: frame[frame.split.eq(role)].copy() for role in ["training", "validation"]}
    module.all_component_aliases = mocked_aliases(module, original)
    summaries, proof = module.validate_partitions(frames, original, set(), set())
    assert summaries["training"]["units"] == 2 and proof["component_reuse"] == 0
    copied = frames["training"].iloc[[0]].assign(split="validation", evaluation_group="different_unit", pair_id="different")
    with pytest.raises(ValueError, match="reused across"):
        module.validate_partitions({**frames, "validation": copied}, original, set(), set())
    # Group strings alone cannot authorize the same component in two roles.
    copied["evaluation_group"] = frames["training"].iloc[0].evaluation_group
    with pytest.raises(ValueError, match="reused across"):
        module.validate_partitions({**frames, "validation": copied}, original, set(), set())
    real = module.all_component_aliases
    def hidden(components):
        result = real(components)
        result[next(iter(result))].add("undisplayed_cached_former_alias")
        return result
    module.all_component_aliases = hidden
    with pytest.raises(ValueError, match="undisplayed cached alias"):
        module.validate_partitions(frames, original, set(), {"undisplayed_cached_former_alias"})


def test_original_locked_partition_cannot_enter_training():
    module = sampler()
    original = pool()
    locked = module.construct_units(original, set(), "locked_test", [("locked_test", 1)])
    wrong = locked.assign(split="training")
    with pytest.raises(ValueError, match="Original split/component mismatch"):
        module.validate_partitions({"training": wrong}, original, set(), set())


def test_alias_audit_includes_other_ciks_inside_selected_component(tmp_path):
    module = sampler()
    module.POOL = tmp_path
    (tmp_path / "input_snapshot").mkdir()
    pd.DataFrame([{"cik": "1", "component_id": "one"}, {"cik": "2", "component_id": "one"},
                  {"cik": "3", "component_id": "two"}]).to_parquet(tmp_path / "family_components.parquet")
    pd.DataFrame([{"cik": "1", "name": "Current Displayed Inc"}, {"cik": "2", "name": "Hidden Linked Filer Inc"},
                  {"cik": "3", "name": "Unselected Inc"}]).to_parquet(tmp_path / "input_snapshot/sec_issuers.parquet")
    pd.DataFrame([{"cik": "2", "name": "Hidden Former Identity Inc"}]).to_parquet(tmp_path / "input_snapshot/sec_name_history.parquet")
    found = module.all_component_aliases({"one"})["one"]
    assert module.alias_keys("Hidden Linked Filer Inc") <= found
    assert module.alias_keys("Hidden Former Identity Inc") <= found
    assert not module.alias_keys("Unselected Inc") & found


def test_canonical_payload_and_persisted_key_survive_a_lost_response(tmp_path):
    module = sampler()
    first = module.canonical({"rows": [{"b": "Former", "a": "Current"}], "scope": "weak"})
    second = module.canonical({"scope": "weak", "rows": [{"a": "Current", "b": "Former"}]})
    assert first == second and b"created_at" not in first
    key, path = module.persist_key(first, tmp_path)
    assert path.is_file() and path.stat().st_size == 44
    recovered_key, recovered_path = module.persist_key(second, tmp_path)
    assert recovered_key == key and recovered_path == path
    assert Fernet(recovered_key).decrypt(Fernet(key).encrypt(first)) == first


def test_partial_freeze_cannot_overwrite_existing_protocol(tmp_path):
    module = sampler()
    module.STAGE = tmp_path
    protocol = tmp_path / "sampling_protocol.json"
    protocol.write_bytes(b"original protocol bytes")
    with pytest.raises(ValueError, match="Existing partial cohort freeze"):
        module.freeze()
    assert protocol.read_bytes() == b"original protocol bytes"
