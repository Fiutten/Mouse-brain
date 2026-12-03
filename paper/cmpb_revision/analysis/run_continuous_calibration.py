from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "continuous_calibration"
FIG = ROOT / "figures"
OUT.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)


def corr(a: np.ndarray, b: np.ndarray) -> float:
    aa = a.ravel(); bb = b.ravel()
    sa = aa.std(); sb = bb.std()
    if sa == 0 or sb == 0:
        return 0.0
    return float(np.corrcoef(aa, bb)[0, 1])


def corr_batch(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    X=A.reshape((A.shape[0],-1)).astype(float)
    y=b.ravel().astype(float)
    X=X-X.mean(axis=1,keepdims=True)
    y=y-y.mean()
    den=np.linalg.norm(X,axis=1)*np.linalg.norm(y)
    num=X@y
    return np.divide(num,den,out=np.zeros_like(num,dtype=float),where=den>0)


def make_template(n_regions: int, n_time: int, latency_step: float, amplitude_step: float) -> np.ndarray:
    time = np.linspace(0.0, 1.0, n_time)
    arr = np.zeros((n_time, n_regions), dtype=float)
    for r in range(n_regions):
        center = 0.25 + latency_step * r
        amp = 1.0 + amplitude_step * r
        width = 0.006
        arr[:, r] = amp * np.exp(-((time - center) ** 2) / width)
    return arr


def pair_latency_fraction(template: np.ndarray) -> float:
    lat = np.argmax(template, axis=0)
    d = np.abs(lat[:, None] - lat[None, :])
    mask = np.triu(np.ones_like(d, dtype=bool), k=1)
    return float(np.mean(d[mask] >= 1))


def criterion_pass(value: float, threshold: float, direction: str = "gt") -> bool:
    if direction == "gt": return value > threshold
    if direction == "gte": return value >= threshold
    if direction == "lt": return value < threshold
    if direction == "lte": return value <= threshold
    raise ValueError(direction)


def norm_score(value: float, threshold: float, direction: str = "gt") -> float:
    passed = criterion_pass(value, threshold, direction)
    if threshold == 0:
        return 1.0 if passed else 0.0
    if direction in {"gt", "gte"}:
        return float(max(0.0, min(1.0, value / threshold)))
    if value <= 0:
        return 1.0 if passed else 0.0
    return float(max(0.0, min(1.0, threshold / value)))


def evaluate_gaussian_case(*, seed: int, n_sessions: int, observation_noise: float,
                           latency_step: float, amplitude_step: float,
                           candidate_topology_strength: float = 1.0,
                           n_regions: int = 6, n_time: int = 24,
                           split_noise_ratio: float = 0.5,
                           prediction_noise_ratio: float = 0.25,
                           n_null: int = 200, n_perm: int = 100) -> Dict:
    rng = np.random.default_rng(seed)
    template = make_template(n_regions, n_time, latency_step, amplitude_step)
    sessions = np.stack([template + rng.normal(0, observation_noise, template.shape) for _ in range(n_sessions)])
    split_noise = observation_noise * split_noise_ratio
    odd = sessions + rng.normal(0, split_noise, sessions.shape)
    even = sessions + rng.normal(0, split_noise, sessions.shape)
    reference = sessions.mean(axis=0)

    repro = np.asarray([corr(s, reference) for s in sessions])
    split = np.asarray([corr(a, b) for a, b in zip(odd, even)])
    # Null per session: region label permutations.
    frac_above = []
    for sess in sessions:
        perms=np.stack([sess[:, rng.permutation(n_regions)] for _ in range(n_null)])
        null_vals=corr_batch(perms,reference)
        frac_above.append(corr(sess, reference) > np.quantile(null_vals,0.95))
    frac_above=float(np.mean(frac_above))

    disconnected = make_template(n_regions, n_time, 0.0, 0.0)
    candidate_template = disconnected + candidate_topology_strength * (template - disconnected)
    true_prediction = candidate_template + rng.normal(0, observation_noise * prediction_noise_ratio, template.shape)
    true_scores = np.asarray([corr(true_prediction, s) for s in sessions])
    disc_scores = np.asarray([corr(disconnected, s) for s in sessions])
    preds=np.stack([true_prediction[:, rng.permutation(n_regions)] for _ in range(n_perm)])
    perm_medians=np.asarray([np.median(corr_batch(sessions,pred)) for pred in preds])

    latency_fraction = pair_latency_fraction(template)
    criteria = {
        "reproducibility": [
            (float(np.median(repro)), 0.70, "gt"),
            (float(np.median(split)), 0.80, "gt"),
            (frac_above, 0.50, "gte"),
        ],
        "topology": [
            (float(np.median(true_scores) - np.median(perm_medians)), 0.05, "gt"),
            (float(np.mean(np.median(true_scores) > perm_medians)), 0.95, "gte"),
            (float(np.median(true_scores) - np.median(disc_scores)), 0.05, "gt"),
        ],
        "direction": [
            (latency_fraction, 0.50, "gte"),
            (latency_fraction, 0.25, "gte"),
        ],
    }
    block_pass = {b: all(criterion_pass(*c) for c in cs) for b, cs in criteria.items()}
    block_score = {b: float(np.mean([norm_score(*c) for c in cs])) for b, cs in criteria.items()}
    return {
        "passed": bool(all(block_pass.values())),
        "mis": float(np.mean(list(block_score.values()))),
        "blocks": block_pass,
        "block_scores": block_score,
        "stats": {
            "median_repro": float(np.median(repro)),
            "median_split": float(np.median(split)),
            "fraction_above_null": frac_above,
            "topology_minus_perm": float(np.median(true_scores) - np.median(perm_medians)),
            "topology_perm_fraction": float(np.mean(np.median(true_scores) > perm_medians)),
            "topology_minus_disconnected": float(np.median(true_scores) - np.median(disc_scores)),
            "latency_fraction": latency_fraction,
        },
    }


# ---------------- Independent stochastic state-space / VAR generator ----------------

def stable_matrix(kind: str, n: int = 6, strength: float = 0.32) -> Tuple[np.ndarray, np.ndarray]:
    A = np.zeros((n, n), dtype=float)
    B = np.zeros(n, dtype=float)
    if kind in {"directed_chain", "direction_without_topology"}:
        for i in range(n - 1):
            A[i + 1, i] = strength
        np.fill_diagonal(A, 0.18)
        B[0] = 1.0
    elif kind == "undirected_topology":
        for i in range(n - 1):
            A[i + 1, i] = strength
            A[i, i + 1] = strength
        np.fill_diagonal(A, 0.18)
        B[0] = 1.0
    elif kind == "common_drive":
        np.fill_diagonal(A, 0.05)
        B[:] = 1.0
    else:
        raise ValueError(kind)
    # Safe normalization if needed.
    rho = max(abs(np.linalg.eigvals(A))) if np.any(A) else 0.0
    if rho >= 0.92:
        A *= 0.92 / float(rho)
    return A, B


def simulate_var_sessions(kind: str, seed: int, n_sessions: int, noise: float,
                          n_time: int = 60, n_regions: int = 6) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    A, B = stable_matrix(kind, n_regions)
    u = np.zeros(n_time, dtype=float)
    # Smooth, repeated exogenous stimulus with a strong onset and a weaker second event.
    u[3:10] = np.linspace(0.4, 1.0, 7)
    u[10:18] = np.linspace(1.0, 0.2, 8)
    u[30:36] = 0.5
    sessions = []
    for _ in range(n_sessions):
        x = np.zeros((n_time, n_regions), dtype=float)
        x[0] = rng.normal(0, noise, n_regions)
        for t in range(1, n_time):
            x[t] = A @ x[t-1] + B * u[t] + rng.normal(0, noise, n_regions)
        sessions.append(x)
    return np.stack(sessions), A, B, u


def predict_var(session: np.ndarray, A: np.ndarray, B: np.ndarray, u: np.ndarray) -> np.ndarray:
    pred=np.empty_like(session)
    pred[0]=session[0]
    pred[1:]=session[:-1] @ A.T + u[1:,None]*B[None,:]
    return pred


def evaluate_var_case(kind: str, *, seed: int, n_sessions: int, noise: float,
                      n_perm: int = 100) -> Dict:
    rng = np.random.default_rng(seed + 100000)
    sessions, A_true, B, u = simulate_var_sessions(kind, seed, n_sessions, noise)
    reference = sessions.mean(axis=0)
    # Reproducibility uses session-to-template and split perturbation correlation.
    repro = np.asarray([corr(s, reference) for s in sessions])
    odd = sessions + rng.normal(0, noise * 0.5, sessions.shape)
    even = sessions + rng.normal(0, noise * 0.5, sessions.shape)
    split = np.asarray([corr(a,b) for a,b in zip(odd,even)])
    null_flags=[]
    for sess in sessions:
        perms=np.stack([sess[:, rng.permutation(sess.shape[1])] for _ in range(100)])
        null=corr_batch(perms,reference)
        null_flags.append(corr(sess,reference)>np.quantile(null,0.95))
    frac_above=float(np.mean(null_flags))

    # The evaluated topology candidate is deliberately disconnected in the direction-without-topology case.
    A_candidate = np.zeros_like(A_true) if kind == "direction_without_topology" else A_true.copy()
    A_disconnected = np.zeros_like(A_true)
    candidate_scores=[]; disc_scores=[]; trans_scores=[]
    for s in sessions:
        candidate_scores.append(corr(predict_var(s,A_candidate,B,u)[1:], s[1:]))
        disc_scores.append(corr(predict_var(s,A_disconnected,B,u)[1:], s[1:]))
        trans_scores.append(corr(predict_var(s,A_true.T,B,u)[1:], s[1:]))
    candidate_scores=np.asarray(candidate_scores); disc_scores=np.asarray(disc_scores); trans_scores=np.asarray(trans_scores)

    perm_scores=[]
    for _ in range(n_perm):
        p=rng.permutation(A_candidate.shape[0])
        Ap=A_candidate[np.ix_(p,p)]
        perm_scores.append(np.median([corr(predict_var(s,Ap,B,u)[1:], s[1:]) for s in sessions]))
    perm_scores=np.asarray(perm_scores)

    # Data-derived direction statistic on true directed edges. For symmetric/common-drive systems it should not pass.
    edge_pairs=np.argwhere((np.abs(A_true)>1e-12) & (~np.eye(A_true.shape[0],dtype=bool)))
    orientation=[]
    if len(edge_pairs):
        mean_s=reference
        for target, source in edge_pairs:
            f=corr(mean_s[:-1,source], mean_s[1:,target])
            r=corr(mean_s[:-1,target], mean_s[1:,source])
            orientation.append(f>r)
        orient_frac=float(np.mean(orientation))
    else:
        orient_frac=0.0
    true_minus_trans=float(np.median([corr(predict_var(s,A_true,B,u)[1:],s[1:]) for s in sessions]) - np.median(trans_scores))

    criteria={
        "reproducibility":[
            (float(np.median(repro)),0.70,"gt"),
            (float(np.median(split)),0.80,"gt"),
            (frac_above,0.50,"gte"),
        ],
        "topology":[
            (float(np.median(candidate_scores)-np.median(perm_scores)),0.05,"gt"),
            (float(np.mean(np.median(candidate_scores)>perm_scores)),0.95,"gte"),
            (float(np.median(candidate_scores)-np.median(disc_scores)),0.05,"gt"),
        ],
        "direction":[
            (true_minus_trans,0.02,"gt"),
            (orient_frac,0.75,"gte"),
        ],
    }
    block_pass={b:all(criterion_pass(*c) for c in cs) for b,cs in criteria.items()}
    block_score={b:float(np.mean([norm_score(*c) for c in cs])) for b,cs in criteria.items()}
    return {
        "passed":bool(all(block_pass.values())),
        "mis":float(np.mean(list(block_score.values()))),
        "blocks":block_pass,
        "block_scores":block_score,
        "stats":{
            "median_repro":float(np.median(repro)),
            "median_split":float(np.median(split)),
            "fraction_above_null":frac_above,
            "candidate_minus_perm":float(np.median(candidate_scores)-np.median(perm_scores)),
            "candidate_perm_fraction":float(np.mean(np.median(candidate_scores)>perm_scores)),
            "candidate_minus_disconnected":float(np.median(candidate_scores)-np.median(disc_scores)),
            "true_minus_transpose":true_minus_trans,
            "orientation_fraction":orient_frac,
        }
    }


def aggregate(rows: List[Dict], keys: List[str]) -> List[Dict]:
    groups={}
    for row in rows:
        k=tuple(row[x] for x in keys)
        groups.setdefault(k,[]).append(row)
    out=[]
    for k, vals in groups.items():
        d={key:val for key,val in zip(keys,k)}
        d["n_runs"]=len(vals)
        d["pass_rate"]=float(np.mean([v["passed"] for v in vals]))
        d["mean_mis"]=float(np.mean([v["mis"] for v in vals]))
        for b in ("reproducibility","topology","direction"):
            d[f"{b}_pass_rate"]=float(np.mean([v["blocks"][b] for v in vals]))
        out.append(d)
    return out




def _gaussian_task(task: Dict) -> Dict:
    meta = {k: v for k, v in task.items() if k not in {"kwargs"}}
    return {**meta, **evaluate_gaussian_case(**task["kwargs"])}


def _state_space_task(task: Dict) -> Dict:
    meta = {k: v for k, v in task.items() if k not in {"kwargs"}}
    kwargs = dict(task["kwargs"])
    scenario = kwargs.pop("scenario")
    return {**meta, **evaluate_var_case(scenario, **kwargs)}

def run():
    """Execute the full synthetic calibration extension and write reproducible artefacts."""
    seeds = list(range(200, 212))
    n_null = 200
    n_perm = 100

    # Surface A: complete mechanism across observation noise and sample size.
    sample_sizes = [8, 12, 24, 36]
    noises = [0.04, 0.08, 0.16, 0.24, 0.32, 0.48, 0.64]
    operating_tasks = []
    for n in sample_sizes:
        for sig in noises:
            for seed in seeds:
                operating_tasks.append({
                    "n_sessions": n, "noise": sig, "seed": seed,
                    "kwargs": dict(seed=seed, n_sessions=n, observation_noise=sig,
                                   latency_step=0.08, amplitude_step=0.25,
                                   candidate_topology_strength=1.0,
                                   n_null=n_null, n_perm=n_perm),
                })

    # Surface B: jointly vary directional separation and topology-candidate strength.
    latency_steps = [0.0, 0.01, 0.02, 0.04, 0.06, 0.08]
    topology_strengths = [0.0, 0.10, 0.25, 0.50, 0.75, 1.00]
    strength_tasks = []
    for latency_step in latency_steps:
        for alpha in topology_strengths:
            for seed in seeds:
                strength_tasks.append({
                    "latency_step": latency_step, "topology_strength": alpha, "seed": seed,
                    "kwargs": dict(seed=seed, n_sessions=24, observation_noise=0.08,
                                   latency_step=latency_step, amplitude_step=0.25,
                                   candidate_topology_strength=alpha,
                                   n_null=n_null, n_perm=n_perm),
                })

    # Second generator family: stochastic linear state-space dynamics.
    scenarios = ["directed_chain", "common_drive", "undirected_topology", "direction_without_topology"]
    var_noises = [0.05, 0.15, 0.30]
    var_samples = [8, 16, 24]
    state_tasks = []
    for scenario in scenarios:
        for sig in var_noises:
            for n in var_samples:
                for seed in seeds:
                    state_tasks.append({
                        "scenario": scenario, "noise": sig, "n_sessions": n, "seed": seed,
                        "complete_truth": scenario == "directed_chain",
                        "kwargs": dict(scenario=scenario, seed=seed, n_sessions=n, noise=sig, n_perm=n_perm),
                    })

    # Each run owns its RNG and seed, so task-level parallelism does not change numerical results.
    from concurrent.futures import ProcessPoolExecutor
    import os
    workers = max(1, min(8, os.cpu_count() or 1))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        operating = list(pool.map(_gaussian_task, operating_tasks, chunksize=4))
        strength = list(pool.map(_gaussian_task, strength_tasks, chunksize=4))
        state_space = list(pool.map(_state_space_task, state_tasks, chunksize=4))

    payload = {
        "design": {
            "seeds": seeds,
            "gaussian_operating_surface": {
                "sample_sizes": sample_sizes,
                "noise": noises,
                "latency_step": 0.08,
                "amplitude_step": 0.25,
                "candidate_topology_strength": 1.0,
            },
            "gaussian_strength_surface": {
                "latency_steps": latency_steps,
                "candidate_topology_strengths": topology_strengths,
                "amplitude_step": 0.25,
                "n_sessions": 24,
                "noise": 0.08,
            },
            "state_space_generator": {
                "scenarios": scenarios,
                "sample_sizes": var_samples,
                "noise": var_noises,
                "topology_effect_threshold": 0.05,
                "direction_effect_threshold": 0.02,
                "orientation_fraction_threshold": 0.75,
            },
            "monte_carlo": {
                "null_per_session": n_null,
                "topology_permutations": n_perm,
            },
            "note": (
                "The same declared thresholds are used across all conditions within "
                "each generator family; there is no condition-specific retuning."
            ),
        },
        "operating_surface": aggregate(operating, ["n_sessions", "noise"]),
        "strength_surface": aggregate(strength, ["latency_step", "topology_strength"]),
        "state_space_generator": aggregate(
            state_space, ["scenario", "n_sessions", "noise", "complete_truth"]
        ),
        "raw": {
            "operating": operating,
            "strength": strength,
            "state_space_generator": state_space,
        },
    }

    nonzero_both = [
        row for row in strength
        if row["latency_step"] > 0 and row["topology_strength"] > 0
    ]
    no_direction = [row for row in strength if row["latency_step"] == 0]
    no_topology = [
        row for row in strength
        if row["topology_strength"] == 0 and row["latency_step"] > 0
    ]
    complete_state = [row for row in state_space if row["complete_truth"]]
    incomplete_state = [row for row in state_space if not row["complete_truth"]]

    payload["summary"] = {
        "gaussian_operating_runs": len(operating),
        "gaussian_strength_runs": len(strength),
        "state_space_runs": len(state_space),
        "total_extension_runs": len(operating) + len(strength) + len(state_space),
        "operating_complete_passes": sum(row["passed"] for row in operating),
        "operating_complete_runs": len(operating),
        "strength_no_direction_admission_rate": float(np.mean([row["passed"] for row in no_direction])),
        "strength_no_topology_candidate_admission_rate": float(np.mean([row["passed"] for row in no_topology])),
        "strength_nonzero_both_admission_rate": float(np.mean([row["passed"] for row in nonzero_both])),
        "state_space_directed_chain_admission_rate": float(np.mean([row["passed"] for row in complete_state])),
        "state_space_incomplete_false_admission_rate": float(np.mean([row["passed"] for row in incomplete_state])),
        "state_space_directed_chain_passes": sum(row["passed"] for row in complete_state),
        "state_space_directed_chain_runs": len(complete_state),
        "state_space_incomplete_passes": sum(row["passed"] for row in incomplete_state),
        "state_space_incomplete_runs": len(incomplete_state),
    }

    (OUT / "continuous_calibration.json").write_text(json.dumps(payload, indent=2))

    import csv
    for name, rows in [
        ("operating_surface", payload["operating_surface"]),
        ("strength_surface", payload["strength_surface"]),
        ("state_space_generator", payload["state_space_generator"]),
    ]:
        with (OUT / f"{name}.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    # Separate figures (no subplots) for publication readability.
    import matplotlib.pyplot as plt

    matrix = np.zeros((len(noises), len(sample_sizes)))
    lookup = {(row["noise"], row["n_sessions"]): row["pass_rate"] for row in payload["operating_surface"]}
    for i, sig in enumerate(noises):
        for j, n in enumerate(sample_sizes):
            matrix[i, j] = lookup[(sig, n)]
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    im = ax.imshow(matrix, origin="lower", aspect="auto", vmin=0, vmax=1)
    ax.set_xticks(range(len(sample_sizes)), sample_sizes)
    ax.set_yticks(range(len(noises)), noises)
    ax.set_xlabel("Number of sessions")
    ax.set_ylabel("Observation-noise standard deviation")
    ax.set_title("Complete-mechanism admission rate across sample size and noise")
    fig.colorbar(im, ax=ax, label="Admission rate")
    fig.tight_layout()
    fig.savefig(FIG / "continuous_operating_surface.pdf")
    fig.savefig(FIG / "continuous_operating_surface.png", dpi=300)
    plt.close(fig)

    matrix = np.zeros((len(latency_steps), len(topology_strengths)))
    lookup = {
        (row["latency_step"], row["topology_strength"]): row["pass_rate"]
        for row in payload["strength_surface"]
    }
    for i, latency_step in enumerate(latency_steps):
        for j, alpha in enumerate(topology_strengths):
            matrix[i, j] = lookup[(latency_step, alpha)]
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    im = ax.imshow(matrix, origin="lower", aspect="auto", vmin=0, vmax=1)
    ax.set_xticks(range(len(topology_strengths)), topology_strengths)
    ax.set_yticks(range(len(latency_steps)), latency_steps)
    ax.set_xlabel("Candidate topology strength $\\alpha$")
    ax.set_ylabel("Per-region latency increment")
    ax.set_title("Admission surface across topology-candidate and direction strength")
    fig.colorbar(im, ax=ax, label="Admission rate")
    fig.tight_layout()
    fig.savefig(FIG / "continuous_strength_surface.pdf")
    fig.savefig(FIG / "continuous_strength_surface.png", dpi=300)
    plt.close(fig)

    scenario_rates = []
    for scenario in scenarios:
        subset = [row for row in state_space if row["scenario"] == scenario]
        scenario_rates.append((scenario, float(np.mean([row["passed"] for row in subset]))))
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.bar([item[0] for item in scenario_rates], [item[1] for item in scenario_rates])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Admission rate")
    ax.set_title("Second state-space generator: claim admission")
    ax.tick_params(axis="x", rotation=20)
    fig.tight_layout()
    fig.savefig(FIG / "state_space_admission.pdf")
    fig.savefig(FIG / "state_space_admission.png", dpi=300)
    plt.close(fig)

    print(json.dumps(payload["summary"], indent=2))
    return payload


if __name__ == "__main__":
    run()
