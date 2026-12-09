# Score-blind graph pilot cohort audit and preparation

16 November 2026. Worker: Codex graph-cohort audit. This worker performed no
model fit, scoring, graph-edge selection or final-outcome inspection. The central
journal has not been modified by this worker.

## Findings

The latest reusable exclusion seed is
`data/experiments/audit_priority_pilot_v3/score_blind_exclusion_cache.json`.
It blocks 35,544 previously consumed CIKs and 155,164 alias keys, but predates
that experiment's own consumed endpoints. It is insufficient by itself for a
new experiment.

I added all native-reference CIKs and names in V3's `observations.parquet`, all
candidate CIKs in V3's `candidate_membership.parquet`, then recomputed the
fixed-point current/former-name and known-family closure. The prior `alias_keys`
function retains raw, normalized core and sorted-core forms. The closure
converged in two iterations with **46,255 blocked CIKs and 200,472 alias keys**.

Within the existing historical-stock-screened pool, **766 CIKs in 764 known
family components survive**. All actual SEC current/former literal names for
those CIKs supply **815 nodes**. The node counts by CIK are:

| Actual distinct names | CIKs |
|---|---:|
| 1 | 725 |
| 2 | 33 |
| 3 | 8 |

There are 331,705 possible unordered node pairs and **57 same-CIK pairs**.
Only 41 issuers have multiple names and eight have three, so independent group
support is small. These are score-blind source-label counts, not model results.

The broader surviving SEC catalogue has 20,945 CIKs, including 3,111 with at
least two names and 761 with at least three. I did not broaden the selected
historical-stock scope to increase the positive sample. No fresh independently
adjudicated historical group gold standard was established by this audit.

## Meaning of the labels

The usable fallback is **SEC CIK name-family association**. Equal native CIKs
label current/former name records as a source association, not independently
adjudicated legal continuity, share-class identity, exchange listing or correct
point-in-time security history. Different CIKs in one known family component
remain different weak labels. A successor edge does not make two registrants
equivalent.

Historical stock screening is inherited from a derived historical pool; no new
primary common-stock eligibility checks were performed here. Known alias/family
closure can miss undisclosed relationships.

The native SEC parser stores `formerNames[].from/to` values in
`sec_name_history.parquet`. These remain attributed native name intervals,
not legal, listing, publication or investor-availability clocks. Current-name
validity, publication and original retrieval dates were not available from the
consulted name tables and remain blank. SEC URLs are source locators, not new
downloads or evidence of a live check.

## Prepared input

`scripts/prepare_graph_pilot_20261116.py` now reproduces preparation only. It
retains all surviving issuers and all their actual names; it performs no
label-dependent pair sampling or synthetic name generation.

Output folder: `data/experiments/graph_review_pilot_20261116/input/`.

| File | Purpose |
|---|---|
| `nodes.csv` | All 815 opaque-hash node IDs and literal source names, with weak CIK labels and known-family IDs reserved for evaluation/exclusion |
| `eligible_issuers.csv` | All 766 eligible historical-pool issuer records |
| `excluded_CIKs.csv`, `excluded_alias_keys.json` | Final expanded exclusion closure |
| `SEC_current_name_rows.parquet`, `SEC_former_name_rows.parquet` | Consulted name-column snapshots, retaining native metadata |
| `known_family_components.parquet` | Known family grouping for separation, not same-CIK labels |
| `consumed_v3_query_endpoints.parquet`, `consumed_v3_candidate_endpoints.parquet` | Consulted exclusion columns; no prior source-error or model-score columns copied |
| `feasibility.json` | Score-blind counts and limitations |
| `exclusion_manifest.json` | Source/preparation hashes, input hashes and protected existing experiment/model hashes |

`nodes.csv` columns are `node_id`, `name`, `weak_cik_label`, `component_id`,
`source_family`, `source_url`, `source_url_basis`, `provenance_json`,
`publication_date`, `retrieved_at_utc`, `label_scope`.

Only `name` is suitable as a model input under the proposed name-only scope.
CIK labels, family IDs, CIK-bearing URLs, node hashes and provenance must not
be used as matching features or candidate-edge selection signals. Node IDs are
opaque identifiers. Any split must keep known family components together; any
graph must not merge distinct CIK truth classes merely because their family IDs
agree. The integrator's intended all-pairs scoring avoids dropping candidate
misses inside this selected node universe; it does not imply coverage of the
whole securities universe.

## Validation and preservation

Verified saved input hashes and all consulted source hashes. Verified all
**359 protected previous experiment/model artifacts** unchanged, all eligible
CIKs retained, excluded endpoints absent, unique `(CIK, literal name)` and node
IDs, and unavailable publication/retrieval clocks blank. Re-running preparation
refuses to overwrite the input directory.

An initial safe stop occurred because the integrator created `protocol.json`
concurrently. Preparation now permits that sole preexisting coordination file,
captures its hash and verifies it unchanged; existing input/scoring artifacts
still block preparation. Nothing was overwritten during those stops.

No canonical release, old model, consumed experiment or held-out reference was
modified. The next step belongs to the integrator: freeze a fixed scoring and
graph-policy protocol before any predictions, measure both false merges and
false splits, and describe weak-label or small-sample limits even if metrics
improve.
