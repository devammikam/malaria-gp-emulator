"""protocol.json (protocol-v2 draft, D13) must agree with design.py, the pilot data and itself."""
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import design

ROOT = Path(__file__).resolve().parents[1]
P = json.loads((ROOT / "protocol.json").read_text(encoding="utf-8"))


def candidate_eirs():
    return design.log_grid(np.arange(31) / 30)


def test_domain_matches_design():
    assert P["domain"]["eir_min"] == design.EIR_MIN
    assert P["domain"]["eir_max"] == design.EIR_MAX
    assert tuple(P["domain"]["options_net_coverage"]) == design.NETS
    assert P["simulator"]["horizon_days"] == design.HORIZON_DAYS
    assert P["simulator"]["burn_days"] % design.CAMPAIGN_CYCLE == 0


def test_seed_bases_match_design_and_are_disjoint():
    bases = P["seeds"]["bases"]
    for name, base in design.SEED_BASE.items():
        assert bases[name] == base
    spacing = design.MAX_CONTEXTS * 1000
    values = sorted(bases.values())
    assert all(b - a >= spacing for a, b in zip(values, values[1:]))


def test_candidates_cover_training_and_avoid_tune_and_audit():
    parts = design.partition_eirs()
    cand = np.log(candidate_eirs())
    for eir in np.log(parts["train"]):
        assert np.abs(cand - eir).min() < 1e-6
    for name in ("tune", "audit"):
        gaps = np.abs(cand[:, None] - np.log(parts[name])[None])
        assert gaps.min() > 1e-3, name


def test_lambda_grids_and_delta():
    d = P["decision"]
    primary = np.linspace(d["lambda_primary"]["start"], d["lambda_primary"]["stop"],
                          d["lambda_primary"]["count"])
    assert len(primary) == 21 and np.isclose(primary[1], 0.05)
    fine = np.linspace(d["lambda_fine_secondary"]["start"], d["lambda_fine_secondary"]["stop"],
                       d["lambda_fine_secondary"]["count"])
    assert np.isclose(fine[1] - fine[0], 0.01)
    assert d["delta_primary"] == 0.01 and d["delta_sensitivity"] == [0.005, 0.02]


def test_version_and_supersession():
    assert P["version"] == "protocol-v2"
    s = P["supersedes"]
    assert s["version"] == "protocol-v1" and s["deviation"] == "D13"
    assert s["audit_data_existed"] is False
    assert "repeat2_condition_cpu_hours_max" not in P["budget"]
    assert "pv" in P["design"]["dropped_arms"]


def greedy_maximin(points, start):
    order = list(start)
    while len(order) < len(points):
        dist = [min(abs(points[i] - points[j]) for j in order) if i not in order else -1.0
                for i in range(len(points))]
        best = max(dist)
        order.append(min(i for i, d in enumerate(dist) if d > best - 1e-9))
    return order


def test_nested_designs_follow_greedy_maximin():
    d = P["design"]
    # exact log grid (training EIRs sit at fractions i/15); the stored EIRs are
    # rounded to 6 decimals, which would break exact ties
    train = np.arange(len(design.partition_eirs()["train"])) / 15
    order = greedy_maximin(train, [0, len(train) - 1])
    assert order[:len(d["nested_order_train_index"])] == d["nested_order_train_index"]
    assert d["nested_sizes_runs"] == [n * 3 * d["seeds_per_config"]
                                      for n in d["nested_sizes_eirs"]]
    assert d["nested_sizes_eirs"][-1] == len(d["nested_order_train_index"])
    assert d["nested_sizes_eirs"] == sorted(set(d["nested_sizes_eirs"]))


def test_repeat_seeds_are_new_and_inside_seed_plan():
    d = P["design"]
    pairs = d["repeat_seed_pairs"]
    assert len(pairs) == d["repeats"]
    reps = [r for pair in pairs for r in pair]
    assert reps == list(range(1, 2 * d["repeats"] + 1))
    existing = P["partitions"]["replicates"]["train"]
    new_reps = [r for r in reps if r > existing]
    assert len(new_reps) == 2 * (d["repeats"] - d["existing_repeats"])
    assert d["new_repeat_runs"] == (d["repeats"] - d["existing_repeats"])         * d["nested_sizes_runs"][-1]
    train = design.partition_eirs()["train"]
    seeds = {design.seed_for("train", i, r) for i in range(len(train)) for r in reps}
    assert len(seeds) == len(train) * len(reps)
    others = {design.seed_for(p, c, r) for p in ("tune", "audit")
              for c in range(12) for r in range(1, 21)}
    assert not seeds & others


def test_rho_recomputes_from_pilot_burnin():
    rho = P["emulator"]["rho"]
    d = pd.read_csv(ROOT / "results" / "pilot_burnin" / "pilot_summary.csv")
    d = d[(d.population == 10000) & (d.burn_days == 3285)]
    wide = d.pivot_table(index=["eir", "rep"], columns="net",
                         values="mean_lm_prevalence_2to10")
    var, cov = [], []
    for _, g in wide.groupby(level=0):
        var += [g[n].var(ddof=1) for n in g.columns]
        cov += [np.cov(g[a], g[b], ddof=1)[0, 1]
                for a, b in itertools.combinations(g.columns, 2)]
    assert len(var) == 9 and len(cov) == 9
    value = np.mean(cov) / np.mean(var)
    assert value == pytest.approx(rho["unrounded"], abs=5e-6)
    assert round(value, 3) == rho["value"]


def test_budget_arithmetic():
    b, d = P["budget"], P["design"]
    s = d["secondary_df_vs_sf"]
    assert s["start_design_runs"] == d["nested_sizes_runs"][0]
    assert s["adaptive_blocks"] * s["block_runs"] <= b["adaptive_cap_runs"]
    assert s["checkpoints_blocks"] == list(range(s["adaptive_blocks"] + 1))
    assert s["total_runs"] == s["repeats"] * 2 * s["adaptive_blocks"] * s["block_runs"]
    assert s["repeats"] == d["repeats"]
    initial_direct = 12 * 3 * b["direct_initial_seeds_per_config"]
    assert (b["direct_total_runs"] - initial_direct) % b["block_runs"] == 0
    blocks = b["direct_checkpoints_blocks"]
    assert blocks[-1] == (b["direct_total_runs"] - initial_direct) // b["block_runs"]
    assert d["ds_checkpoints_runs"] == [initial_direct + 3 * k for k in blocks]


def test_compute_plan_under_ceiling():
    c = P["compute_plan_cpu_hours"]
    hours = 172.4 / 3600
    total = sum(v for k, v in c.items()
                if k not in ("seconds_per_run_measured", "ceiling", "target"))
    assert total <= c["ceiling"]
    assert total == pytest.approx(c["target"], abs=0.5)
    assert c["audit"] == pytest.approx(720 * c["seconds_per_run_measured"] / 3600, abs=0.1)
    assert c["new_design_repeats"] == pytest.approx(P["design"]["new_repeat_runs"] * hours, abs=0.1)
    assert c["df_vs_sf"] == pytest.approx(
        P["design"]["secondary_df_vs_sf"]["total_runs"] * hours, abs=0.1)


def test_research_manifest_hash_matches_committed_file():
    path = ROOT / "manifests" / "research_p10000_b3285.csv"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == P["partitions"]["research_manifest_sha256"]
    assert digest == hashlib.sha256(
        design.research_manifest(10000, 3285).to_csv(index=False, lineterminator="\n")
        .encode()).hexdigest()
