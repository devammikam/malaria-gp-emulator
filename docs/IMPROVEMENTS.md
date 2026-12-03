# Improvements log

Every code change is listed here **before** it is written, with its reason and the
milestone it serves. Status: 📝 planned · 🟨 in progress · ✅ done · ❌ dropped.

---

## M1 — Model identity and design (Week 1)

| ID | Improvement | Why | Status |
|---|---|---|---|
| I1 | **`design.py`**: generates a scenario manifest (`run_id, partition, context, eir, net, rep, seed, population, burn_days, horizon_days`) for the pilot, train, tune and audit partitions | One archived, deterministic source of truth for every run. Fixes seed reuse (D4). | ✅ |
| I2 | **`tests/test_design.py`**: seeds disjoint across partitions and contexts, shared across options, identical on regeneration. Training and audit EIRs don't overlap. EIR inside 5–50. | Catches design mistakes before CPU-hours are spent | ✅ 9/9 pass |
| I3 | **`native_runner.R`** + **`R/scenario.R`**: reads the manifest. Fixed net scenario (D5). `--shard/--of` parallelism and resume (D3). Gzipped daily output (D6). One parameter archive per scenario. Records CPU and elapsed time. Checks the prevalence denominator is positive. | Research-grade runner. `imperial_experiments.R` stays unchanged as provenance for the demonstration data. | ✅ smoke run + resume verified |
| I4 | **Version record**: the runner writes `version_record_shardNN.json` (R version, malariasimulation version and source SHA, git commit and dirty flag, manifest hash) plus `sessionInfo` | Dossier: "preserve package versions, source revision… seed lists" | ✅ manifest hash matches Python's |
| I5 | **Reproducibility test**: `tests/test_reproducible.R` runs one small scenario twice with the same seed and checks identical output, then once with a different seed and checks it differs. Also checks the D5 net schedule reaches the parameter object. | Confirms `set.seed` fully controls the C++ RNG (`model.R:114`) | ✅ 9/9 pass |
| I6 | **`docs/SCHEMA.md`**: column definitions for the manifest and run summary, including the exact prevalence numerator and denominator | Dossier outcome contract (A1) | ✅ |
| I7 | `.gitignore` adds `runs/` | D6 | ✅ |

| I8 | **`.gitattributes`**: store `manifests/` byte-for-byte (`-text`) and use LF endings for code | With Windows `autocrlf`, a checkout could rewrite `pilot.csv` with CRLF endings, so its sha256 would stop matching `pilot.json` and the version records | ✅ |
| I9 | **Repo-local git sign-in**: this repo fetches the `devammikam` token from the GitHub CLI when pushing (`gh auth token -u devammikam`). The global active account (`Ammikam`) is unchanged. | Pushes failed after the CLI's active account changed to a different GitHub user | ✅ |



## M2 — Pilot (Week 2)

| ID | Improvement | Why | Status |
|---|---|---|---|
| I10 | **`scripts/run_pilot.ps1`**: starts 6 `native_runner.R` shards in parallel with one log each, keeps Windows awake until all finish (`SetThreadExecutionState`), and writes `DONE.txt` with each shard's exit code. Outputs go to `%USERPROFILE%\malaria-runs\pilot` (D7). | One command for long batches. A sleeping laptop would pause the runs. | ✅ tested: 2 runs on 2 shards, exit codes 0, run 1 reproduced exactly |
| I12 | **`pilot_analysis.py`**: combines the shard summaries into `results/pilot/pilot_summary.csv`, applies the D8 rules, and writes `results/pilot/pilot_report.json` and `pilot_figure.png` (SD vs population, burn-in differences, coverage curves) | Makes the M2 decisions reproducible and traceable to data. `.gitignore` now keeps `results/pilot*/`. | ✅ |
| I13 | **`design.py pilot-burnin`**: follow-up manifest (population 10,000, burn-in 2190 vs 3285, same seeds as the pilot). `research_manifest` rejects burn-ins that aren't multiples of 1095 (D9). Tests for both. | D9 | ✅ 11 tests pass |
| I14 | **`pilot_analysis.py`**: works for any pilot folder (`--runs`, `--out`), reads wall time from `DONE.txt`, and reports mean as well as max SD per population | Same rules applied to the follow-up. Max-of-9 SD with 10 seeds is noisy. | ✅ |
| I15 | **Lock burn-in 3285 days**: `design.py` research default `--burn 3285`. Follow-up results committed in `results/pilot_burnin/`. | D9 outcome | ✅ |
| I16 | **`design.py research --partitions train,tune`**: writes a subset manifest from the same rows and seeds as the full research manifest. The full manifest is written too, so its hash fixes the whole plan. Test: subset rows are identical to the matching full-manifest rows. | D11: start training and tuning runs early | ✅ 12 tests pass |
| I17 | **Training and tuning summaries in git**: the combined run summary goes to `results/research_train_tune/summary.csv`, with the batch record. `.gitignore` keeps `results/research*/`. Daily outputs stay outside git (D6). | D6, D11 | ✅ |
| I11 | **Scheduled task** `malaria-pilot`: runs `run_pilot.ps1` once on Tue 17 Nov 2026 at 21:00 (wakes the PC, allowed on battery, starts late if missed, 14 h limit) | The user chose this start time | ✅ registered, next run 17 Nov 21:00 |

## M3 — Locked protocol (Week 3)

| ID | Improvement | Why | Status |
|---|---|---|---|
| I18 | **`docs/PROTOCOL.md`**: the locked study protocol and pre-registration note (estimand, λ grids, δ, methods, frozen allocation rules, decision gate, audit classification, primary and secondary endpoints, compute plan, deviation policy) | M3 gate. Written before any audit run exists (D11). | ✅ |
| I19 | **`protocol.json`**: every frozen number in machine-readable form, so M4 code reads it rather than re-typing constants | One source of truth. A changed constant shows up as a diff against the tag. | ✅ |
| I20 | **`tests/test_protocol.py`**: protocol.json agrees with `design.py` (EIRs, nets, seed bases). Candidate EIRs are disjoint from tune and audit EIRs and include every training EIR. Seed bases are disjoint. Block arithmetic stays within 64 runs. The compute plan stays under 100 CPU-h. | Catches inconsistencies between the protocol and the code before M4 builds on it. `design.py` gains the `direct` seed base. | ✅ 19 tests pass |

## M3b — protocol-v2 (D13 deviation, documents only)

Decided 3 Dec 2026, before any audit run existed (checked: no `audit-*` output in
`results/`, `runs/` or `%USERPROFILE%\malaria-runs`, only the 720 planned manifest rows).
No simulator runs, no tags, no pushes. `protocol-v1` stays as it is. `protocol-v2` is
tagged only after the M4 gate passes.

| ID | Improvement | Why | Status |
|---|---|---|---|
| I21 | **`docs/DECISIONS.md`**: D13 above D12, labelled as a deviation. Includes the saturation table, decisions (a)–(d), the frozen ρ value and a deviation disclosure table (Willroth & Atherton 2024). Supersedes the "easy λ values" framing from the 1 Dec review. | A pre-M4 probe on training and tuning data showed the decision problem saturates at about 18 runs, so DF vs SF at 255 runs would tie by construction | ✅ |
| I22 | **`docs/PROTOCOL.md` → protocol-v2 draft**: new §0 (changes from v1), and revised §1, §4, §5 noise, §8, §10 (about 86 CPU-h) and §12 | D13 | ✅ |
| I23 | **`protocol.json`**: version `protocol-v2`, nested designs, new repeats, DF-vs-SF secondary block, LI variance, frozen ρ = 0.652 with its source and definition, cost-to-decision endpoint, new compute plan. Repeat-2 rule and PV arm removed. | One machine-readable source for the M4 code | ✅ |
| I24 | **`docs/PLAN.md`**: M3 notes that protocol-v2 is pending the M4 gate. M4 and M5 deliverables updated. M4 gate: reproduce the saturation table using the space-filling rule only. | D13 | ✅ |
| I25 | **`tests/test_protocol.py`**: tests for the v2 fields. Nested designs follow greedy maximin on the exact log grid. New repeat seeds don't collide with existing ones. ρ recomputes from `results/pilot_burnin/pilot_summary.csv`. Budget arithmetic for DF vs SF and DS checkpoints. Compute plan about 86 CPU-h and ≤ 100. | Keeps the protocol and the data consistent | ✅ 23 tests pass |

## M4 — Working prototype (Week 4, started early on 3 Dec)

These items are training and tuning data only. No simulator runs, no tags, no pushes.

| ID | Improvement | Why | Status |
|---|---|---|---|
| I26 | **`gp.py`**: Matérn 5/2 ARD GP on (log EIR, net), scaled to the fixed domain, with a constant mean estimated by GLS (its uncertainty is included in the posterior). ML-II by L-BFGS-B within the protocol.json bounds, from 9 fixed starting points, keeping the best. Noise: var *s²/n*, and covariance *ρs²/√(nᵢnⱼ)* between options at one EIR, with ρ frozen from protocol.json and *s²* pooled (df-weighted) from the data passed in. `joint(eir)` gives the 3 options' posterior mean and full covariance. `calibrate_kappa` follows the protocol rule, with tuning noise in the predictive variance. | PROTOCOL.md §5. Every constant is read from protocol.json. | ✅ |
| I27 | **`decision_audit.py`** (gate only): objective, screening envelope (§6) for the predicted choice or a forced one, accept/abstain per (EIR, λ). Out-of-domain EIRs and a failed κ calibration (κ = None) abstain. | PROTOCOL.md §6 | ✅ |
| I28 | **`tests/test_gp.py`**: a clear choice is accepted, a wrong choice (regret > δ) is not, EIR 2, 4.9, 51 and 100 abstain, the posterior reproduces training means when noise is tiny, and the kernel/κ basics | M4 gate tests (PLAN.md) | ✅ 17 tests (40 in all) pass |
| I29 | **`scripts/saturation_check.py`** → `results/m4_gate/saturation_table.csv`: nested SF designs (12/18/24/48 runs with seed pair 1,2; 12/18 with pair 3,4; all 192 runs). Reports κ, % abstain on the 252 audit-EIR decisions at δ 0.005/0.01/0.02, tuning MAE, and wrong tuning decisions out of 126 (all predicted choices, and those also accepted by the gate). Also writes `likelihood_profile_12.csv`: the 12-run marginal likelihood profiled over the EIR length scale, plus the fit on the short-length-scale plateau (log ℓ_EIR = −3). This explains the gap to the prototype. `.gitignore` keeps `results/m4_gate/`. No DF vs SF. | M4 gate before tagging protocol-v2 (D13) | ✅ gate **passed** (see below) |
| I30 | **D13a documents** (DECISIONS.md D13a above D13, PROTOCOL.md §0/§5/§8, protocol.json `emulator.fit_sensitivity`) | Supervisor-delegated decision: pre-declared fit-sensitivity rule for small designs instead of a prior | ✅ |
| I31 | **`gp.py`**: the multi-start fit keeps every optimiser end point and groups them into distinct local optima. End points are the same optimum if \|Δ log-lik\| ≤ 0.001 (a flat ridge) or max \|Δθ\| ≤ 0.1. `model.optima` lists them best first, with log-likelihoods. `model.second_optimum()` returns the next optimum and its gap. `model.sensitivity_fit()` returns a copy of the model at that optimum if the gap is ≤ `loglik_gap` (protocol.json), otherwise None. The primary fit is unchanged. Tests: the real 12-run designs (both seed pairs) report two optima within 2 units, and the 48-run design doesn't. | D13a | ✅ 44 tests pass. Gate files reproduce byte for byte. |

**M4 gate result (3 Dec 2026): passed.** The gate requires decisions unresolved or wrong at 12 runs, and 0% abstention with 0 wrong decisions from 18 runs on. `python scripts/saturation_check.py` gives these results (κ = 1 in every row):

| Runs | Seed reps | Abstain % (δ 0.005 / 0.01 / 0.02) | Tuning MAE | Wrong / 126 (also accepted) | Prototype (D13) |
|---|---|---|---|---|---|
| 12 | 1,2 | 7.1 / 5.2 / 1.6 | 0.0159 | 0 (0) | 24% abstain, MAE 0.079, 15 wrong |
| 18 | 1,2 | 0 / 0 / 0 | 0.0055 | 0 (0) | 0%, 0.006, 0 |
| 24 | 1,2 | 0 / 0 / 0 | 0.0043 | 0 (0) | 0%, 0.0024, 0 |
| 48 | 1,2 | 0 / 0 / 0 | 0.0014 | 0 (0) | 0%, 0.0031, 0 |
| 12 | 3,4 | 6.0 / 4.4 / 0.4 | 0.0082 | 0 (0) | — |
| 18 | 3,4 | 0 / 0 / 0 | 0.0028 | 0 (0) | — |
| 192 | 1–4 | 0 / 0 / 0 | 0.0019 | 0 (0) | 0%, 0.0019, 0 |

From 18 runs on, every row matches the pattern. At 12 runs, some decisions are unresolved (4–5% at δ 0.01), which also matches. But the 12-run row is much milder than the prototype's, and `likelihood_profile_12.csv` shows why. With only EIR 5 and 50, the marginal likelihood is almost flat in the EIR length scale. A short-length-scale plateau (log ℓ_EIR ≤ −1) is only 0.21 (reps 1,2) and 0.36 (reps 3,4) worse in −log-likelihood than the optimum (log ℓ_EIR ≈ 0.5). The multi-start fit finds the optimum. On the plateau the committed code reproduces the prototype exactly: 24.2% abstention, MAE 0.080 and 0.083, 15/126 wrong. **The gate accepted none of those 15 wrong decisions.** The 12-run GP is therefore poorly identified: what it predicts depends on which of two nearly equal likelihood optima the optimiser reaches. This matters for the 12-run start of DF vs SF and for *B\** at 12 runs. It is reported, and no protocol rule changes. The ρ difference (0.652 frozen vs 0.72 in the prototype) has a negligible effect (12-run MAE 0.0158 at ρ = 0.72).

**Design details settled while writing M1 code**
- EIR partitions are interleaved on the log scale: train = 16 points at fractions i/15
  (including 5 and 50, so the audit never extrapolates), tune = 6 at (2j+1)/12, audit =
  12 at (2k+1)/24. These fractions can never coincide, so the sets are disjoint.
- Pilot = EIR {5, 15.8, 50} × 3 nets × population {500, 5000, 10000} × burn-in
  {730, 1460} × 10 replicates = 540 runs. Population and burn-in variants reuse seeds,
  so their effects are compared on paired runs.
- `design.py` estimates CPU-hours from the demonstration's runtime (8.1 s per run at 500
  people over 2,555 days), assuming cost scales with people × days. M2 checks this.

## M1 verification results (16 Nov 2026)
- `pytest tests`: 9 passed. `Rscript tests/test_reproducible.R`: 9 passed.
- `manifests/pilot.csv`: 540 runs, sha256 `a6cdd594…ad34b3`, committed.
- Smoke run (`pilot-c00-n0.3-p500-b730-r01`): prevalence 0.168, rerun correctly skipped.
  Under the old scenario the comparable demonstration value was 0.205. The difference
  fits D5: the 0.5 baseline and repeated campaigns keep more nets in use.
- **Runtime:** the smoke run took 14.0 s, where the demonstration averaged 8.1 s.
  `design.py`'s estimate (14.4 CPU-h for the pilot) is probably about 1.7× too low, so
  plan for about 25 CPU-h. The machine has 8 logical cores, so the pilot takes about
  4–5 h on 6 shards. M2 will refit the runtime model from pilot timings.
