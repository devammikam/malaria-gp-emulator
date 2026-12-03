"""Decision gate (PROTOCOL.md §6). Audit classification comes later in M4.

For context x, effort weight lambda and option a with coverage c_a:
    J(x, a; lambda) = m(x, a) + lambda * c_a
The screening envelope of a choice a_hat is
    max_{b != a_hat} [ mu(a_hat) - mu(b) + lambda (c_a_hat - c_b) + z kappa sd(m(a_hat) - m(b)) ]
and the choice is accepted if the envelope <= delta. Out-of-domain contexts and a
failed kappa calibration (kappa None) abstain.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
PROTOCOL = json.loads((ROOT / "protocol.json").read_text(encoding="utf-8"))
_D = PROTOCOL["decision"]

EIR_MIN = PROTOCOL["domain"]["eir_min"]
EIR_MAX = PROTOCOL["domain"]["eir_max"]
NETS = np.array(PROTOCOL["domain"]["options_net_coverage"], float)
DELTA = _D["delta_primary"]
DELTAS = tuple([DELTA] + list(_D["delta_sensitivity"]))
Z = PROTOCOL["emulator"]["screen_z_primary"]


def lambda_grid(name="lambda_primary"):
    g = _D[name]
    return np.linspace(g["start"], g["stop"], g["count"])


LAMBDAS = lambda_grid()


def in_domain(eir):
    return EIR_MIN <= float(eir) <= EIR_MAX


def objective(mu, lam, nets=NETS):
    return np.asarray(mu, float) + lam * nets


def envelope(mu, cov, lam, kappa, choice=None, z=Z, nets=NETS):
    """Screening envelope of `choice` (default: the predicted best option)."""
    mu, cov = np.asarray(mu, float), np.asarray(cov, float)
    J = objective(mu, lam, nets)
    a = int(np.argmin(J)) if choice is None else int(choice)
    worst = -np.inf
    for b in range(len(nets)):
        if b == a:
            continue
        var = cov[a, a] + cov[b, b] - 2 * cov[a, b]
        worst = max(worst, J[a] - J[b] + z * kappa * np.sqrt(max(var, 0.0)))
    return a, float(worst)


def screen(mu, cov, lam, kappa, delta=DELTA, z=Z, choice=None, eir=None):
    """Return dict(choice, envelope, accept). Abstains out of domain or if kappa is None."""
    if eir is not None and not in_domain(eir):
        return {"choice": None, "envelope": np.inf, "accept": False, "reason": "out_of_domain"}
    if kappa is None:
        return {"choice": None, "envelope": np.inf, "accept": False, "reason": "calibration_failed"}
    a, env = envelope(mu, cov, lam, kappa, choice=choice, z=z)
    return {"choice": a, "envelope": env, "accept": env <= delta,
            "reason": "accepted" if env <= delta else "unresolved"}


def gate(model, eirs, kappa, lambdas=LAMBDAS, delta=DELTA, z=Z):
    """Accept/abstain for every (EIR, lambda). Returns a list of dict rows."""
    rows = []
    for eir in eirs:
        mu, cov = model.joint(eir) if in_domain(eir) else (None, None)
        for lam in lambdas:
            r = screen(mu, cov, lam, kappa, delta=delta, z=z, eir=eir)
            rows.append({"eir": float(eir), "lambda": float(lam), **r})
    return rows


def regret(true_mu, choice, lam, nets=NETS):
    J = objective(true_mu, lam, nets)
    return float(J[choice] - J.min())
