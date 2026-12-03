# Design decisions

Each entry records the decision, why it was made, and what would reverse it.
Decisions are never deleted. A reversal is a new entry that points back to the old one.

---

## D1 — Primary decision check: two levels, empirical error rate is the primary metric
*16 Nov 2026 · Status: adopted; confirmed by M2 (normality). The operational check is
refined to paired contrasts by D10/D12; marginal t-intervals remain a secondary check.*

**Decision.**
- **Primary outcome:** the audited frequency of regret above δ, together with the
  fraction of decisions made and the compute cost (risk-coverage-cost). This matches
  the dossier's primary hypothesis.
- **Operational check ("checked at δ"):** simultaneous Student-t intervals on
  replicate means, Bonferroni-corrected over every context × option in the declared
  design. A choice is checked when its worst-case regret under these intervals is ≤ δ.
- **Distribution-free check:** the union-bound Hoeffding check stays in the code and
  is reported as "the price of a distribution-free guarantee". It shows how many seeds
  a guarantee would need.

**Why.** For outcomes in [0, 1], Hoeffding ignores the observed variance. With
12 contexts × 3 options and 20 seeds, its half-width is 0.58. Even 1,000 seeds give
0.10, and δ = 0.01 needs about 0.005. That check would therefore abstain on every
decision by construction, so it can't distinguish between methods. Between-seed SD is
about 0.01 at 500 people and expected to be smaller at 5,000, so t-intervals at 20
seeds are about ±0.003–0.008, narrow enough to resolve decisions. The t-interval error
rate is not assumed; it is measured on the independent audit.

**Reverse if** the M2 pilot shows clearly non-normal replicate means (Shapiro–Wilk
p < 0.01 at most pilot settings, or skew that a bootstrap check doesn't fix). Fallback:
percentile bootstrap intervals.

---

## D2 — A negative result is a valid outcome
*16 Nov 2026 · Status: adopted*

If decision-focused allocation does not beat the baselines, that is reported as the
finding, following the dossier's "minimum worthwhile paper". The comparison is fixed
before the audit (M3) so the result can't be tuned in either direction.

---

## D3 — Compute: local machine, parallel by sharding
*16 Nov 2026 · Status: adopted*

Runs execute on this Windows machine. The R runner takes `--shard i --of N`, so N
separate `Rscript` processes run in parallel without R's PSOCK clusters (which are
fragile on Windows). Runs resume: completed `run_id`s are skipped. Budget ceiling:
100 CPU-hours (dossier), re-estimated in M2.

---

## D4 — Seed plan: shared seeds across options, disjoint seeds across contexts and partitions
*16 Nov 2026 · Status: adopted*

`seed = partition_base + 1000 × context_index + rep`, with bases pilot = 1,000,000,
train = 2,000,000, tune = 3,000,000, audit = 4,000,000, adaptive = 5,000,000.

- **Within a context and replicate, all 3 net options use the same seed** (common
  random numbers). This reduces noise in comparisons between options, which is what
  decides the choice.
- **Different contexts and partitions never share a seed,** so audit data are
  independent of training data (dossier requirement).
- Pairing is recorded in the manifest. The covariance between options is inspected in
  M2, not assumed. The per-option checks in D1 don't rely on independence between
  options.

**Why.** The demonstration reused seeds 231001/231002 everywhere, which breaks the
dossier's independence requirement.

---

## D5 — Net scenario: 0.5 baseline in burn-in, option coverage in 3-yearly campaigns
*16 Nov 2026 · Status: adopted*

**Finding.** `set_bednets()` overwrites earlier calls (package source,
`vector_control_parameters.R` lines 96–97). In `imperial_experiments.R`, the
intended 0.5 baseline (line 68) was therefore discarded. Each option's coverage was
applied from day 1, and nets were distributed only twice (day 1 and day 731). With a
2-year insecticide half-life and 3-year retention, coverage decayed through most of the
5-year follow-up.

**Decision.** `coverage` means the **proportion of the population receiving a net at a
mass distribution** (the package's own definition). Scenarios:
- Burn-in: 0.5 baseline campaigns at day 1 (and every 3 years if the burn-in is longer).
- Follow-up: the option's coverage at campaigns on day `burn+1` and `burn+3·365+1`.

**Why.** Campaigns every 3 years are standard practice. The decision becomes "change
from the current programme to coverage *c*", and the option's effect lasts through
follow-up.

**Consequence.** The 18-run demonstration data used the old scenario. It stays in
`native_reference/` as archived evidence and is not mixed with research runs.

---

## D13a — AMENDMENT to D13, decided 3 Dec 2026 BEFORE any audit data existed: pre-declared fit-sensitivity rule for small designs
*3 Dec 2026 · Status: adopted as part of the `protocol-v2` draft (not yet tagged).
Decided by the project lead under the supervisor's delegation. Data seen: training and
tuning only. No audit run exists.*

**Finding (M4 gate, `results/m4_gate/likelihood_profile_12.csv`).** At 12 runs (EIR 5
and 50 only), the GP marginal likelihood has two near-equal optima. The gap is 0.21
log-likelihood units for seed reps 1,2 and 0.36 for reps 3,4. The better fit
(log ℓ_EIR ≈ 0.5) gives about 5% abstention at δ = 0.01 and tuning MAE 0.008–0.016. The
shorter EIR length-scale fit (log ℓ_EIR ≤ −1, a flat ridge to the bound) gives 24%
abstention, tuning MAE 0.08 and 15/126 wrong predicted choices. Neither fit accepted
a wrong tuning decision. From 18 runs on, the next optimum is ≥ 4.5 units worse, and the
gate found no ambiguity.

**Rule.**
- The primary analysis uses the maximum-likelihood fit from the fixed 9-start optimiser,
  **unchanged**.
- In addition, at every design and checkpoint, if a second local optimum lies within
  **2 log-likelihood units** of the best, the GP-arm and DF-vs-SF results are also
  reported under that fit, as a **pre-declared sensitivity analysis**.
- **No prior is added.**
- Optimiser end points count as the same optimum if their log-likelihoods agree within
  0.001 (a flat ridge) or their hyperparameters within 0.1 (max abs on the log scale). The
  second optimum is the best end point outside the best one's group. Its hyperparameters
  are the end point reached, with no extra optimisation.

**Reason.** It is transparent, it leaves the primary method unchanged, and it makes
fit sensitivity at small budgets part of the reported answer. A prior would change the
primary method after the gate had shown which fit it favours.

**Effect on conclusions.** None on the primary estimate. At small budgets (where *B\**
could be 12 runs), the sensitivity result shows whether the answer depends on the
optimum the optimiser reached. If the two disagree, that is reported. The primary
estimate still comes from the primary fit.

**Deviation disclosure** (as D13):

| Original plan | Change | Reason | Timing relative to data | Expected effect on conclusions |
|---|---|---|---|---|
| ML fit only, no sensitivity analysis for the fit | Same primary fit. A second optimum within 2 log-lik units is also reported for GP and DF-vs-SF results. | 12-run likelihood has two near-equal optima (M4 gate) | After training, tuning and the M4 gate. Before any audit data. | No change to primary estimates. Adds a pre-declared sensitivity analysis at small budgets. |

---

## D13 — DEVIATION, decided 3 Dec 2026 BEFORE any audit data existed: reframe to cost-to-decision (`protocol-v2` draft)
*3 Dec 2026 · Status: adopted as a draft. The supervisor delegated the decision to the
project lead. `protocol-v2` is tagged only after the M4 gate (PLAN.md) passes.
`protocol-v1` stays tagged and unchanged.*

**Audit data status.** None exists. On 3 Dec 2026 there was no `audit-*` run output in
`results/`, `runs/` or `%USERPROFILE%\malaria-runs`. The only audit rows anywhere are
the 720 planned rows in `manifests/research_p10000_b3285.csv`, whose seeds were fixed on
20 Nov (D11). Data seen before this decision: the M2 pilots and the 264 training and
tuning runs.

**Finding (pre-M4 probe).** This was a prototype GP built to PROTOCOL.md §5, with κ calibrated on
the tuning data. It was fitted to nested subsets of the training runs and evaluated on the
6 tuning EIRs × 21 primary λ = 126 tuning decisions. Regret is measured against the
4-seed tuning means.

| Training runs | Design | Abstain at δ = 0.01 | Tuning MAE | Tuning decisions with regret > 0.01 |
|---|---|---|---|---|
| 12 | EIR 5, 50 × 3 nets × 2 seeds | 24% | 0.079 | 15 / 126 |
| 18 | 3 EIRs × 3 nets × 2 seeds | 0% | 0.006 | 0 / 126 |
| 24 | | 0% | not recorded | 0 / 126 |
| 48 | | 0% | not recorded | 0 / 126 |
| 192 | full training set | 0% | not recorded | 0 / 126 |

At 192 runs the predictive contrast SD at the audit EIRs is about 0.001. Abstention is
0% at δ = 0.005, 0.01 and 0.02, on both λ grids. The decision problem **saturates at
about 18 runs**. Under protocol-v1, DF and SF both start from 192 runs, where nothing is
left unresolved. The DF score would be 0 at every candidate, and the primary endpoint
(ΔC at 255 runs) would be 0 − 0 by construction. The v1 primary test can't answer its
question, whatever the audit shows.

The probe code is not committed (it predates M4). The M4 gate requires the committed GP
code to reproduce this table using the space-filling rule only, before `protocol-v2` is
tagged.

**Decision.**

a) **The primary question becomes cost-to-decision.** For each arm, the primary quantity is the smallest
   expensive-run budget *B\** at which coverage ≥ 95% and audited risk ≤ 5% (δ = 0.01,
   z = 1.96, primary λ grid, primary audit classification). Arms:
   - **GP** on nested space-filling designs drawn from the training grid: 12, 18, 24,
     30, 36 and 48 runs (2, 3, 4, 5, 6 and 8 EIRs × 3 nets × 2 seeds). EIRs are added by
     greedy maximin in log EIR, with ties going to the lower index, which gives training
     indices 0, 15, then 7, 11, 3, 5, then 9 and 13. There are 6 repeats. Repeats 1 and 2
     use the existing seed pairs (1, 2) and (3, 4). Repeats 3–6 are new runs at training
     reps (5, 6) … (11, 12), 48 runs each.
   - **LI**, the piecewise-linear interpolator, on the same designs.
   - **DS**, the existing 255-run direct-sampling plan, with checkpoints at 72, 108,
     144, 180, 216 and 255 runs.

   The headline contrast is GP vs DS.

b) **DF vs SF becomes secondary.** Both methods start from the 12-run design and add 5
   adaptive blocks (15 runs) each, over 6 paired repeats. This is the only regime where the
   probe leaves anything unresolved. **Pre-stated prediction:** no meaningful difference.

c) **LI uncertainty.** Prediction at log EIR *x* between neighbouring design EIRs uses
   weights *w₁, w₂* (summing to 1) and seed counts *n₁, n₂*:
   *var(mean) = (w₁²/n₁ + w₂²/n₂)·s²* and *var(contrast) = (w₁²/n₁ + w₂²/n₂)·2s²(1 − ρ)*.
   The neighbours never share seeds (D4), so they have no covariance. Interpolation bias
   is not modelled. κ calibration on the tuning data catches it, with abstention on every
   decision if no κ passes.

d) **Noise inputs.** *s²* is pooled from each method's own data at each refit: the
   within-configuration sample variances, weighted by their degrees of freedom. *ρ* is
   fixed once, pooled over all option pairs in `results/pilot_burnin/` at population
   10,000 and burn-in 3285 (3 EIRs × 3 pairs × 10 seeds):
   *ρ = (mean within-cell covariance over the 9 cell-pairs) / (mean within-cell variance
   over the 9 cell-options)* = **0.652** (0.65168). For reference, the per-pair
   correlations range from 0.60 to 0.83, and their Fisher-z mean is 0.711. The lower,
   pooled-moment value is the one frozen, because it matches the noise model's common
   *s²*. It is also conservative, since it gives larger contrast variances. Tuning and
   audit data are never used for *s²* or *ρ*.

**Superseded framing.** The "easy λ values" framing of D13 discussed in the 1 Dec review
is superseded by this entry and was never adopted.

**Deviation disclosure** (format after Willroth & Atherton, 2024, *Best laid plans: A
guide to reporting preregistration deviations*, Advances in Methods and Practices in
Psychological Science):

| Original plan (`protocol-v1`) | Change (`protocol-v2`) | Reason | Timing relative to data | Expected effect on conclusions |
|---|---|---|---|---|
| Primary: ΔC = C_DF − C_SF at 255 runs, with risk non-inferiority | Primary: cost-to-decision *B\** per arm. Headline GP vs DS. | v1 contrast is 0 by construction at saturation | After training and tuning data and the probe. Before any audit data. | Answers a different question. No primary claim about DF superiority is possible. |
| GP arms use all 192 training runs + 63 adaptive runs | GP on nested SF designs of 12–48 runs, 6 repeats (2 from existing seeds, 4 new) | The informative range is below 48 runs | Same | Results describe small budgets. Designs are deterministic and fixed in advance. |
| DF vs SF: 21 blocks from 192 runs, single repeat | Secondary: 5 blocks from 12 runs, 6 paired repeats, prediction of no difference | Only regime with unresolved decisions | Same | Low power (6 repeats). Can't support a primary claim. |
| PV (prediction-variance) arm | Dropped | Indistinguishable from SF at saturation. Already scope cut 2 in PLAN.md. | Same | No prediction-variance comparison |
| LI uncertainty not specified | Formula in (c), with κ calibration | LI needs a variance to use the decision gate | Same | LI is judged by the same gate as the GP |
| *s²* "pooled", source unspecified. *ρ* pooled from same-seed pairs. | *s²* from each method's own data at each refit. *ρ* = 0.652 frozen from pilot_burnin. | 12-run designs can't estimate *ρ*. One fixed value is equal across arms and keeps tuning and audit data out. | Pilot seen 19 Nov. Value computed 3 Dec, before audit. | Conservative if true *ρ* is higher. If lower, κ calibration on tuning data catches it. |
| DS judged at 255 runs only | DS checkpoints at 72–255 runs | Needed for *B\*_DS* | Before audit | None on DS allocation |
| Repeat 2 if CPU ≤ 75 h | Removed | Repeats are now part of the design | Before audit | No replication of the DS phase |
| Compute ≈ 77 CPU-h | ≈ 86 CPU-h | 192 new nested-design runs + 180 DF/SF runs replace 189 adaptive runs | Before audit | Still within 100 CPU-h |

**Unchanged.** Simulator, domain, outcome, partitions and audit seeds. Also the λ grids,
δ (0.01, with 0.005 and 0.02 for sensitivity), z, the κ grid and rule, the decision gate,
and the audit design and classification, including the reserve.

**Reverse if** the M4 gate fails to reproduce the saturation table. Then this entry is
revisited before any tag, and still before any audit data exist.

---

## D12 — Protocol locked (`protocol-v1`)
*20 Nov 2026 · Status: adopted. Full text in [PROTOCOL.md](PROTOCOL.md), numbers in
`protocol.json`.*

Choices the dossier left open, and why:

| Choice | Reason |
|---|---|
| D10 adopted: paired-contrast t-check is primary for the audit and for direct sampling | Shared seeds (D4) exist to make option comparisons precise. Unpaired intervals count shared seed noise twice. Justified by design, not by the pilot numbers. |
| Adaptive unit = block of 3 runs (all options, one seed); 21 blocks = 63 runs | Keeps every option comparison paired. Fits the 64-run cap. |
| 31 candidate EIRs at k/30, disjoint from tune and audit EIRs | Audit EIRs stay true interpolation tests. Candidates include all training EIRs, so replicate blocks are possible. |
| Interpolator reuses the space-filling design | Isolates the model from the data. |
| Direct sampling spends the full 255 runs at the audit EIRs with its own seeds | Equal total budget. It is the "no emulator" ranking-and-selection comparator. |
| GP noise: pooled variance plus same-seed correlation between options | Per-configuration variance from 4 seeds is unstable. Correlation follows from D4. Same for all methods. |
| κ calibrated on tuning contrasts and means; failure → abstain on everything | Dossier: calibration failure triggers abstention. Tuning data, never audit data. |
| Primary endpoint: coverage gain at equal budget with risk non-inferiority (margin 0.02), paired bootstrap over 12 contexts | A single pre-declared test. It prevents winning by abstaining (dossier) or by accepting everything. |
| Primary λ grid as dossier (21 values, 0–1); fine 0–0.30 grid secondary | Training data show choices change only for λ ≤ 0.2. Disclosed. The primary grid is not altered after seeing data. |
| One primary repeat; repeat 2 only if CPU ≤ 75 h | Keeps within 100 CPU-h at the measured 172 s per run. The condition depends on compute only. |
| Audit reserve classification secondary | Keeps the confidence accounting of the primary classification intact. |

---

## D11 — Training and tuning runs start before the protocol is locked; audit runs after
*20 Nov 2026 · Status: adopted*

**Why.** The training and tuning design (16 + 6 EIR settings × 3 nets × 4 seeds = 264
runs at population 10,000, burn-in 3285) is fixed by `design.py` and its tests. Nothing
in M3 changes it. Running it now (~9 CPU-h, ~1.5–2 h on 6 shards) takes compute off the
critical path in M5.

**Safeguard.** Audit runs (720) are not generated until `protocol-v1` is tagged (M3), so
no audit result can influence the protocol, D10 or δ. The full research manifest and its
sha256 are committed now, so the audit seeds are fixed in advance and can't be chosen
after the fact. Training and tuning data may inform M3's GP settings. That's their
purpose, and it's stated here.

---

## D10 — Proposal for M3: regret check on paired contrasts
*19 Nov 2026 · Status: **adopted 20 Nov 2026 at M3** (D12), before any audit data existed.
Proposed **after** seeing the pilot, and labelled as such.*

The current check, `checked_regret`, combines each option's own interval
(worst case of the chosen option minus best case of the alternatives). This ignores that
options share seeds (D4), so it counts seed-to-seed noise twice. A check on the paired
difference (chosen − alternative, per seed) uses the noise that matters for the
decision. In the pilot, paired contrasts had 35–40% lower SD than unpaired ones. Both
checks will be implemented in M4. Which one is primary is fixed at M3, before any audit
data exist. The justification is the purpose of D4, not the pilot numbers.

---

## D9 — Burn-in lengths are whole 3-year campaign cycles; follow-up burn-in pilot
*19 Nov 2026 · Status: adopted*

**Finding.** Under D5, campaigns run every 1095 days from day 1. A 730-day burn-in puts
the last baseline campaign 730 days before follow-up. A 1460-day burn-in adds one on
day 1096, only 365 days before follow-up. The D8.1 comparison therefore mixed
equilibration with **fresher nets at follow-up start**. Its result (1460 − 730 ≈ −0.015,
consistent at every population) can't be read as a pure burn-in effect.

**Decision.**
- Research burn-ins must be multiples of 1095 days. Then baseline campaigns run on an
  unbroken 3-year cadence straight into the option campaign at `burn+1`, and the net
  history at follow-up start is identical across burn-in lengths. `design.py` enforces this.
- Follow-up pilot at population 10,000 (D8.2's choice): burn-in 2190 vs 3285 days
  (6 vs 9 years), 3 EIR × 3 nets × 10 reps = 180 runs, same seeds as the pilot. D8.1's
  rule applies unchanged: 2190 is adequate if every paired-difference CI lies within
  ±0.005. Otherwise use 3285.

**Status of D8 outcomes.** Population 10,000 stands (D8.2 fallback: no population
reached the ±0.0025 target within budget). The D8.1 burn-in outcome (1460) is
superseded by this follow-up.

**Outcome (19 Nov 2026): burn-in locked at 3285 days.** All 180 runs finished (6 shards,
exit code 0, 1.4 h wall). Every paired difference (3285 − 2190) was small, between
−0.0011 and +0.0019, and 7 of 9 CIs lay inside ±0.005. Two CIs at EIR 50 crossed it
(upper ends 0.0063 at net 0.3 and 0.7), so the rule as written selects 3285. The failure
comes from imprecision with 10 seeds, not from a detected bias. 3285 costs about 55
CPU-hours for the full study, inside the 100-hour budget. Normality: 0 of 9 cells with
p < 0.01 (min p = 0.15), so D1 stands. Details: `results/pilot_burnin/`.

---

## D8 — Pilot decision rules (written before the pilot results were analysed)
*19 Nov 2026 · Status: adopted. The 540 pilot runs finished on 18 Nov; their
summaries had not been opened when these rules were written.*

δ = 0.01 throughout.

1. **Burn-in.** 730 days is adequate if, at the chosen population and for every
   EIR × net cell, the 95% CI of the paired difference (1460 − 730 days, same seeds)
   lies inside ±δ/2 = ±0.005. Otherwise use 1460 days.
2. **Population.** Choose the smallest population that meets both conditions:
   (a) the projected full research study fits in 100 CPU-hours, with the chosen
   burn-in and the runtime model refitted from pilot timings; and (b) the audit
   t-interval half-width is ≤ δ/4 = 0.0025. That half-width uses 20 seeds,
   Bonferroni over 12 × 3 = 36 cells and the largest pilot SD at that population.
   If no population meets (b), take the largest within budget and record that more
   abstention is expected.
3. **Normality (confirms D1).** D1 stands unless Shapiro–Wilk p < 0.01 in more than half
   of the cells at the chosen population. With 10 replicates this test has low power, so
   the M6 audit (20 seeds) rechecks it.
4. **Curvature (reported, no decision).** Second difference p(0.3) − 2p(0.5) + p(0.7) at
   each EIR, compared with its standard error. If |curvature| < 2 SE at every EIR,
   the response is "near-linear in coverage" and the risk that adaptation won't help is
   flagged.
5. **Common random numbers (reported).** Correlation between options sharing a seed,
   and how much it reduces the SD of option contrasts.

---

## D7 — Run outputs live outside OneDrive
*16 Nov 2026 · Status: adopted*

The repository sits in a OneDrive folder. OneDrive would sync every daily file as it is
written and can lock files mid-write. Run outputs therefore go to
`%USERPROFILE%\malaria-runs\<name>`. Only the run summaries are copied into the repo
(`results/pilot/`) for analysis and version control. Refines D6.

---

## D6 — Storage: summaries in git, daily outputs compressed outside git
*16 Nov 2026 · Status: adopted*

Daily outputs (~1.1 MB each, ~1 GB for the full study) are written as `.csv.gz` to
`runs/` (git-ignored) and archived to Zenodo at M9. The run summary, manifest,
parameter archive and version record are small and go in git.
