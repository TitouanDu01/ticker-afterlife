"""Regenerate a read-only historical-clock diagnostic, French report and figure.

This reads the *current* release on every run. It does not rebuild the release,
fit a model, interpret syntactically valid dates as historical truth, or append
the research journal. Run again after the integrator's final release rebuild.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
import pyarrow.parquet as pq


ROOT = Path(__file__).resolve().parents[1]
JSON_OUT = ROOT / "data/validation/history_coverage_20261115.json"
REPORT = ROOT / "docs/HISTORICAL_COVERAGE_EXPLAINED.md"
FIGURE = ROOT / "docs/figures/historical_coverage_20261115.png"
CONTRIBUTION = ROOT / "docs/research_contributions/history_coverage_20261115.json"
PRIMARY = ROOT / "data/validation/history_coverage_primary_20261115"
CURRENT_SEC = ROOT / "data/holdouts/external_security_masters/2026-11-15/sec_openfigi_massive/sec_listing_observations.csv"
ERAS = ["Avant 1990", "1990–1999", "2000–2009", "2010–2019", "2020 et après", "Sans date"]
CATEGORIES = ["Bornes d’observations", "Continuité supplémentaire inférée",
              "Rapport annuel / fiche / liste", "Heuristique de dépôts SEC", "Ticker non daté, date placée"]
COLORS = ["#3E6C9D", "#D89D43", "#9175A6", "#BC6868", "#9AA4AD"]
SOURCES = {
    "sec_daily": "Observation du répertoire SEC courant; pas une date d’entrée en Bourse",
    "wb_sec_company_tickers": "Copie archivée du répertoire SEC; vérifier la quarantaine",
    "massive_hist": "Rosters fournisseur reconstruits rétrospectivement, échantillonnés par trimestre",
    "tenk_item5": "Association symbole–déposant extraite par règle; année du rapport, pas jour de cotation",
    "edgar_fts": "Propriétaire choisi par fréquence des résultats SEC; point de milieu d’année artificiel",
    "nasdaq_daily": "Présence dans un répertoire; CIK absent de la source native",
    "nasdaq_cross": "Répertoire de symboles et noms, pas une durée historique vérifiée",
    "rr_symbols": "Répertoire secondaire; noms et présence observés",
    "cmu_2008": "Liste de 2008 sans CIK natif; un CIK complété vient d’un rapprochement",
    "openfigi_last": "Dernier symbole non daté; fenêtre placée avec les derniers dépôts SEC",
    "regsho": "Présence sur des listes de seuil; CIK issu d’un rapprochement de noms",
}
PRIMARY_URLS = [
    "https://www.sec.gov/search-filings/edgar-application-programming-interfaces",
    "https://www.sec.gov/Archives/edgar/data/1326801/000132680113000003/fb-12312012x10k.htm",
    "https://s21.q4cdn.com/399680738/files/doc_financials/annual_reports/FB_2012_10K.pdf",
    "https://about.fb.com/news/2012/05/facebook-announces-pricing-of-initial-public-offering/",
    "https://investor.atmeta.com/investor-news/press-release-details/2022/Meta-Platforms-Inc.-to-Change-Ticker-Symbol-to-META-on-June-9/default.aspx",
    "https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_8k12b.htm",
    "https://www.nyse.com/api/nyseservice/v1/corpax/?action_date__gte=2026-07-17&action_date__lte=2026-07-22&page=1&page_size=100",
    "https://ftp.nyse.com/ShortData/Amexshvol/Amexshvol2026/Amexshvol202607/Amexshvol20260720.txt",
]


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def clean(frame):
    return frame.fillna("")


def dates(values):
    text = values.fillna("").astype(str)
    return pd.to_datetime(text.where(text.str.fullmatch(r"\d{4}-\d{2}-\d{2}")),
                          format="%Y-%m-%d", errors="coerce")


def era(value):
    if pd.isna(value):
        return ERAS[-1]
    year = value.year
    return ERAS[0] if year < 1990 else ERAS[1] if year < 2000 else ERAS[2] if year < 2010 else ERAS[3] if year < 2020 else ERAS[4]


def count_dict(series):
    return {str(key): int(value) for key, value in series.fillna("").value_counts().items()}


def native(value):
    if isinstance(value, dict):
        return {str(k): native(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [native(v) for v in value]
    if isinstance(value, np.generic):
        return value.item()
    return value


def md_table(headers, rows):
    escape = lambda x: str(x).replace("|", "/").replace("\n", " ")
    return "\n".join(["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)] +
                     ["| " + " | ".join(map(escape, row)) + " |" for row in rows])


def classify_identity(frame):
    basis = frame.boundary_basis.fillna("").astype(str)
    flags = frame.identity_quality_flags.fillna("").astype(str)
    result = pd.Series(CATEGORIES[0], index=frame.index)
    result.loc[pd.to_numeric(frame.inferred_days, errors="coerce").fillna(0).gt(0)] = CATEGORIES[1]
    result.loc[basis.str.contains("tenk_report_year|sec_fiche_report_period|symbol_list_snapshots")] = CATEGORIES[2]
    result.loc[basis.str.contains("filing_coverage_heuristic")] = CATEGORIES[3]
    result.loc[flags.str.contains("undated_last_ticker") | basis.str.contains("sec_filing_window_of_undated_ticker")] = CATEGORIES[4]
    return result


def code_anchors():
    anchors = [
        ("src/ticker_afterlife/runs.py", "new_run = allobs.groupby", "Une suite d’échantillons devient une enveloppe first_seen–last_seen, pas un relevé quotidien."),
        ("src/ticker_afterlife/build.py", "MAX_BRIDGE_DAYS =", "Des trous entre enveloppes du même émetteur peuvent être raccordés."),
        ("src/ticker_afterlife/build.py", "def _lifetime_window", "Les premières/dernières déclarations SEC délimitent une fenêtre de filtrage heuristique."),
        ("src/ticker_afterlife/build.py", "def start_from_ipo", "Une date d’offre d’IPO ne doit pas être confondue avec la première séance."),
        ("src/ticker_afterlife/build.py", "def start_from_directory", "Un nom actuel/ancien peut servir au recul d’une première borne; contrôler les homonymes."),
        ("src/ticker_afterlife/build.py", "meta = claims.sort_values", "Les dernières métadonnées nom/place/type sont agrégées par ticker×émetteur, sans garantie as-of."),
        ("src/ticker_afterlife/sources/sec.py", '"tickers": "|".join', "Les tickers du profil SEC sont courants et ne portent pas d’intervalle historique."),
        ("src/ticker_afterlife/sources/sec.py", 'for fn in doc.get("formerNames")', "Les dates d’anciens noms concernent le nom, pas tous les symboles ou titres du déposant."),
        ("src/ticker_afterlife/historical.py", 'out["date_quality"] = "undated"', "date_quality=valid teste les chaînes calendaires, pas la vérité de la date de marché."),
    ]
    out = []
    for path, text, meaning in anchors:
        lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
        found = [index + 1 for index, line in enumerate(lines) if text in line]
        out.append({"file": path, "line": found[0] if found else None,
                    "anchor_found": bool(found), "interpretation": meaning})
    return out


def snapshot_receipts():
    result = []
    for source, folder in [("sec_daily", "data/raw/snap/sec_daily"),
                           ("nasdaq_daily", "data/raw/snap/nasdaq_daily"),
                           ("massive_hist", "data/raw/massive_hist")]:
        files = sorted((ROOT / folder).glob("*.parquet"))
        rows = [(file.stem, pq.read_metadata(file).num_rows) for file in files]
        nonempty = [day for day, size in rows if size]
        result.append({"source": source, "files": len(files), "empty_files": sum(size == 0 for _, size in rows),
                       "nonempty_files": len(nonempty), "first_nonempty_file_date": min(nonempty) if nonempty else None,
                       "last_nonempty_file_date": max(nonempty) if nonempty else None,
                       "row_observations": sum(size for _, size in rows),
                       "clock_warning": "Dates de capture/paramètre de requête; pas preuve d’information disponible à cette époque."})
    return result


def make_figure(data):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(15, 7.6), gridspec_kw={"width_ratios": [1.15, 1]})
    fig.patch.set_facecolor("#FAFBFC")
    for ax in axes:
        ax.set_facecolor("#FAFBFC")
    matrix = pd.DataFrame(data["identity_start_era_by_clock"]).T.reindex(ERAS, fill_value=0).reindex(columns=CATEGORIES, fill_value=0)
    bottom = np.zeros(len(ERAS))
    for category, color in zip(CATEGORIES, COLORS):
        values = matrix[category].to_numpy(float)
        axes[0].bar(np.arange(len(ERAS)), values, bottom=bottom, color=color, width=.68, label=category)
        bottom += values
    for index, value in enumerate(bottom):
        if value:
            axes[0].text(index, value + max(bottom) * .015, f"{int(value):,}".replace(",", " "), ha="center", fontsize=9)
    axes[0].set_xticks(np.arange(len(ERAS)), ["< 1990", "1990–99", "2000–09", "2010–19", "2020+", "Sans date"])
    axes[0].set_ylim(0, max(bottom) * 1.17)
    axes[0].set_title("A · Débuts stockés des périodes ticker × émetteur", loc="left", fontweight="bold", pad=15)
    axes[0].set_ylabel("Nombre de périodes, pas nombre de sociétés")
    axes[0].set_xlabel("Année de la borne stockée, reconstitutions comprises")
    axes[0].yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{int(value):,}".replace(",", " ")))
    axes[0].legend(loc="upper left", bbox_to_anchor=(0, -.18), frameon=False, fontsize=8.2)
    evidence = data["evidence_clock_groups"]
    labels = list(evidence)
    values = [evidence[key] for key in labels]
    positions = np.arange(len(labels))
    axes[1].barh(positions, values, color=["#427C8E", "#9AA4AD", "#568EAA", "#9476A5", "#CC9A4B", "#609B80"], height=.65)
    axes[1].set_yticks(positions, labels, fontsize=9)
    axes[1].invert_yaxis()
    for pos, value in zip(positions, values):
        axes[1].text(value + max(values) * .015, pos, f"{value:,}".replace(",", " "), va="center", fontsize=9)
    axes[1].set_xlim(0, max(values) * 1.2)
    axes[1].xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{int(value) // 1000} k"))
    axes[1].set_title("B · Ce que datent les preuves supplémentaires", loc="left", fontweight="bold", pad=15)
    axes[1].set_xlabel("Enregistrements de preuve, sources pouvant se recouper")
    fig.suptitle("Une base historique contient plusieurs horloges", x=.055, ha="left", fontsize=20, fontweight="bold", y=.98)
    fig.text(.055, .92, f"{data['identity']['periods']:,} périodes stockées · les bornes observées ne sont pas toutes des dates exactes de cotation".replace(",", " "), fontsize=11, color="#4E5D6B")
    fig.text(.055, .025, "Diagnostic de la version locale, sans mesure d’exhaustivité ni votes indépendants.\n"
             "inferred_days = 0 ne prouve pas une observation quotidienne; une date primaire ne valide pas toute une période.", fontsize=9, color="#4E5D6B")
    fig.subplots_adjust(left=.065, right=.97, top=.83, bottom=.30, wspace=.52)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)


def main(write_contribution=False):
    release_names = ["identity", "tickers", "historical_evidence", "events", "security_events", "security_episodes", "sec_issuers", "sec_name_history"]
    paths = [ROOT / "data/release" / (name + ".parquet") for name in release_names]
    paths += sorted((ROOT / "data/runs").glob("*.parquet"))
    code = [ROOT / name for name in ["src/ticker_afterlife/build.py", "src/ticker_afterlife/runs.py", "src/ticker_afterlife/historical.py", "src/ticker_afterlife/sources/sec.py"]]
    paths += code
    paths.append(Path(__file__).resolve())
    paths += [ROOT / name for name in ["data/reference/security_lifecycle.json", "data/reference/verified_issuer_transitions.csv",
                                      "docs/ROUND3_GORO_ADJUDICATION.md", "docs/ROUND4_CONTINUATION_REVIEW.md"] if (ROOT / name).exists()]
    paths += [p for p in [CURRENT_SEC, PRIMARY / "collection_manifest.json", PRIMARY / "source_excerpts.json"] if p.exists()]
    primary_receipts = {"downloaded_files_checked": 0, "blocked_attempts_preserved": 0}
    if (PRIMARY / "collection_manifest.json").exists():
        receipts = json.loads((PRIMARY / "collection_manifest.json").read_text(encoding="utf-8"))
        for receipt in receipts["entries"]:
            if receipt["status"].startswith("downloaded"):
                path = PRIMARY / receipt["filename"]
                if not path.exists() or path.stat().st_size != receipt["bytes"] or sha(path) != receipt["sha256"]:
                    raise RuntimeError("Primary-source receipt no longer matches: " + receipt["filename"])
                paths.append(path)
                primary_receipts["downloaded_files_checked"] += 1
            else:
                primary_receipts["blocked_attempts_preserved"] += 1
    before = {p.relative_to(ROOT).as_posix(): sha(p) for p in paths if p.exists()}
    tables = {name: pd.read_parquet(ROOT / "data/release" / (name + ".parquet"))
              for name in release_names if (ROOT / "data/release" / (name + ".parquet")).exists()}
    identity, evidence = tables["identity"], tables["historical_evidence"]
    flags = identity.identity_quality_flags.fillna("").astype(str)
    starts, ends = dates(identity.valid_from), dates(identity.valid_to)
    lower, upper = dates(identity.valid_from_min), dates(identity.valid_to_max)
    trans = dates(identity.verified_transition_date)
    tagged = trans.notna()
    adjacent = trans.eq(starts) | trans.eq(ends + pd.Timedelta(days=1)) | trans.eq(ends)
    category = classify_identity(identity)
    matrix = pd.crosstab(starts.map(era), category).reindex(ERAS, fill_value=0).reindex(columns=CATEGORIES, fill_value=0)
    run_info = []
    for path in sorted((ROOT / "data/runs").glob("*.parquet")):
        frame = pd.read_parquet(path)
        if not {"first_seen", "last_seen", "ticker"} <= set(frame):
            continue
        first, last = dates(frame.first_seen), dates(frame.last_seen)
        run_info.append({"source": path.stem, "rows": len(frame), "symbols": int(frame.ticker.nunique()),
                         "earliest_envelope_start": first.min().date().isoformat() if first.notna().any() else None,
                         "latest_envelope_end": last.max().date().isoformat() if last.notna().any() else None,
                         "clock": SOURCES.get(path.stem, "Horloge non classée: ne pas supposer une validité historique exacte.")})
    ev_first, ev_last = dates(evidence.first_date), dates(evidence.last_date)
    source_info = []
    for source, frame in evidence.groupby("source"):
        first, last = dates(frame.first_date), dates(frame.last_date)
        source_info.append({"source": source, "rows": len(frame), "symbols": int(frame.ticker.nunique()),
                            "valid_calendar_rows": int((first.notna() | last.notna()).sum()),
                            "first_clock": first.min().date().isoformat() if first.notna().any() else None,
                            "last_clock": last.max().date().isoformat() if last.notna().any() else None,
                            "date_basis": sorted(set(frame.date_basis.fillna(""))),
                            "evidence_kind": sorted(set(frame.evidence_kind.fillna("")))})
    kind_counts = count_dict(evidence.evidence_kind)
    clock_groups = {
        "Règlement / livraison (FTD)": kind_counts.get("sparse_observation_span", 0),
        "Inventaires fournisseurs": kind_counts.get("undated_vendor_inventory", 0),
        "Couverture des prix": kind_counts.get("price_coverage", 0),
        "Publication de documents": kind_counts.get("historical_published_document_claim", 0),
        "IPO, indices et autres assertions": sum(value for key, value in kind_counts.items() if key not in {
            "sparse_observation_span", "undated_vendor_inventory", "price_coverage", "historical_published_document_claim", "exchange_market_action_claim"}),
        "Actions annoncées par une Bourse": kind_counts.get("exchange_market_action_claim", 0),
    }
    example_cols = ["ticker", "issuer_id", "cik", "issuer_name", "valid_from", "valid_to", "valid_from_min", "valid_to_max",
                    "sources", "boundary_basis", "identity_quality_flags", "inferred_days", "verified_transition_date", "verified_transition_url", "end_reason"]
    examples = clean(identity.loc[identity.ticker.isin(["S", "FB", "META", "GORO"]), example_cols]).to_dict("records")
    fb_starts = identity.loc[identity.ticker.eq("FB") & identity.cik.fillna("").eq("1326801"), "valid_from"].fillna("").tolist()
    security_events = tables.get("security_events", pd.DataFrame())
    security_episodes = tables.get("security_episodes", pd.DataFrame())
    known_publication = int(dates(security_events.published_date).notna().sum()) if len(security_events) else 0
    goro_start = security_events.loc[security_events.event_id.eq("GORO-new-trading-start-20260720")].to_dict("records") if len(security_events) else []
    scoped = identity.loc[identity.scope.eq("nyse_nasdaq_stock")]
    current = None
    if CURRENT_SEC.exists():
        ref = pd.read_csv(CURRENT_SEC, dtype=str, keep_default_na=False)
        release_pairs = set(zip(identity.ticker.astype(str), identity.cik.fillna("").astype(str)))
        active_pairs = set(zip(identity.loc[identity.is_active, "ticker"].astype(str), identity.loc[identity.is_active, "cik"].fillna("").astype(str)))
        pairs = set(zip(ref.ticker, ref.cik))
        current = {"observation_at_utc": sorted(set(ref.observation_at_utc)), "listing_rows": len(ref),
                   "CIKs": int(ref.cik.nunique()), "symbols": int(ref.ticker.nunique()),
                   "pairs_in_any_release_period": len(pairs & release_pairs), "pairs_in_active_release_period": len(pairs & active_pairs),
                   "pairs_not_in_any_release_period": len(pairs - release_pairs),
                   "meaning": "Accord avec un répertoire SEC courant, sans garantie de stock commun, de continuité passée ou de vérité indépendante."}
    data = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(), "scope": "Read-only release history-clock diagnostic, no ML fit/evaluation or canonical mutation",
        "primary_source_receipt_validation": primary_receipts,
        "input_sha256": before, "identity": {"periods": len(identity), "symbols": int(identity.ticker.nunique()),
            "issuer_ids": int(identity.issuer_id.nunique()), "in_scope_periods": len(scoped), "in_scope_issuer_ids": int(scoped.issuer_id.nunique()),
            "in_scope_native_or_enriched_nonblank_CIKs": int(scoped.loc[scoped.cik.fillna("").ne(""), "cik"].nunique()),
            "current_open_periods": int(identity.is_active.sum()), "undated_placed_periods": int(category.eq(CATEGORIES[4]).sum()),
            "periods_with_positive_inferred_days_counter": int(pd.to_numeric(identity.inferred_days, errors="coerce").fillna(0).gt(0).sum()),
            "periods_with_nontrivial_boundary_window": int((lower.lt(starts) | upper.gt(ends)).sum()),
            "corporate_transition_tagged_periods": int(tagged.sum()), "corporate_tag_not_adjacent_to_this_period_boundary": int((tagged & ~adjacent).sum()),
            "name_matched_CIK_periods": int(identity.cik_source.fillna("").eq("name_match").sum()),
            "boundary_basis_counts": count_dict(identity.boundary_basis), "source_family_count_distribution": count_dict(identity.n_source_families),
            "category_counts": count_dict(category)},
        "identity_start_era_by_clock": matrix.to_dict(orient="index"),
        "evidence": {"rows": len(evidence), "symbols": int(evidence.ticker.nunique()), "date_quality_counts": count_dict(evidence.date_quality),
                     "calendar_rows_with_date": int((ev_first.notna() | ev_last.notna()).sum()),
                     "clock_warning": "date_quality=valid est une validation de format/calendrier seulement."},
        "evidence_clock_groups": clock_groups, "evidence_sources": source_info, "raw_run_source_windows": run_info,
        "raw_snapshot_receipts": snapshot_receipts(), "code_anchors": code_anchors(), "current_SEC_comparison": current,
        "curated_security_examples": {"event_records": len(security_events), "episode_records": len(security_episodes),
            "events_with_known_publication_day": known_publication, "events_without_known_publication_day": len(security_events) - known_publication,
            "meaning": "Exemples de titres revus séparément; pas un master exhaustif ni une validation de toutes les périodes d’émetteur."},
        "GORO_existing_adjudication": {"first_successor_session_events": goro_start,
            "prior_adjudication": "docs/ROUND3_GORO_ADJUDICATION.md",
            "contrary_filing_retained": True,
            "interpretation": "July17 corporate end-of-day succession differs from July20 NYSEAmerican first session, established by named exchange actions plus venue executions. Contrary issuer filing cannot overturn that adjudication in isolation.",
            "draft_correction": "An initial diagnostic draft overread the contrary issuer paragraph without the existing exchange/execution adjudication. Corrected before integration; no canonical data or references changed."},
        "examples": examples, "FB_first_trading_diagnostic": {"stored_FB_CIK1326801_starts": fb_starts,
            "issuer_10K_stated_first_trading_date": "2012-05-18", "pricing_registration_day": "2012-05-17",
            "release_start_matches_primary": bool(fb_starts) and min(fb_starts) == "2012-05-18", "primary_stage": PRIMARY.relative_to(ROOT).as_posix()},
        "limitations": ["No denominator of the true historical exchange universe: no completeness percentage computed.",
            "Stored first/last dates and report years are not all exact listing/delisting dates.",
            "inferred_days counts additional bridges/extensions, not all unobserved days inside sampled run envelopes.",
            "Publisher-family counts are not proof of independent corroboration; current SEC aliases are retrospective.",
            "Corporate transition metadata validates a specific handoff, not an entire older period or security continuity.",
            "CIK identifies an SEC filer, not necessarily an immutable economic company or individual share class.",
            "S fiche examples include unresolved extraction candidates, retained and not adjudicated by this diagnostic."],
    }
    after = {p.relative_to(ROOT).as_posix(): sha(p) for p in paths if p.exists()}
    if before != after:
        raise RuntimeError("Inputs changed during diagnostic. Rerun after the release rebuild has completed.")
    assert sum(data["identity"]["category_counts"].values()) == len(identity)
    assert int(matrix.to_numpy().sum()) == len(identity)
    assert sum(clock_groups.values()) == len(evidence)
    make_figure(data)
    report = render_report(data)
    JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
    JSON_OUT.write_text(json.dumps(native(data), indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    REPORT.write_text(report, encoding="utf-8")
    if write_contribution:
        contribution = {"question": "Quelle part de la base décrit une référence actuelle, des observations historiques ou des bornes reconstruites, et quelles dates peuvent être trompeuses ?",
            "action": "Audited SEC/profile/run/build clock semantics read-only; computed release era/uncertainty/source diagnostics and regenerated a French report/scientific graph. Collected a primary issuer FY2012 10-K PDF and pricing press release with verified TLS to distinguish FB pricing/registration from first trading; retained SEC HTML403. No canonical/model modifications or new ML evaluation.",
            "outcome": f"Diagnostic generated from {len(identity)}periods and{len(evidence)}supplemental evidence rows. Current-source comparison and allquality/source/era counts derive from hashed inputs. FB first-trading reference is2012-05-18, distinct fromMay17pricing/registration. inferreddays=0doesnotmean daily observations; GOROcorporate tags are not whole-period verification; unresolvedSfiche extraction candidates remain explicit.",
            "status": "verified", "actor": "Codex / independent historical coverage and source-clock diagnostic", "event_date": "2026-11-15", "record_origin": "live",
            "source_urls": PRIMARY_URLS, "evidence": {"identity": data["identity"], "FB_first_trading_diagnostic": data["FB_first_trading_diagnostic"],
                "GORO_existing_adjudication": data["GORO_existing_adjudication"],
                "release_input_sha256": before["data/release/identity.parquet"], "current_SEC_comparison": current, "new_model_fits": 0,
                "all_category_and_era_totals_reconcile": True, "inputs_unchanged_during_diagnostic": True},
            "artifacts": [str(p.relative_to(ROOT)).replace("\\", "/") for p in [Path(__file__).resolve(), JSON_OUT, REPORT, FIGURE, PRIMARY]],
            "limitations": data["limitations"], "next_step": "Integrator should rerun this script after final canonical rebuild, inspect the graph, then append the current contribution. Keep precise primary issuer/security constraints separate from observation-only current additions; preserve prior consumed ML finals.",
            "tags": ["historical-coverage", "source-clocks", "French-report", "primary-FB-trading-date", "GORO", "uncertainty", "no-ML-fit"]}
        CONTRIBUTION.write_text(json.dumps(native(contribution), indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"identity_periods": len(identity), "historical_evidence_rows": len(evidence), "FB": data["FB_first_trading_diagnostic"],
                      "output": str(JSON_OUT.relative_to(ROOT)), "inputs_unchanged": True}, ensure_ascii=False))


def render_report(data):
    i, e = data["identity"], data["evidence"]
    current = data["current_SEC_comparison"]
    current_text = (f"Le relevé SEC du {current['observation_at_utc'][0][:10]} contient **{current['listing_rows']:,} lignes de cotation / {current['CIKs']:,} CIKs**. "
                    f"{current['pairs_in_any_release_period']:,} associations exactes ticker–CIK figurent quelque part dans la version reconstruite, "
                    f"{current['pairs_in_active_release_period']:,} dans une période ouverte; {current['pairs_not_in_any_release_period']:,} n’y figurent pas. "
                    "C’est un rapprochement descriptif avec une référence actuelle, pas une mesure indépendante de qualité historique." if current else "Aucun relevé SEC externe courant n’a été lu.")
    fb = data["FB_first_trading_diagnostic"]
    fb_note = ("La borne FB/1326801 de la version lue correspond maintenant au 18 mai 2012." if fb["release_start_matches_primary"] else
               f"**Écart à traiter :** la version lue place FB/1326801 à {', '.join(fb['stored_FB_CIK1326801_starts'])}; cela ne correspond pas au premier jour de cotation déclaré par l’émetteur.")
    source_rows = [(row["source"], row["rows"], row["earliest_envelope_start"], row["latest_envelope_end"], row["clock"]) for row in data["raw_run_source_windows"]]
    evidence_rows = [(row["source"], row["rows"], row["valid_calendar_rows"], row["first_clock"], row["last_clock"], "; ".join(row["date_basis"])) for row in data["evidence_sources"]]
    example_rows = [(row["ticker"], row["issuer_name"], row["cik"] or row["issuer_id"], row["valid_from"], row["valid_to"] or "ouverte", row["boundary_basis"]) for row in data["examples"]]
    anchors = "\n".join(f"- `{r['file']}:{r['line']}` : {r['interpretation']}" for r in data["code_anchors"])
    reviewed = data["curated_security_examples"]
    return f"""# Comprendre la couverture historique de Ticker Afterlife

Généré le {data['generated_at_utc']}. Les nombres viennent de la version locale dont les empreintes sont enregistrées dans `data/validation/history_coverage_20261115.json`. Régénération après chaque reconstruction : `python scripts/audit_history_coverage_20261115.py --write-contribution`. Le script ne modifie ni la base, ni les modèles, ni le journal central.

## Une référence actuelle et une histoire ne répondent pas à la même question

Un répertoire courant répond à « quel déposant est associé à ce symbole dans le fichier observé aujourd’hui ? ». Une base historique cherche « quel émetteur utilisait ce symbole à cette date, selon quelles pièces, et avec quelle incertitude ? ». La présence actuelle d’un ticker ne permet pas de le reporter automatiquement dans les années antérieures. Un CIK décrit un déposant SEC; ce n’est pas un identifiant immuable de chaque action ou de toute continuité économique.

{current_text}

La base reconstruite contient **{i['periods']:,} périodes ticker × émetteur**, **{i['symbols']:,} symboles** et **{i['issuer_ids']:,} identifiants d’émetteur stockés**. Le périmètre NYSE/Nasdaq étiqueté stock représente {i['in_scope_periods']:,} périodes / {i['in_scope_issuer_ids']:,} identifiants, dont {i['in_scope_native_or_enriched_nonblank_CIKs']:,} CIKs distincts non vides. Les identifiants temporaires, réorganisations, classes multiples et changements de CIK empêchent d’appeler simplement ces totaux « sociétés vérifiées ». Aucun dénominateur historique exhaustif n’a été obtenu, donc aucun pourcentage d’exhaustivité n’est calculé.

## Les horloges et leurs limites

Une capture donne une présence observée; un rapport annuel donne une période de rapport; une publication date le document; une IPO peut fournir une date d’offre différente de la première séance; une liste FTD décrit des obligations de règlement; une source de prix donne sa couverture. Ces dates ne sont pas interchangeables.

Dans les preuves supplémentaires, **{e['calendar_rows_with_date']:,} lignes** ont au moins une date au format/calendrier valide. **`date_quality=valid` signifie seulement une validation syntaxique et calendaire**, pas une date de cotation validée. Le tableau garde donc le sens de chaque horloge :

{md_table(['Source', 'Lignes', 'Avec date calendaire', 'Première borne', 'Dernière borne', 'Sens des dates'], evidence_rows)}

Les sommes sont des lignes de preuve, avec recoupements possibles, et non des confirmations indépendantes. Le nombre de sources ou de familles éditrices n’est pas une probabilité de vérité.

## Ce qui est observé, grossier ou inféré

{md_table(['Classe de diagnostic (exclusive)', 'Périodes'], [(key, value) for key, value in i['category_counts'].items()])}

Ces classes décrivent la mécanique des bornes; aucune ne certifie toute la durée. {i['periods_with_nontrivial_boundary_window']:,} périodes portent une fenêtre élargie autour d’au moins une borne; {i['undated_placed_periods']:,} reposent sur un dernier ticker non daté placé dans une fenêtre. {i['periods_with_positive_inferred_days_counter']:,} ont un compteur `inferred_days` positif. **Un compteur nul ne prouve pas une observation quotidienne** : les échantillons successifs d’une source sont déjà comprimés en enveloppes `first_seen–last_seen`, et ce compteur mesure surtout les raccordements/extensions supplémentaires. Les métadonnées de nom, type et place peuvent être les dernières observées pour ticker × CIK et ne sont pas garanties historiques à chaque date.

La couche séparée de titres contient {reviewed['event_records']} événements et {reviewed['episode_records']} épisodes revus; {reviewed['events_without_known_publication_day']} événements n’ont pas de jour de publication établi. Ce sont des exemples bornés, pas une validation exhaustive de la table des émetteurs. Le diagnostic trouve {i['corporate_transition_tagged_periods']} périodes étiquetées par un jalon corporate primaire; pour {i['corporate_tag_not_adjacent_to_this_period_boundary']}, la date indiquée n’est même pas adjacente à une borne de cette ligne. L’étiquette porte sur un transfert précisément documenté, pas sur toute l’histoire du symbole ni sur une continuité de classe d’actions.

![Horloges et bornes historiques](figures/historical_coverage_20261115.png)

La partie A compte les débuts **stockés**, y compris les reconstructions et dates placées; elle ne décrit pas la population historique totale du marché. La partie B sépare les horloges des preuves. Les nombres de lignes ne mesurent ni précision, ni nouveauté, ni observations indépendantes.

## Fenêtres des sources de reconstruction

{md_table(['Source', 'Runs', 'Début d’enveloppe min.', 'Fin d’enveloppe max.', 'Horloge / prudence'], source_rows)}

Les extrêmes des enveloppes ne garantissent pas une couverture continue entre eux. Les copies SEC anciennes peuvent être mises en quarantaine; les noms des profils et `formerNames` sont maintenus rétrospectivement. Les dates d’anciens noms ne donnent pas la durée de tous les tickers du déposant. Le filtrage SEC première déclaration −90 jours / dernière +730 jours est heuristique, pas une naissance/disparition juridique.

## Exemples : S, FB/META et GORO

{md_table(['Ticker', 'Nom affiché (pas forcément as-of)', 'CIK / identifiant', 'Début stocké', 'Fin stockée', 'Base de borne'], example_rows)}

**S :** Sears, Sprint et SentinelOne illustrent l’intérêt d’une jointure datée. Les anciennes lignes de microfiches sans CIK restent incertaines; une chaîne comme « Fiscal Year Ends: 3/31 Sic Wo: 652 » est un candidat évident à la revue d’extraction, pas une entreprise démontrée. Ce diagnostic ne la supprime pas et ne valide pas les autres noms anciens par proximité.

**FB/META :** le même CIK 1326801 permet de suivre le changement FB→META, tandis que d’autres émetteurs/titres ont utilisé ces symboles. Le changement de ticker du 9 juin 2022 est distinct du changement de nom de 2021. Pour l’introduction de Facebook, le [10-K 2012, Item5](https://www.sec.gov/Archives/edgar/data/1326801/000132680113000003/fb-12312012x10k.htm) et sa [copie du site investisseurs](https://s21.q4cdn.com/399680738/files/doc_financials/annual_reports/FB_2012_10K.pdf) indiquent le **18 mai 2012** pour la cotation. Le [communiqué de prix du 17 mai](https://about.fb.com/news/2012/05/facebook-announces-pricing-of-initial-public-offering/) annonçait la séance du lendemain. {fb_note} Les pièces, empreintes, courts extraits et le refus HTTP403 de l’HTML SEC sont conservés dans `data/validation/history_coverage_primary_20261115/`.

**GORO :** le transfert 1160791→1515964 prend effet corporate le 17 juillet 2026 après clôture; **la première séance du successeur comme GORO sur NYSE American est établie au 20 juillet** par les actions nominatives de la Bourse et les exécutions de place, selon l’[adjudication existante](ROUND3_GORO_ADJUDICATION.md). Le [dépôt de succession](https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_8k12b.htm) contient une affirmation contraire de non-cotation immédiate : elle reste conservée, mais ne remplace pas l’ensemble des preuves plus directes de la Bourse. L’heure exacte du premier échange reste inconnue. Une première lecture isolée de ce paragraphe dans le brouillon du diagnostic a été corrigée après lecture du dossier complet. Enfin, l’étiquette corporate du 17 juillet sur une ancienne ligne 2006–2010 ne valide pas toute cette ancienne période. Date juridique, première séance, horloge documentaire et anciennes lacunes restent séparées.

## Contrôles utiles avant et après l’ajout d’un répertoire courant

1. Une nouvelle observation actuelle commence à son jour observé, sauf pièce historique distincte et explicitement liée au bon émetteur/titre. Un nom courant ou ancien ne suffit pas à la rétroprojection.
2. Comparer les bornes avant/après reconstruction : les raccordements de runs, démarrages IPO et listes nominatives peuvent élargir une période.
3. Garder date d’annonce, date d’effet corporate, première séance, date du document et date de collecte distinctes; conserver les contradictions.
4. Limiter une correction primaire au CIK/ticker/classe concernés. Ne pas transformer une association d’émetteur en master complet de titres.

Points de code audités :

{anchors}

Le [cadre des API SEC](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) décrit les métadonnées courantes/anciens noms et l’historique des dépôts, pas une garantie de périodes boursières exhaustives. Ce rapport est un diagnostic scientifique reproductible de la base locale; aucune nouvelle performance ML ou supériorité sur un master commercial n’en est déduite.
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-contribution", action="store_true")
    args = parser.parse_args()
    main(write_contribution=args.write_contribution)
