"""Retrospective vendor-roster reassignment experiment, separate from the resolver.

An absent symbol is NOT a verified released exchange symbol. A different CIK
is NOT proof of an unrelated economic company. No bankruptcy labels occur here.
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

STOCK_TYPES = frozenset({"CS", "OS", "ADRC", "ADRP", "REIT"})
VENUES = frozenset({"XNYS", "XNAS"})
FEATURES = ["symbol_length", "vowel_share", "repeat_share", "log_prior_presence",
            "log_owner_spell", "log_prior_cik_changes", "nyse", "adr", "reit"]
HORIZON = 8


def clean_cik(value) -> str:
    if pd.isna(value) or str(value).strip() == "":
        return ""
    value = re.sub(r"\.0$", "", str(value).strip())
    if not value.isdigit():
        raise ValueError("Malformed nonblank source CIK")
    return value.lstrip("0")


def normalize(frame: pd.DataFrame) -> dict[str, dict]:
    """Keep all roster types: filtering first would fabricate vacant symbols."""
    required = {"ticker", "cik", "type", "primary_exchange"}
    if not required.issubset(frame.columns):
        raise ValueError("Incomplete source schema")
    result = {}
    for row in frame.fillna("").to_dict("records"):
        ticker = str(row["ticker"]).strip()
        if not ticker:
            raise ValueError("Blank source ticker")
        if ticker in result:
            raise ValueError("Ambiguous duplicate ticker in snapshot")
        result[ticker] = {"cik": clean_cik(row["cik"]), "type": str(row["type"]),
                          "venue": str(row["primary_exchange"])}
    return result


def read_snapshots(folder: Path) -> tuple[list[tuple[str, dict]], list[dict]]:
    """Reject internal empty/short/truncated rosters instead of implying exits."""
    snapshots, audit = [], []
    for path in sorted(folder.glob("*.parquet")):
        day = path.stem
        pd.Timestamp(day)
        frame = pd.read_parquet(path)
        audit.append({"date": day, "rows": len(frame), "sha256": digest(path),
                      "used": bool(len(frame)),
                      "blank_cik": int(frame["cik"].fillna("").astype(str).eq("").sum()),
                      "blank_type": int(frame["type"].fillna("").astype(str).eq("").sum()),
                      "blank_venue": int(frame["primary_exchange"].fillna("").astype(str).eq("").sum())})
        if frame.empty:
            if snapshots:
                raise ValueError("Internal empty snapshot cannot establish absence")
            continue
        if len(frame) < 500:
            raise ValueError("Suspiciously short source roster")
        if snapshots:
            gap = (pd.Timestamp(day) - pd.Timestamp(snapshots[-1][0])).days
            if not 80 <= gap <= 100:
                raise ValueError("Observation grid is not quarterly")
            if len(frame) < .8 * len(snapshots[-1][1]):
                raise ValueError("Possible truncated source roster")
        snapshots.append((day, normalize(frame)))
    if len(snapshots) < 10:
        raise ValueError("Insufficient quarterly history")
    return snapshots, audit


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def component_map(snapshots: list[tuple[str, dict]]) -> dict[str, str]:
    """Full-series IDs only guard splits; they never enter predictive features.

    This closure prevents a ticker or any source-reported issuer from spanning
    splits, including future reassignments. It is not an ultimate-parent graph.
    """
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        if parent[x] != x:
            parent[x] = find(parent[x])
        return parent[x]

    for _, roster in snapshots:
        for ticker, row in roster.items():
            a = find("T:" + ticker)
            if row["cik"]:
                b = find("C:" + row["cik"])
                if a != b:
                    parent[max(a, b)] = min(a, b)
    groups = {}
    for node in list(parent):
        groups.setdefault(find(node), []).append(node)
    keys = {root: hashlib.sha256("\n".join(sorted(nodes)).encode()).hexdigest()
            for root, nodes in groups.items()}
    return {(node[2:] if node.startswith("T:") else node): keys[find(node)] for node in parent}


def build_episodes(snapshots: list[tuple[str, dict]]) -> pd.DataFrame:
    """Create one landmark at the first absent quarter OF EACH vacancy spell.

    Feature histories stop before that landmark; label scanning is separate.
    Direct CIK switches without a vacant quarter are outside this target.
    """
    history, records = {}, []
    for i, (day, roster) in enumerate(snapshots):
        if i:
            previous = snapshots[i - 1][1]
            for ticker, old in previous.items():
                if ticker in roster or not re.fullmatch(r"[A-Z]{1,5}", ticker):
                    continue
                if not old["cik"] or old["type"] not in STOCK_TYPES or old["venue"] not in VENUES:
                    continue
                hist = history[ticker]
                features = {
                    "symbol_length": len(ticker),
                    "vowel_share": sum(c in "AEIOU" for c in ticker) / len(ticker),
                    "repeat_share": 1 - len(set(ticker)) / len(ticker),
                    "log_prior_presence": math.log1p(hist["presence"]),
                    "log_owner_spell": math.log1p(hist["spell"]),
                    "log_prior_cik_changes": math.log1p(hist["changes"]),
                    "nyse": int(old["venue"] == "XNYS"),
                    "adr": int(old["type"] in {"ADRC", "ADRP"}),
                    "reit": int(old["type"] == "REIT"),
                }
                status, step, return_day, new_cik = "right_censored", 0, "", ""
                for j in range(1, HORIZON + 1):
                    if i + j >= len(snapshots):
                        break
                    next_day, future = snapshots[i + j]
                    step = j
                    if ticker in future:
                        new_cik = future[ticker]["cik"]
                        status = ("unknown_return" if not new_cik else
                                  "same_cik" if new_cik == old["cik"] else "different_cik")
                        return_day = next_day
                        break
                else:
                    status = "no_return"
                # A return at step8 bypasses the loop's else and retains its type.
                records.append({"episode_id": ticker + "@" + day, "ticker": ticker,
                                "origin": day, "origin_index": i, "old_cik": old["cik"],
                                "status": status, "followup_steps": step,
                                "return_date": return_day, "return_cik": new_cik,
                                "event_left_date": snapshots[i + step - 1][0] if return_day else "",
                                **features})
        for ticker, row in roster.items():
            prior = history.get(ticker, {"presence": 0, "spell": 0, "changes": 0,
                                         "last_cik": "", "last_known_cik": "", "last_index": -2})
            cik = row["cik"]
            continuing = prior["last_index"] == i - 1 and cik and cik == prior["last_cik"]
            history[ticker] = {
                "presence": prior["presence"] + 1,
                "spell": prior["spell"] + 1 if continuing else 1,
                "changes": prior["changes"] + int(bool(cik and prior["last_known_cik"] and cik != prior["last_known_cik"])),
                "last_cik": cik, "last_known_cik": cik or prior["last_known_cik"], "last_index": i,
            }
    return pd.DataFrame(records)


def assign_splits(episodes: pd.DataFrame, components: dict[str, str], excluded_tickers: list[str]) -> pd.DataFrame:
    out = episodes.copy()
    out["component"] = out.ticker.map(components)
    excluded = {components[t] for t in excluded_tickers if t in components}
    out["split"] = "outside_windows"
    out.loc[out.component.isin(excluded), "split"] = "reviewed_component"
    used = set(excluded)
    windows = [("train", 2004, 2012), ("validation", 2015, 2017), ("test", 2020, 2023)]
    year = out.origin.str[:4].astype(int)
    for name, start, end in windows:
        in_window = year.between(start, end) & ~out.component.isin(excluded)
        blocked = in_window & out.component.isin(used)
        out.loc[blocked, "split"] = "earlier_component"
        selected = in_window & ~out.component.isin(used)
        out.loc[selected, "split"] = name
        used.update(out.loc[selected, "component"])
    return out


def risk_rows(episodes: pd.DataFrame, snapshots: list[tuple[str, dict]], cutoff: str) -> pd.DataFrame:
    rows = []
    for ep in episodes.to_dict("records"):
        for step in range(1, min(HORIZON, ep["followup_steps"]) + 1):
            next_day = snapshots[ep["origin_index"] + step][0]
            if next_day > cutoff:
                break
            at_return = ep["return_date"] == next_day
            if at_return and ep["status"] == "unknown_return":
                break  # unobserved outcome, never label none
            outcome = 1 if at_return and ep["status"] == "different_cik" else 2 if at_return else 0
            rows.append({"episode_id": ep["episode_id"], "component": ep["component"],
                         "step": step, "outcome": outcome, **{k: ep[k] for k in FEATURES}})
            if at_return:
                break
    return pd.DataFrame(rows)


def design(rows: pd.DataFrame) -> np.ndarray:
    return np.column_stack([rows[FEATURES].to_numpy(float)] +
                           [(rows.step.to_numpy() == q).astype(float) for q in range(1, HORIZON + 1)])


def cumulative_incidence(hazards: np.ndarray) -> np.ndarray:
    """Rows=quarters, columns=none/different/same. Preserve competing risk."""
    hazards = np.asarray(hazards, dtype=float)
    if hazards.shape != (HORIZON, 3) or not np.isfinite(hazards).all():
        raise ValueError("Expected eight quarterly three-state hazards")
    if (hazards < 0).any() or not np.allclose(hazards.sum(axis=1), 1, atol=1e-10):
        raise ValueError("Invalid probability simplex")
    survival, incidence, result = 1., 0., []
    for none, different, same in hazards:
        incidence += survival * different
        survival *= none
        result.append(incidence)
    return np.asarray(result)


def known_label(ep: dict, horizon: int) -> int | None:
    """First-return endpoint: same-CIK return is terminal, unknown is unresolved."""
    step = int(ep["followup_steps"])
    if ep["status"] == "different_cik" and step <= horizon:
        return 1
    if ep["status"] == "same_cik" and step <= horizon:
        return 0
    if ep["status"] == "unknown_return" and step <= horizon:
        return None
    if step >= horizon:
        return 0
    return None


def fit_hazard(rows: pd.DataFrame) -> tuple[dict, float]:
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    x, y = design(rows), rows.outcome.to_numpy()
    if set(y) != {0, 1, 2}:
        raise ValueError("Training needs both return causes and no-return intervals")
    scaler = StandardScaler().fit(x)
    model = LogisticRegression(C=1., solver="lbfgs", max_iter=3000, random_state=0)
    model.fit(scaler.transform(x), y)
    if max(model.n_iter_) >= model.max_iter:
        raise ValueError("Hazard fit did not converge")
    portable = {"classes": model.classes_.tolist(), "mean": scaler.mean_.tolist(),
                "scale": scaler.scale_.tolist(), "coef": model.coef_.tolist(),
                "intercept": model.intercept_.tolist(), "feature_names": FEATURES + [f"quarter_{q}" for q in range(1, 9)]}
    difference = float(np.max(np.abs(predict_hazard(portable, rows) - model.predict_proba(scaler.transform(x)))))
    if difference > 1e-12:
        raise ValueError("Portable inference disagrees")
    return portable, difference


def predict_hazard(model: dict, rows: pd.DataFrame) -> np.ndarray:
    x = (design(rows) - np.asarray(model["mean"])) / np.asarray(model["scale"])
    logits = x @ np.asarray(model["coef"]).T + np.asarray(model["intercept"])
    exp = np.exp(logits - logits.max(axis=1, keepdims=True))
    return exp / exp.sum(axis=1, keepdims=True)


def baseline_hazards(rows: pd.DataFrame, short: bool | None = None) -> np.ndarray:
    if short is not None:
        rows = rows.loc[rows.symbol_length.le(3) == short]
    result = []
    for step in range(1, HORIZON + 1):
        counts = Counter(rows.loc[rows.step.eq(step), "outcome"])
        values = np.array([counts.get(c, 0) + .5 for c in [0, 1, 2]])
        result.append(values / values.sum())
    return np.asarray(result)
