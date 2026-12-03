# Study protocol (`protocol-v2`, draft)

*Draft of 3 December 2026, written before any audit run existed. It replaces
`protocol-v1` (locked 20 November 2026, tag `protocol-v1`, unchanged) through the
deviation D13. It is tagged `protocol-v2` only after the M4 gate passes (PLAN.md). Frozen numbers
are in [`protocol.json`](../protocol.json). Reasons for each choice are in
[DECISIONS.md](DECISIONS.md) (D1–D13). Source protocol: the research dossier
"When can a fast malaria simulator preserve an intervention decision?"*

## 0. Changes from protocol-v1

All changes come from **D13** (a deviation decided 3 Dec 2026, before any audit data
existed) and its amendment **D13a** (same day, also before any audit data). A pre-M4 probe on training and tuning data showed the decision problem
saturates at about 18 runs, so the v1 primary contrast (DF vs SF at 255 runs) would be
0 by construction.

| Section | protocol-v1 | protocol-v2 |
|---|---|---|
| §1 Question | Does decision-focused allocation buy more reliable decisions per run than space-filling? | How many expensive runs does an emulator need before its accepted decisions survive the audit, compared with direct sampling? |
| §4 Methods | DF, SF, PV, LI and DS at 255 runs each | GP and LI on nested SF designs (12–48 runs, 6 repeats), DS with checkpoints. DF vs SF secondary, from 12 runs. PV dropped. |
| §5 Noise | *s²* and *ρ* pooled, source unspecified. LI variance unspecified. | *s²* from each method's own data. *ρ* = 0.652 frozen from pilot_burnin. LI variance formula. |
| §8 Endpoints | ΔC (DF − SF) with risk non-inferiority | Cost-to-decision *B\** per arm. Headline GP vs DS. |
| §10 Compute | ≈ 77 CPU-h plus a conditional repeat 2 | ≈ 86 CPU-h. Repeat 2 removed. |
| §12 Contribution | Controlled comparison of allocation rules | Audited cost-to-decision, and when adaptive allocation can't help |
| §5, §8 Fit sensitivity (D13a) | ML fit only | Same primary ML fit. A second local optimum within 2 log-lik units is also reported (pre-declared sensitivity analysis, no prior). |

Unchanged: §2, §3, §6 and §7 (except that the screening envelope now names the v2 arms). §9 counts runs per arm and budget. §11 also covers the `protocol-v2` tag. Also unchanged: δ, the λ grids, z, the
κ rule, the audit design and the audit seeds.

## Pre-registration note

This document fixes the estimand, methods, decision gate, audit classification and
endpoints **before** the 720 audit runs are generated (D11). The following already
existed when it was written:

- the M2 pilots (`results/pilot/`, `results/pilot_burnin/`)
- the 264 training and tuning runs (`results/research_train_tune/`)
- the full research manifest, whose sha256 (`c1c9e82e…d7e9a`) fixes the audit seeds

Under v1, training and tuning data informed exactly two choices: the secondary fine λ
grid (§3) and the noise model (§5). For v2 they also informed D13 through the pre-M4
saturation probe. The pilot_burnin data fixed *ρ* (§5). All three uses are disclosed.
Audit data will not be analysed until the M4 code and the M5 runs are complete and
committed. Any later change is a **deviation** (§11).

## 1. Question and hypothesis

**Primary question (cost-to-decision):** how many expensive simulator runs does a GP
emulator need before the decisions it accepts reach 95% coverage with audited risk of at
most 5%? How does that compare with deciding by direct simulation at the decision
contexts (DS)?

**Primary hypothesis:** the GP reaches the criterion at a smaller budget than DS,
*B\*_GP < B\*_DS* (§8). **Pre-stated predictions** from the tuning-data probe (D13):
*B\*_GP* = 18 runs, and *B\*_DS* ≥ 72 runs. DS can't accept anything before it has 2
seeds at every audit configuration, so part of the cost gap is structural. The
substantive test is therefore whether the GP's accepted decisions have audited risk
≤ 5% at that small budget. The audit can refute that, and a negative result is reported
as the finding (D2).

**Secondary question:** does decision-focused allocation (DF) beat space-filling (SF)
in the one regime where decisions are still unresolved (12 → 27 runs)? Pre-stated
prediction: no meaningful difference (§8).

All results are conditional on malariasimulation 3.0.0, the declared domain and an
illustrative decision rule. Nothing here estimates policy for a real country.

## 2. Simulator, domain and outcome

| Item | Locked value |
|---|---|
| Simulator | malariasimulation 3.0.0, source SHA `5f63ccd6…`, R 4.6.1 |
| Population, burn-in, follow-up | 10,000 people; 3285 days (9 years, D9); 1825 days (5 years) |
| Context | Baseline EIR 5–50 infectious bites per person-year, log scale |
| Options | Net campaign coverage 0.3, 0.5, 0.7 (scenario D5); treatment 0.45 |
| Outcome *m(x, a)* | `mean_lm_prevalence_2to10`: person-day-weighted microscopy prevalence, ages 2–10, over follow-up ([SCHEMA.md](SCHEMA.md)) |
| Training | 16 EIRs at log fractions i/15 (including 5 and 50) × 3 options × 4 seeds = 192 runs |
| Tuning | 6 EIRs at (2j+1)/12 × 3 × 4 = 72 runs. Used only for uncertainty calibration (§5). |
| Audit | 12 EIRs at (2k+1)/24 × 3 × 20 = 720 runs, fresh seeds |
| Adaptive candidates | 31 EIRs at k/30. These include every training EIR and never coincide with a tuning or audit EIR. |

Every audit EIR lies strictly inside the training range, so no audit decision is an
extrapolation.

## 3. Decision estimand

For context *x*, effort weight λ and option *a* with coverage *cₐ*:

- objective *J(x, a; λ) = m(x, a) + λ·cₐ*
- regret of a choice â: *R = J(x, â; λ) − min_b J(x, b; λ)*
- tolerance set: *A_δ = {a : J(x, a; λ) ≤ min_b J(x, b; λ) + δ}*

λ is an illustrative trade-off weight. It is not a price or a willingness-to-pay value.

| Item | Locked value |
|---|---|
| Primary λ grid | 21 values, 0, 0.05, …, 1 (dossier). That gives 12 × 21 = 252 audit decisions. |
| Secondary λ grid | 31 values, 0, 0.01, …, 0.30 |
| δ | **0.01** primary; 0.005 and 0.02 sensitivity. Never changed after seeing results. |
| Contested subset (secondary) | Decisions where the reference gap between the best and second-best option is < 0.05 |

*Disclosure:* on training data the preferred option changes only for λ ≤ 0.2. The
fine grid was added so the boundary region is resolved, and it is labelled secondary
because it was chosen after seeing training data.

## 4. Methods compared

A **block** is 3 runs, one per option, sharing one seed, at one EIR, so every option
comparison is paired (D4).

### 4.1 Primary arms (cost-to-decision)

| Arm | Data | Model | Budget ladder (runs) |
|---|---|---|---|
| **GP** | Nested space-filling designs from the training grid, 2 seeds per configuration | GP (§5) | 12, 18, 24, 30, 36, 48 |
| **LI**: linear interpolator | The same designs as GP | Piecewise linear in log EIR, per option, variance per §5 | 12, 18, 24, 30, 36, 48 |
| **DS**: direct sampling | New runs at the 12 audit EIRs with their own seeds (`direct` base) | None | 72, 108, 144, 180, 216, 255 |

**Nested designs.** EIRs are chosen from the 16 training EIRs (index *i* = 0…15, log
fraction *i*/15) by greedy maximin in log EIR on the exact grid, starting from {0, 15}. Ties go to the
lower index. The order is 0, 15, 7, 11, 3, 5, 9, 13, so the designs are:

| Runs | EIRs | Training indices |
|---|---|---|
| 12 | 2 | 0, 15 |
| 18 | 3 | + 7 |
| 24 | 4 | + 11 |
| 30 | 5 | + 3 |
| 36 | 6 | + 5 |
| 48 | 8 | + 9, 13 |

Each design has 3 options × 2 seeds per EIR. **Repeats:** there are 6, and repeat *r*
uses training reps (2r − 1, 2r). Repeats 1–2 reuse the existing training runs (reps 1–4,
no new cost). Repeats 3–6 are new runs in the `train` partition at reps 5–12, using the
48-run design (the smaller designs are its subsets), for 4 × 48 = 192 runs. Seeds follow
the D4 rule, `2,000,000 + 1000·i + rep`, so they never collide with an existing seed.

**DS** is unchanged from v1. It starts with 2 seeds per configuration (72 runs), then
adds 61 blocks, each to the audit context with the most unresolved decisions (§6). Ties
go to the fewest seeds, then the lowest index. Checkpoints come after 0, 12, 24, 36, 48
and 61 blocks.

### 4.2 Secondary arms: DF vs SF

Both start from the 12-run design of a repeat (EIR 5 and 50, that repeat's seed pair).
Each adds 5 adaptive blocks (15 runs) at the 31 candidate EIRs (§2), one block per round,
and the model is refitted after every block. Checkpoints come after 0–5 blocks, at 12,
15, 18, 21, 24 and 27 runs. There are 6 paired repeats, so DF and SF in repeat *r*
share the starting design. Adaptive seeds follow the `adaptive` base. Within a repeat,
two methods that place a block at the same candidate use the same seed (common random
numbers).

| Method | How blocks are allocated |
|---|---|
| **DF**: decision-focused GP | Highest unresolved-decision score. Every 4th block (block 4) follows the SF rule instead. |
| **SF**: space-filling GP | Maximin: the candidate furthest in log EIR from any sampled EIR. Once every candidate is sampled, the candidate with the fewest blocks, then maximin. |

**Unresolved-decision score (DF).** At candidate *x*, for each λ on the primary grid,
take the predicted best option â. The decision is unresolved if its screening envelope
(§6) exceeds δ. The score is the fraction of the 21 λ values that are unresolved. Ties
go to the larger mean posterior SD, then the lower candidate index.

The **PV** (prediction-variance) arm of v1 is dropped (D13).

Rules are deterministic given data. No design, acquisition or allocation setting is
tuned on audit data.

## 5. Emulator

- GP on inputs (log EIR, net coverage), standardised to the declared domain (log EIR
  in [log 5, log 50], net in [0.3, 0.7]). In v1 they were standardised by the training
  design. The change keeps the scale identical across design sizes (D13). Matérn 5/2
  with ARD and a constant mean. Hyperparameters by maximum marginal likelihood
  (L-BFGS-B; log-length bounds [−3, 3], log-amplitude [−5, 1]), from 9 fixed starting points, keeping the best.
  **Fit sensitivity (D13a):** if a second local optimum lies within 2 log-likelihood units of
  the best, results are also reported under it (§8, secondary 13). The primary fit is unchanged and no prior is added.
- **Observation noise (revised, D13d):** a configuration mean based on *n* seeds has
  variance *s²/n*. Means at the same EIR share seeds (D4), so their errors have
  covariance *ρs²/n*.
  - *s²* is pooled from **each method's own data at each refit**: the
    within-configuration sample variances, weighted by their degrees of freedom.
  - *ρ* is **fixed at 0.652**. It is pooled over all option pairs in
    `results/pilot_burnin/` at population 10,000 and burn-in 3285 (3 EIRs × 3 pairs ×
    10 seeds), as the mean within-cell covariance divided by the mean within-cell
    variance.
  - Tuning and audit data are never used for *s²* or *ρ*. *Disclosure:* the pilots
    showed similar SDs across settings and same-seed correlations of 0.53–0.83. This
    choice uses that, and it is the same for every method.
- **LI variance (D13c):** at log EIR *x* between neighbouring design EIRs, with
  interpolation weights *w₁ + w₂ = 1* and seed counts *n₁, n₂*,
  *var(mean) = (w₁²/n₁ + w₂²/n₂)·s²* and
  *var(contrast) = (w₁²/n₁ + w₂²/n₂)·2s²(1 − ρ)*. Neighbouring EIRs never share seeds,
  so they have no covariance. Interpolation bias is not modelled. The κ calibration
  below catches it.
- **Calibration on tuning data:** a single multiplier κ on the predictive SD. κ is the
  smallest value in {1, 1.5, 2, 3, 5} for which at least 16 of the 18 tuning means
  **and** at least 16 of the 18 tuning contrasts (option pairs at one EIR) fall inside
  their 95% predictive intervals. It is recomputed at every checkpoint and every design
  size, for every method that has a model, including LI. If no κ passes, the method
  **abstains on every decision** at that checkpoint (dossier: failed calibration
  triggers abstention).

## 6. Decision gate

For each method, audit context and λ, the output is one of three things: a
**provisional choice** â (accepted), the predicted tolerance set, or **abstain**.

- **Screening envelope (GP, LI, DF, SF):**
  *max_b [ μ̂(â) − μ̂(b) + λ(c_â − c_b) + z·κ·sd(m̂(â) − m̂(b)) ]*, using the joint
  posterior of the contrast. Accept if it is ≤ δ, otherwise abstain. The operating
  point is z = 1.96. The risk-coverage curve uses z ∈ {0, 0.5, 1, 1.5, 1.96, 2.5, 3}.
  z = 0 accepts every decision.
- **Native check (DS):** paired-contrast t-intervals (D10). For each option pair at a
  context, the per-seed differences give a two-sided Student-t interval, Bonferroni
  over 12 contexts × 3 pairs at α = 0.05. Accept â if
  *max_b [ U(â − b) + λ(c_â − c_b) ] ≤ δ*. The nominal α ignores DS's sequential
  allocation. That is stated as a limitation, and the audit measures the actual error.
- **Out of domain:** any context outside log EIR ∈ [log 5, log 50] abstains
  automatically. This is tested in code (EIR 2, 4.9, 51, 100). No runs are needed.

GP-based acceptances are "provisional" (emulator-based). Only a native check may be
labelled "checked at δ" (dossier eq. 8).

## 7. Audit classification

The reference is the 20-seed audit. Regret of â is *max_b D_b* with
*D_b = m(â) − m(b) + λ(c_â − c_b)*. Each *m(â) − m(b)* gets a paired-contrast
t-interval (df 19, Bonferroni over 12 × 3 pairs, two-sided α = 0.05), which bounds
regret within [*R_L*, *R_U*].

| Class | Rule |
|---|---|
| Clearly within tolerance | *R_U* ≤ δ |
| Clearly outside tolerance | *R_L* > δ |
| Unresolved | otherwise |

Secondary classifications: marginal t-intervals per option (the original D1 check)
and the Hoeffding union bound, reported as the cost of a distribution-free guarantee.

**Audit reserve.** If decisions are unresolved, add 20 seeds at up to 3 audit contexts
with the most unresolved primary decisions (≤ 180 runs, with their own audit seeds
21–40). The stage-1 classification above stays primary. The 40-seed classification is
secondary, so the confidence accounting is not reopened.

## 8. Endpoints

All endpoints use the primary audit classification (§7) on the 252 primary decisions
(12 audit contexts × 21 λ), with δ = 0.01 and z = 1.96 unless stated.

- **Coverage** *C*: the fraction of decisions accepted
- **Risk** *ε*: (clearly outside) / (accepted). If nothing is accepted, the criterion
  is not met.
- **Criterion:** *C ≥ 0.95* **and** *ε ≤ 0.05*

**Primary: cost-to-decision *B\**.** For each primary arm (GP, LI, DS), *B\** is the
smallest budget on the arm's ladder (§4.1) at which the criterion is met **and stays
met at every larger budget on the ladder**. For GP and LI, *C* and *ε* are pooled over
the 6 repeats (accepted decisions over 6 × 252, clearly-outside decisions over
accepted). If the criterion is never met, *B\** is reported as censored ("> 48" or
"> 255").

**Headline contrast: GP vs DS.** Report *B\*_GP*, *B\*_DS* and the ratio
*B\*_DS / B\*_GP*. Uncertainty comes from a paired bootstrap over the 12 audit contexts
(10,000 resamples, seed 20261130). Each resample recomputes *B\** for both arms. Report
the 95% percentile intervals and the fraction of resamples with *B\*_GP < B\*_DS*. The
hypothesis is **supported** only if *B\*_GP < B\*_DS* in the point estimate **and** in at
least 95% of resamples. Otherwise it is reported as not supported. Predictions
(D13): *B\*_GP* = 18 and *B\*_DS* ≥ 72. With 12 contexts, power is limited, and that
is stated.

**Secondary.**
1. *B\*_LI* and GP vs LI (the value of the GP model over interpolation on the same
   data)
2. Per-repeat *B\** for GP and LI (range over the 6 repeats)
3. *C* and *ε* at every budget on every ladder, with bootstrap intervals
4. **DF vs SF (§4.2):** at each checkpoint (12–27 runs), the paired differences
   *ΔC = C_DF − C_SF* and *Δε = ε_DF − ε_SF* over the 6 repeats, with a t-interval
   (df 5) and the bootstrap over contexts. Pre-stated prediction: **no meaningful
   difference**, meaning that at every checkpoint the 95% interval for ΔC includes 0
   and |mean ΔC| < 0.05.
5. Pessimistic risk: (clearly outside + unresolved) / accepted
6. Risk-coverage curves over z, for every arm and budget
7. δ = 0.005 and 0.02, giving *B\** at each δ
8. The fine λ grid and the contested subset
9. Prediction error (MAE and RMSE at the 36 audit configurations) against decision
   error, per arm and budget
10. Coverage of the GP and LI intervals at the audit configurations
11. The out-of-domain stress test
12. Population and burn-in sensitivity from the pilots
13. **Fit sensitivity (D13a):** at every design and checkpoint where a second local
    optimum of the GP likelihood lies within 2 log-likelihood units of the best, the GP-arm
    and DF-vs-SF results (*C*, *ε*, *B\**, ΔC) are also reported under that fit

## 9. Cost accounting

Reported per arm and budget: expensive runs (the budget on the ladder, with no run
counted twice within an arm), CPU and elapsed time, failed runs and retries. *B\** is
counted in runs, and CPU-h at the measured rate is reported next to it. All runs use the
same machine and settings. Audit cost is reported separately, because it evaluates
the methods rather than operating them.

## 10. Compute plan (measured 172 s per run)

| Item | Runs | CPU-h |
|---|---|---|
| Training + tuning (done) | 264 | 12.6 |
| Nested-design repeats 3–6 (train reps 5–12, 48-run design) | 192 | 9.2 |
| DF vs SF: 6 repeats × 2 methods × 5 blocks × 3 | 180 | 8.6 |
| Direct sampling | 255 | 12.2 |
| Audit | 720 | 34.5 |
| Audit reserve (if needed) | ≤ 180 | 8.6 |
| **Total** | | **≈ 86 of 100** |

GP and LI fits at every design size reuse the runs above and cost no further simulator
time. The v1 conditional **repeat 2 is removed** (D13), because repeats are now part of
the design.

**Order.** M4 code and tests, including the gate that reproduces the saturation
table. Then the `protocol-v2` tag, then the M5 runs (nested-design repeats, DF vs SF,
DS), then the M6 audit runs, then the M7 analysis. Methods never see audit seeds or
audit outputs.

## 11. Deviation policy

After the `protocol-v1` tag (and, once it exists, the `protocol-v2` tag), any change to a frozen item needs a new dated entry in
DECISIONS.md, labelled **deviation**, which states whether audit data had been seen.
The manuscript reports every deviation. Bugs fixed in code are not deviations unless
they change a frozen rule. They are logged in IMPROVEMENTS.md.

## 12. Positioning

The distinctions from malariasimple, Reiker et al. (adaptive calibration), Langmüller
et al. (GP emulation), StateMINT and ranking-and-selection theory are as set out in
the dossier's comparison table. Tolerance and abstention are applications of
indifference-zone selection logic, not new principles.

The claimed contribution (v2) is an **audited cost-to-decision measurement**. It asks
how few expensive runs an emulator needs before its accepted decisions survive an
independent, fresh-seed audit at tolerance δ, compared with direct simulation at
equal or greater cost. It also gives a documented account of when decision-focused
allocation **can't** help: once the decision problem saturates, any allocation rule
gives the same decisions. DF vs SF is tested only in the regime where it could
matter. A final check of competing work happens at M8.
