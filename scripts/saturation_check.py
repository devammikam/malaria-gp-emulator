"""M4 gate: reproduce the D13 saturation table with the committed GP code.

Uses ONLY training and tuning runs (results/research_train_tune/summary.csv) and the
space-filling (nested maximin) design order from protocol.json. No DF vs SF.
Audit EIRs are used only as prediction locations; no audit data exists or is read.

    python scripts/saturation_check.py [--out results/m4_gate]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import decision_audit as da  # noqa: E402
import design  # noqa: E402
import gp  # noqa: E402

P = gp.PROTOCOL
ORDER = P["design"]["nested_order_train_index"]
SIZES = dict(zip(P["design"]["nested_sizes_runs"], P["design"]["nested_sizes_eirs"]))
CASES = [(12, (1, 2)), (18, (1, 2)), (24, (1, 2)), (48, (1, 2)),
         (12, (3, 4)), (18, (3, 4)), (192, (1, 2, 3, 4))]
TUNE_DELTA = 0.01


def design_runs(train, runs, reps):
    if runs == 192:
        return train
    idx = ORDER[:SIZES[runs]]
    sub = train[train.context.isin(idx) & train.rep.isin(reps)]
    assert len(sub) == runs, (runs, len(sub))
    return sub


def tuning_metrics(model, tune, kappa):
    """MAE at the 18 tuning configurations, and wrong decisions among the
    6 x 21 tuning decisions (predicted best vs 4-seed tuning means as truth), counted
    over all predicted choices and over those the gate (delta 0.01) also accepts."""
    m = gp.config_means(tune)
    mu, _ = model.posterior(m.eir, m.net)
    mae = float(np.mean(np.abs(mu - m["mean"])))
    wrong = wrong_accepted = total = 0
    for eir, g in m.groupby("eir"):
        true_mu = g.set_index("net").loc[list(gp.NETS), "mean"].to_numpy()
        pred_mu, cov = model.joint(eir)
        for lam in da.LAMBDAS:
            r = da.screen(pred_mu, cov, lam, kappa, delta=TUNE_DELTA, eir=eir)
            choice = int(np.argmin(da.objective(pred_mu, lam)))
            bad = da.regret(true_mu, choice, lam) > TUNE_DELTA
            wrong += bad
            wrong_accepted += bad and r["accept"]
            total += 1
    return mae, int(wrong), int(wrong_accepted), total


def evaluate(model, tune, audit_eirs):
    kappa, _ = gp.calibrate_kappa(model, tune)
    row = {"log_len_eir": model.theta[0], "log_len_net": model.theta[1],
           "log_amp": model.theta[2], "nll": model.nll,
           "kappa": kappa if kappa is not None else "fail"}
    for delta in da.DELTAS:
        g = da.gate(model, audit_eirs, kappa, delta=delta)
        row[f"abstain_pct_d{delta}"] = 100 * float(np.mean([not r["accept"] for r in g]))
        row["audit_decisions"] = len(g)
    mae, wrong, wrong_acc, total = tuning_metrics(model, tune, kappa)
    row.update({"tune_mae": mae, "tune_wrong": wrong, "tune_wrong_accepted": wrong_acc,
                "tune_decisions": total})
    return row


def refit_fixed_eir_length(model, log_len_eir):
    """Best fit with the EIR length scale held fixed (diagnostic only)."""
    from scipy.optimize import minimize
    f = lambda t: model._nll(np.array([log_len_eir, t[0], t[1]]))  # noqa: E731
    starts = [(0.0, -1.0), (2.0, -2.0), (-2.0, 0.0)]
    r = min((minimize(f, x0, method="L-BFGS-B", bounds=[gp.LOG_LENGTH_BOUNDS,
                                                         gp.LOG_AMP_BOUNDS])
             for x0 in starts), key=lambda r: r.fun)
    model.set_theta(np.array([log_len_eir, *r.x]))
    return model


def likelihood_profile(train, tune, audit_eirs):
    """12-run designs: NLL profiled over log EIR length scale, and the gate
    metrics on the short-length-scale plateau (log length -3)."""
    rows = []
    for reps in ((1, 2), (3, 4)):
        sub = design_runs(train, 12, reps)
        best = gp.GP.fit(sub)
        tag = ",".join(map(str, reps))
        rows.append({"seed_reps": tag, "fit": "ML optimum", "nll_minus_best": 0.0,
                     **evaluate(best, tune, audit_eirs)})
        for le in (-3, -2, -1, -0.5, 0, 0.5, 1, 2, 3):
            m = refit_fixed_eir_length(gp.GP.fit(sub), le)
            row = {"seed_reps": tag, "fit": f"log_len_eir fixed {le}",
                   "nll_minus_best": m.nll - best.nll, "nll": m.nll,
                   "log_len_eir": le, "log_len_net": m.theta[1], "log_amp": m.theta[2]}
            if le == -3:   # the short-length-scale plateau
                row.update(evaluate(m, tune, audit_eirs))
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", default=ROOT / "results" / "research_train_tune" / "summary.csv")
    ap.add_argument("--out", default=ROOT / "results" / "m4_gate")
    a = ap.parse_args()
    data = pd.read_csv(a.summary)
    assert set(data.partition) <= {"train", "tune"}, "only training and tuning data allowed"
    train, tune = data[data.partition == "train"], data[data.partition == "tune"]
    audit_eirs = design.partition_eirs()["audit"]
    rows = []
    for runs, reps in CASES:
        sub = design_runs(train, runs, reps)
        model = gp.GP.fit(sub)
        row = {"runs": runs, "eirs": sub.eir.nunique(),
               "seed_reps": ",".join(map(str, reps)), "s2": model.s2,
               "converged": model.converged, **evaluate(model, tune, audit_eirs)}
        rows.append(row)
        print(f"{runs:>4} runs reps {row['seed_reps']:<8} kappa {row['kappa']!s:<5} "
              f"abstain(0.01) {row['abstain_pct_d0.01']:5.1f}%  MAE {row['tune_mae']:.4f}  "
              f"wrong {row['tune_wrong']}/{row['tune_decisions']} "
              f"(accepted {row['tune_wrong_accepted']})", flush=True)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    table = pd.DataFrame(rows)
    table.to_csv(out / "saturation_table.csv", index=False, float_format="%.6g")
    prof = likelihood_profile(train, tune, audit_eirs)
    prof.to_csv(out / "likelihood_profile_12.csv", index=False, float_format="%.6g")
    print(f"wrote {out / 'saturation_table.csv'} and likelihood_profile_12.csv")


if __name__ == "__main__":
    main()
