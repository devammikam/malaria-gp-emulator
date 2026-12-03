"""Gaussian Process emulator for configuration means (PROTOCOL.md §5, protocol-v2 draft).

Every frozen constant comes from protocol.json. The model is

    ybar(x, a) = mu + f(x, a) + e(x, a),   f ~ GP(0, amp^2 * Matern52_ARD)

on inputs (log EIR, net coverage) scaled to the fixed declared domain. The noise e
has var s^2/n and covariance rho*s^2/sqrt(ni*nj) between options at one EIR (they
share seeds, D4). The constant mean mu is estimated by GLS, and its uncertainty is
included in the posterior.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize
from scipy.stats import norm

ROOT = Path(__file__).resolve().parent
PROTOCOL = json.loads((ROOT / "protocol.json").read_text(encoding="utf-8"))

EIR_MIN = PROTOCOL["domain"]["eir_min"]
EIR_MAX = PROTOCOL["domain"]["eir_max"]
NETS = tuple(PROTOCOL["domain"]["options_net_coverage"])
RHO = PROTOCOL["emulator"]["rho"]["value"]
KAPPA_GRID = tuple(PROTOCOL["emulator"]["kappa_grid"])
OUTCOME = PROTOCOL["simulator"]["outcome"]
FIT_SENSITIVITY = PROTOCOL["emulator"]["fit_sensitivity"]     # D13a
LOGLIK_GAP = FIT_SENSITIVITY["loglik_gap"]
N_STARTS = FIT_SENSITIVITY["starts"]
SAME_LOGLIK_TOL = 1e-3          # end points on a flat ridge: one optimum (D13a)
SAME_THETA_TOL = 0.1            # max |delta theta| on the log scale (D13a)
LOG_LENGTH_BOUNDS = (-3.0, 3.0)      # protocol.json emulator.hyperparameters
LOG_AMP_BOUNDS = (-5.0, 1.0)
JITTER = 1e-10


def _check_bounds_text():
    text = PROTOCOL["emulator"]["hyperparameters"]
    assert "log-length bounds [-3, 3]" in text and "log-amplitude bounds [-5, 1]" in text, \
        "protocol.json hyperparameter bounds changed; update gp.py"


_check_bounds_text()


def scale_inputs(eir, net):
    """Map (EIR, net) onto [0, 1]^2 using the fixed declared domain."""
    lo, hi = np.log(EIR_MIN), np.log(EIR_MAX)
    u = (np.log(np.asarray(eir, float)) - lo) / (hi - lo)
    v = (np.asarray(net, float) - min(NETS)) / (max(NETS) - min(NETS))
    return np.column_stack([u, v])


def matern52(a, b, log_length, log_amp):
    length = np.exp(np.asarray(log_length))
    d = (a[:, None, :] - b[None, :, :]) / length
    r = np.sqrt(np.maximum((d ** 2).sum(-1), 0.0))
    s5r = np.sqrt(5.0) * r
    return np.exp(2 * log_amp) * (1 + s5r + 5.0 * r ** 2 / 3.0) * np.exp(-s5r)


def pooled_variance(runs: pd.DataFrame, outcome=OUTCOME):
    """df-weighted pooled within-configuration variance (D13d)."""
    g = runs.groupby(["eir", "net"])[outcome]
    var, n = g.var(ddof=1), g.size()
    df = n - 1
    ok = df > 0
    if not ok.any():
        raise ValueError("no configuration has 2 or more seeds; s^2 is not estimable")
    return float((var[ok] * df[ok]).sum() / df[ok].sum())


def config_means(runs: pd.DataFrame, outcome=OUTCOME):
    g = runs.groupby(["eir", "net"])[outcome]
    return g.agg(mean="mean", n="size").reset_index()


def noise_covariance(eir, n, s2, rho=RHO):
    eir, n = np.asarray(eir, float), np.asarray(n, float)
    same = np.isclose(eir[:, None], eir[None, :], rtol=1e-9, atol=0)
    cov = np.where(same, rho * s2 / np.sqrt(n[:, None] * n[None, :]), 0.0)
    np.fill_diagonal(cov, s2 / n)
    return cov


class GP:
    """Fit with `GP.fit(runs)`, where runs has one row per simulator run."""

    def __init__(self, eir, net, ybar, n, s2, rho=RHO, starts=N_STARTS, seed=0):
        self.eir, self.net = np.asarray(eir, float), np.asarray(net, float)
        self.y, self.n = np.asarray(ybar, float), np.asarray(n, float)
        self.s2, self.rho = float(s2), float(rho)
        self.X = scale_inputs(self.eir, self.net)
        self.noise = noise_covariance(self.eir, self.n, self.s2, self.rho)
        self._optimise(starts, seed)

    @classmethod
    def fit(cls, runs: pd.DataFrame, outcome=OUTCOME, **kw):
        m = config_means(runs, outcome)
        return cls(m.eir, m.net, m["mean"], m.n, pooled_variance(runs, outcome), **kw)

    # -- marginal likelihood (constant mean profiled out by GLS) --
    def _parts(self, theta):
        K = matern52(self.X, self.X, theta[:2], theta[2]) + self.noise
        K[np.diag_indices_from(K)] += JITTER
        c = cho_factor(K, lower=True)
        one = np.ones(len(self.y))
        Ki1 = cho_solve(c, one)
        mu = Ki1 @ self.y / (one @ Ki1)
        resid = self.y - mu
        alpha = cho_solve(c, resid)
        return c, mu, alpha, Ki1

    def _nll(self, theta):
        try:
            c, mu, alpha, _ = self._parts(theta)
        except np.linalg.LinAlgError:
            return 1e25
        resid = self.y - mu
        logdet = 2 * np.log(np.diag(c[0])).sum()
        return 0.5 * (resid @ alpha + logdet + len(self.y) * np.log(2 * np.pi))

    def _optimise(self, n_starts, seed):
        """Fixed multi-start L-BFGS-B. Keeps every end point and groups them into
        distinct local optima (D13a); the primary fit is the best one."""
        bounds = [LOG_LENGTH_BOUNDS, LOG_LENGTH_BOUNDS, LOG_AMP_BOUNDS]
        rng = np.random.default_rng(seed)
        sd = max(np.std(self.y), 1e-3)
        starts = [np.array([0.0, 0.0, np.clip(np.log(sd), *LOG_AMP_BOUNDS)])]
        starts += [np.array([rng.uniform(*b) for b in bounds]) for _ in range(n_starts - 1)]
        ends = [minimize(self._nll, x0, method="L-BFGS-B", bounds=bounds) for x0 in starts]
        ends.sort(key=lambda r: r.fun)
        optima = []
        for r in ends:
            same = any(abs(r.fun - o["nll"]) <= SAME_LOGLIK_TOL
                       or np.max(np.abs(r.x - o["theta"])) <= SAME_THETA_TOL for o in optima)
            if not same:
                optima.append({"theta": np.asarray(r.x, float), "nll": float(r.fun),
                               "loglik": -float(r.fun), "converged": bool(r.success)})
        self.optima = optima
        self.converged = optima[0]["converged"]
        self.set_theta(optima[0]["theta"])

    def second_optimum(self):
        """Next-best distinct local optimum and its log-likelihood gap, or None."""
        if len(self.optima) < 2:
            return None
        o = self.optima[1]
        return {**o, "gap": o["nll"] - self.optima[0]["nll"]}

    def sensitivity_fit(self, gap=LOGLIK_GAP):
        """Copy of the model at the second optimum if it lies within `gap`
        log-likelihood units of the best (D13a), else None."""
        o = self.second_optimum()
        if o is None or o["gap"] > gap:
            return None
        alt = copy.copy(self)
        alt.set_theta(o["theta"])
        alt.converged = o["converged"]
        return alt

    def set_theta(self, theta):
        """Fix hyperparameters (log lengths, log amplitude) and refresh the posterior."""
        self.theta = np.asarray(theta, float)
        self.nll = float(self._nll(self.theta))
        self._c, self.mu, self._alpha, self._Ki1 = self._parts(self.theta)
        self._denom = float(np.ones(len(self.y)) @ self._Ki1)

    # -- posterior of the latent mean m(x, a) = mu + f(x, a) --
    def posterior(self, eir, net):
        Xs = scale_inputs(eir, net)
        Ks = matern52(self.X, Xs, self.theta[:2], self.theta[2])
        Kss = matern52(Xs, Xs, self.theta[:2], self.theta[2])
        mean = self.mu + Ks.T @ self._alpha
        V = cho_solve(self._c, Ks)
        cov = Kss - Ks.T @ V
        # uncertainty of the GLS constant mean (universal kriging term)
        u = 1.0 - Ks.T @ self._Ki1
        cov = cov + np.outer(u, u) / self._denom
        return mean, 0.5 * (cov + cov.T)

    def joint(self, eir):
        """Posterior mean (3,) and covariance (3, 3) of the 3 options at one EIR."""
        return self.posterior(np.full(len(NETS), float(eir)), np.array(NETS))


def calibrate_kappa(model, tune_runs: pd.DataFrame, outcome=OUTCOME, level=0.95):
    """Smallest kappa in the grid with >= 16/18 tuning means and >= 16/18 tuning
    contrasts inside their predictive intervals (protocol.json kappa_rule).
    Tuning noise (model's s^2 and rho, tuning seed counts) is in the predictive
    variance. Returns (kappa or None, details)."""
    z = norm.ppf(0.5 + level / 2)
    m = config_means(tune_runs, outcome)
    mean_err, mean_sd, con_err, con_sd = [], [], [], []
    for eir, g in m.groupby("eir"):
        g = g.set_index("net").loc[list(NETS)]
        mu, cov = model.joint(eir)
        n = g.n.to_numpy(float)
        noise = noise_covariance(np.full(len(NETS), eir), n, model.s2, model.rho)
        pred = cov + noise
        mean_err += list(g["mean"].to_numpy() - mu)
        mean_sd += list(np.sqrt(np.diag(pred)))
        for i in range(len(NETS)):
            for j in range(i + 1, len(NETS)):
                w = np.zeros(len(NETS)); w[i], w[j] = 1, -1
                con_err.append((g["mean"].iloc[i] - g["mean"].iloc[j]) - (mu[i] - mu[j]))
                con_sd.append(np.sqrt(w @ pred @ w))
    mean_err, mean_sd = np.abs(mean_err), np.array(mean_sd)
    con_err, con_sd = np.abs(con_err), np.array(con_sd)
    need_m = int(np.ceil(16 / 18 * len(mean_err)))
    need_c = int(np.ceil(16 / 18 * len(con_err)))
    details = {"n_means": len(mean_err), "n_contrasts": len(con_err)}
    for k in KAPPA_GRID:
        in_m = int((mean_err <= z * k * mean_sd).sum())
        in_c = int((con_err <= z * k * con_sd).sum())
        details[f"kappa_{k}"] = (in_m, in_c)
        if in_m >= need_m and in_c >= need_c:
            return k, details
    return None, details
