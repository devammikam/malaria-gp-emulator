"""M4 gate tests: GP core and decision gate (PROTOCOL.md §5–6)."""
import numpy as np
import pandas as pd
import pytest

import decision_audit as da
import gp

NETS = np.array(gp.NETS)


def truth(eir, net, gap=0.10):
    """Smooth synthetic prevalence: rises with log EIR, falls with net coverage."""
    u = (np.log(eir) - np.log(5)) / (np.log(50) - np.log(5))
    return 0.15 + 0.2 * u - gap * (net - 0.3) / 0.4


def synthetic_runs(eirs, seeds=2, noise_sd=0.004, rho=gp.RHO, gap=0.10, seed=1):
    """Runs with shared-seed noise across options (correlation rho), like D4."""
    rng = np.random.default_rng(seed)
    cov = noise_sd ** 2 * (rho + (1 - rho) * np.eye(len(NETS)))
    rows = []
    for eir in eirs:
        for rep in range(1, seeds + 1):
            e = rng.multivariate_normal(np.zeros(len(NETS)), cov)
            for k, net in enumerate(NETS):
                rows.append({"eir": eir, "net": net, "rep": rep,
                             gp.OUTCOME: truth(eir, net, gap) + e[k]})
    return pd.DataFrame(rows)


TRAIN_EIRS = [float(x) for x in np.exp(np.linspace(np.log(5), np.log(50), 6))]


@pytest.fixture(scope="module")
def model():
    return gp.GP.fit(synthetic_runs(TRAIN_EIRS, seeds=4))


def test_noise_covariance_structure():
    c = gp.noise_covariance([5, 5, 5, 10], [2, 2, 4, 2], s2=1.0, rho=0.5)
    assert c[0, 0] == pytest.approx(0.5) and c[2, 2] == pytest.approx(0.25)
    assert c[0, 1] == pytest.approx(0.25)
    assert c[0, 2] == pytest.approx(0.5 / np.sqrt(8))
    assert c[0, 3] == 0.0


def test_pooled_variance_is_df_weighted():
    runs = pd.DataFrame({"eir": [5, 5, 10, 10, 10], "net": [.3] * 5,
                         gp.OUTCOME: [0, 2, 0, 0, 3]})
    # var 2 (df 1) and var 3 (df 2) -> (2 + 6) / 3
    assert gp.pooled_variance(runs) == pytest.approx(8 / 3)


def test_kernel_and_scaling():
    x = gp.scale_inputs([5, 50], [0.3, 0.7])
    assert np.allclose(x, [[0, 0], [1, 1]])
    k = gp.matern52(x, x, [0.0, 0.0], 0.0)
    assert np.allclose(np.diag(k), 1.0) and np.all(np.linalg.eigvalsh(k) > 0)


def test_hyperparameters_inside_protocol_bounds(model):
    assert np.all(model.theta[:2] >= -3) and np.all(model.theta[:2] <= 3)
    assert -5 <= model.theta[2] <= 1


def test_posterior_reproduces_training_means_when_noise_tiny():
    runs = synthetic_runs(TRAIN_EIRS, seeds=2, noise_sd=1e-6)
    m = gp.GP.fit(runs)
    means = gp.config_means(runs)
    mu, cov = m.posterior(means.eir, means.net)
    assert np.max(np.abs(mu - means["mean"])) < 1e-4
    assert np.max(np.sqrt(np.diag(cov))) < 1e-3


def test_joint_posterior_is_full_covariance(model):
    mu, cov = model.joint(15.0)
    assert mu.shape == (3,) and cov.shape == (3, 3)
    assert np.allclose(cov, cov.T) and np.all(np.linalg.eigvalsh(cov) > -1e-12)
    assert abs(cov[0, 1]) > 0  # options at one EIR are correlated


def test_clear_choice_passes(model):
    # gap 0.10 across nets, lambda 0: the 0.7 option is clearly best
    mu, cov = model.joint(15.0)
    r = da.screen(mu, cov, lam=0.0, kappa=1.0, eir=15.0)
    assert r["choice"] == 2 and r["accept"]
    assert da.regret(truth(15.0, NETS), r["choice"], 0.0) == 0.0


def test_wrong_choice_fails(model):
    # Forcing the 0.3 option at lambda 0 has true regret 0.10 > delta: never accepted
    mu, cov = model.joint(15.0)
    assert da.regret(truth(15.0, NETS), 0, 0.0) > da.DELTA
    r = da.screen(mu, cov, lam=0.0, kappa=1.0, choice=0, eir=15.0)
    assert not r["accept"] and r["envelope"] > da.DELTA


def test_wrong_choice_from_sparse_noisy_data_is_not_accepted():
    # Near-tie (true gap 0.004 per step, less than delta) observed with large noise at
    # only two EIRs: the predicted choice may be wrong, so it must not be accepted
    # with confidence at an interpolated EIR when lambda puts options near a tie.
    runs = synthetic_runs([5.0, 50.0], seeds=2, noise_sd=0.03, gap=0.004, seed=3)
    m = gp.GP.fit(runs)
    mu, cov = m.joint(15.0)
    for lam in (0.0, 0.01, 0.02):
        r = da.screen(mu, cov, lam=lam, kappa=1.0, eir=15.0)
        true_regret = da.regret(truth(15.0, NETS, gap=0.004), r["choice"], lam)
        assert not (r["accept"] and true_regret > da.DELTA)
    assert not da.screen(mu, cov, lam=0.0, kappa=1.0, eir=15.0)["accept"]


@pytest.mark.parametrize("eir", [2.0, 4.9, 51.0, 100.0])
def test_out_of_domain_abstains(model, eir):
    rows = da.gate(model, [eir], kappa=1.0)
    assert len(rows) == len(da.LAMBDAS)
    assert all(not r["accept"] and r["reason"] == "out_of_domain" for r in rows)


def test_domain_edges_are_in_domain(model):
    assert da.in_domain(5.0) and da.in_domain(50.0)


def test_failed_calibration_abstains_everywhere(model):
    rows = da.gate(model, [10.0, 20.0], kappa=None)
    assert all(not r["accept"] and r["reason"] == "calibration_failed" for r in rows)


def test_kappa_calibration_on_well_specified_model(model):
    tune = synthetic_runs([7.0, 12.0, 20.0, 30.0, 40.0, 45.0], seeds=4, seed=7)
    kappa, details = gp.calibrate_kappa(model, tune)
    assert kappa in gp.KAPPA_GRID
    assert details["n_means"] == 18 and details["n_contrasts"] == 18


def test_kappa_calibration_fails_on_biased_model(model):
    # Tuning truth shifted by 0.2: no kappa up to 5 can cover it -> None (abstain)
    tune = synthetic_runs([7.0, 12.0, 20.0, 30.0, 40.0, 45.0], seeds=4, seed=7)
    tune[gp.OUTCOME] += 0.2
    kappa, _ = gp.calibrate_kappa(model, tune)
    assert kappa is None


# --- D13a: fit sensitivity at small designs (real training data, no audit data) ---

def _real_design(runs, reps):
    import design
    import gp as _gp
    from pathlib import Path
    d = pd.read_csv(Path(_gp.ROOT) / "results" / "research_train_tune" / "summary.csv")
    train = d[d.partition == "train"]
    order = _gp.PROTOCOL["design"]["nested_order_train_index"]
    sizes = dict(zip(_gp.PROTOCOL["design"]["nested_sizes_runs"],
                     _gp.PROTOCOL["design"]["nested_sizes_eirs"]))
    sub = train[train.context.isin(order[:sizes[runs]]) & train.rep.isin(reps)]
    assert len(sub) == runs and len(design.partition_eirs()["train"]) == 16
    return sub


def test_fit_sensitivity_settings_come_from_protocol():
    fs = gp.PROTOCOL["emulator"]["fit_sensitivity"]
    assert fs["loglik_gap"] == 2.0 and fs["report_second_optimum"] is True
    assert gp.LOGLIK_GAP == 2.0 and gp.N_STARTS == 9


@pytest.mark.parametrize("reps", [(1, 2), (3, 4)])
def test_12_run_design_reports_two_optima_within_2_units(reps):
    m = gp.GP.fit(_real_design(12, reps))
    second = m.second_optimum()
    assert second is not None and 0 < second["gap"] <= 2.0
    assert m.optima[0]["loglik"] > second["loglik"]
    # the second optimum is the shorter EIR length-scale fit
    assert second["theta"][0] < m.theta[0] - 1.0
    alt = m.sensitivity_fit()
    assert alt is not None and np.allclose(alt.theta, second["theta"])
    assert np.allclose(m.theta, m.optima[0]["theta"])  # primary fit unchanged


def test_48_run_design_has_no_second_optimum_within_2_units():
    m = gp.GP.fit(_real_design(48, (1, 2)))
    assert m.sensitivity_fit() is None
