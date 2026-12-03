# 12-week plan

Started **Monday 16 November 2026** (Week 1). The source protocol is the research
dossier (*When can a fast malaria simulator preserve an intervention decision?*).
Design decisions are in [DECISIONS.md](DECISIONS.md). Each code change is announced
in [IMPROVEMENTS.md](IMPROVEMENTS.md) before it is written.

Status key: ⬜ not started · 🟨 in progress · ✅ done · ⛔ blocked

| # | Week (starts) | Milestone | Deliverables | Gate: done when | Status |
|---|---|---|---|---|---|
| M1 | 1 (16 Nov) | Model identity and design | Version record, scenario manifest, seed plan, fixed net scenario, reproducible R runner | Every run reproducible from the archive. Training, tuning and audit seeds disjoint. Same seed gives identical output. | ✅ 16 Nov |
| M2 | 2 (23 Nov) | Pilot *(go/no-go)* | Runtime at 500/5000/10000 people. Burn-in 730 vs 1460 days, then 2190 vs 3285 (D9). Between-seed SD. Curvature of the coverage response. Normality check of replicate means. | Budget ≤ 100 CPU-hours. Population and burn-in locked. Primary check confirmed (D1). | ✅ 19 Nov: population 10,000, burn-in 3285 days (D8, D9) |
| M3 | 3 (30 Nov) | Locked protocol | 16 training and 12 audit EIR settings, 21 λ values, δ = 0.01 (0.005, 0.02 sensitivity), frozen allocation rule, pre-registration note | Protocol committed and tagged `protocol-v1`. Nothing tuned on audit data afterwards. | ✅ 20 Nov ([PROTOCOL.md](PROTOCOL.md)). 3 Dec: D13 deviation (before audit data) → **protocol-v2 draft, pending the M4 gate**. `protocol-v1` stays tagged. |
| M4 | 4 (7 Dec) | Working prototype | Modules `design.py` (nested designs, new repeat and DF-vs-SF manifests), `gp.py` (GP with pooled *s²* and fixed ρ = 0.652, LI with its variance, κ calibration), `allocate.py` (SF, DF, DS), `decision_audit.py` (envelope, gate, audit classes, *B\**), `figures.py`. Out-of-domain abstention. Tests. | Tests show a wrong choice fails, a clear choice passes and an extrapolated setting abstains. Before tagging protocol-v2, the M4 GP code must reproduce the saturation table on training + tuning data using the space-filling rule only (no DF vs SF comparison). | ⬜ |
| M5 | 5–6 (14 Dec) | Training and matched comparisons | 264 training and tuning runs (done 20 Nov, D11). Nested-design repeats 3–6 (192 runs, train reps 5–12). DF vs SF from 12 runs, 5 blocks × 6 paired repeats (180 runs). Direct sampling (255 runs, checkpoints 72–255). | Every arm's budget ladder logged run by run. No run counted twice within an arm. | ⬜ |
| M6 | 7 (28 Dec) | Independent audit | 720 audit runs with fresh seeds (unchanged by D13) | Reference decisions classified as clearly within tolerance, clearly outside, or unresolved. | ⬜ |
| M7 | 8 (4 Jan) | Analysis | Cost-to-decision *B\** (GP vs DS headline, LI), risk-coverage-cost figure, DF vs SF (secondary), prediction error vs regret, δ sensitivity | δ not changed after seeing results. | ⬜ |
| M8 | 9–10 (11 Jan) | Manuscript draft | Methods and Results, then Introduction, Discussion and supplement | Every number maps to an archived table. Final check of competing work. AI tool use disclosed in Methods or Acknowledgements (journal policy). | ⬜ |
| M9 | 11 (25 Jan) | Reproducibility | Clean-environment rerun, documentation, LICENSE, tagged release with DOI | One command regenerates every figure. | ⬜ |
| M10 | 12 (1 Feb) | Submission package | PLOS Comp Bio (fallback: Epidemics) | Supervisor confirms significance and journal fit. | ⬜ |

**Presentation:** the supervisor meeting comes before or during Week 1–2. The slides
cover the question, the comparison that makes it new, the model, the data, and M1–M2.

**Extension (weeks 13–24)** runs only if the core is complete. It adds native
`malariasimple` as a cheaper model, at matched cost. Stop it if installation or input
matching fails.

## Scope cuts if behind schedule (in order)
1. Drop the extension.
2. ~~Drop the prediction-variance baseline~~ (done by D13).
3. Reduce training EIR settings from 16 to 12. Never reduce audit replication.
