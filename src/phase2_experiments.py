#!/usr/bin/env python3
"""Phase 2 experiments for the CS 654 Flappy Bird project.

Runs real experiments against the existing environment and Q-learning agent.
Outputs per-seed metrics, 95% confidence intervals, CSV/JSON summaries, and plots.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import time
from collections import deque
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence

import numpy as np

from src import agent_q_learning as aq
from src import flappy_bird_env as fbe
from src.agent_q_learning import QLearningAgent

BASE_DISCRETIZE = aq.discretize
from src.flappy_bird_env import FlappyBirdEnv
from src.environment import Environment

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except Exception:
    plt = None

try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
except Exception:
    torch = None


CONFIGS = {
    "baseline": {"label": "sparse_basic", "state": "basic", "reward": "none"},
    "reduced_state": {"label": "sparse_reduced_expanded", "state": "reduced_expanded", "reward": "none"},
    "shaping_distance": {"label": "shaped_distance", "state": "basic", "reward": "distance"},
    "shaping_survival": {"label": "shaped_survival", "state": "basic", "reward": "survival"},
    "shaping_balanced": {"label": "shaped_balanced", "state": "basic", "reward": "balanced"},
    "robustness": {"label": "baseline_robustness", "state": "basic", "reward": "none"},
    "dqn": {"label": "dqn_baseline", "state": "continuous", "reward": "none"},
}


@dataclass
class EpisodeRecord:
    config: str
    seed: int
    training_episodes: int
    evaluation_episodes: int
    evaluation_score_mean: float
    evaluation_score_best: float
    evaluation_score_median: float
    evaluation_score_std: float
    survival_steps_mean: float
    pipes_passed_mean: float
    training_time_seconds: float
    q_states: int | None = None
    evaluation_score_samples: List[float] | None = None
    learning_curve: List[float] | None = None
    robustness: Dict[str, Dict[str, float]] | None = None


class RewardWrapper:
    """Adds an experiment-only shaping term to the unchanged sparse environment."""

    def __init__(self, env: FlappyBirdEnv, variant: str):
        self.env = env
        self.variant = variant
        self.action_space = env.action_space
        self.observation_space = env.observation_space
        self._last_obs = None

    def get_action_space(self):
        return self.env.get_action_space()

    def reset(self, **kwargs):
        obs, info = self.env.reset(**kwargs)
        self._last_obs = np.asarray(obs, dtype=np.float32)
        return obs, info

    def step(self, action):
        previous = self._last_obs
        obs, reward, terminated, truncated, info = self.env.step(action)
        obs_arr = np.asarray(obs, dtype=np.float32)
        if previous is not None:
            distance_scale = max(1.0, float(fbe.GAP))
            progress = (abs(float(previous[0]) - float(previous[3])) - abs(float(obs_arr[0]) - float(obs_arr[3]))) / distance_scale
            if self.variant in {"distance", "balanced"}:
                reward += 0.05 * progress
            if self.variant in {"survival", "balanced"}:
                reward += 0.005
        self._last_obs = obs_arr
        return obs, reward, terminated, truncated, info

    def close(self):
        return self.env.close()


def reduced_expanded_discretize(observation, state_representation="reduced_expanded"):
    """Coarser four-field state designed to reduce table sparsity."""
    bird_y, bird_velocity, distance, gap_y, following_gap_y = observation
    if state_representation == "basic":
        return BASE_DISCRETIZE(observation, "basic")
    if state_representation not in {"reduced_expanded", "expanded_reduced"}:
        return BASE_DISCRETIZE(observation, state_representation)
    return (
        int(distance // 15),
        int(np.clip(float(bird_y) - float(gap_y), -150, 150) // 15),
        int(np.clip(float(bird_velocity), -10, 10) // 2),
        int(np.clip(float(following_gap_y) - float(gap_y), -200, 200) // 50),
    )


@contextmanager
def patched_discretizer(state_name: str):
    original = aq.discretize
    if state_name == "reduced_expanded":
        aq.discretize = reduced_expanded_discretize
    try:
        yield
    finally:
        aq.discretize = original


@contextmanager
def patched_environment(**changes):
    original = {name: getattr(fbe, name) for name in changes}
    for name, value in changes.items():
        setattr(fbe, name, value)
    try:
        yield
    finally:
        for name, value in original.items():
            setattr(fbe, name, value)


def make_env(reward_variant="none", max_steps=3000, render_mode=None):
    base = Environment(reward_mode="sparse", max_steps=max_steps, render_mode=render_mode)
    return base if reward_variant == "none" else RewardWrapper(base, reward_variant)


def episode_stats(info, env):
    score = float(info.get("score", getattr(env, "score", 0)))
    inner = env
    while hasattr(inner, "env"):
        inner = inner.env
    steps = float(info.get("steps", getattr(inner, "steps", 0)))
    return score, steps


def evaluate_tabular(agent, env, episodes, seed):
    scores, survivals = [], []
    for i in range(episodes):
        obs, _ = env.reset(seed=int(seed * 100000 + i))
        info = {}
        while True:
            action = agent.make_action(obs, test=True)
            obs, _, terminated, truncated, info = env.step(action)
            if terminated or truncated:
                break
        score, steps = episode_stats(info, env)
        scores.append(score)
        survivals.append(steps)
    return scores, survivals


def make_summary(records: Sequence[EpisodeRecord]) -> Dict[str, Any]:
    grouped: Dict[str, List[EpisodeRecord]] = {}
    for record in records:
        grouped.setdefault(record.config, []).append(record)
    summary = {}
    for config, rows in grouped.items():
        def vals(attr):
            return np.asarray([float(getattr(row, attr)) for row in rows], dtype=float)
        out = {"config": config, "seeds": [row.seed for row in rows], "n_seeds": len(rows)}
        for metric in ["evaluation_score_mean", "evaluation_score_best", "evaluation_score_median", "evaluation_score_std", "survival_steps_mean", "pipes_passed_mean", "training_time_seconds"]:
            data = vals(metric)
            mean = float(np.mean(data))
            sd = float(np.std(data, ddof=1)) if len(data) > 1 else 0.0
            ci = float(1.96 * sd / math.sqrt(len(data))) if len(data) > 1 else 0.0
            out[metric] = {"mean": mean, "std_across_seeds": sd, "ci95_half_width": ci, "low": mean - ci, "high": mean + ci}
        summary[config] = out
    return summary


def save_outputs(out_dir: Path, records: Sequence[EpisodeRecord], curves: Dict[str, List[float]], summary: Dict[str, Any]):
    out_dir.mkdir(parents=True, exist_ok=True)
    serial_records = [asdict(r) for r in records]
    (out_dir / "per_seed_results.json").write_text(json.dumps(serial_records, indent=2))
    (out_dir / "summary_with_95ci.json").write_text(json.dumps(summary, indent=2))
    with (out_dir / "per_seed_results.csv").open("w", newline="") as handle:
        fields = ["config", "seed", "training_episodes", "evaluation_episodes", "evaluation_score_mean", "evaluation_score_best", "evaluation_score_median", "evaluation_score_std", "survival_steps_mean", "pipes_passed_mean", "training_time_seconds", "q_states"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in serial_records:
            writer.writerow({field: row.get(field) for field in fields})
    with (out_dir / "summary.csv").open("w", newline="") as handle:
        fields = ["config", "n_seeds", "metric", "mean", "std_across_seeds", "ci95_half_width", "low", "high"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for config, data in summary.items():
            for metric, values in data.items():
                if isinstance(values, dict) and "mean" in values:
                    writer.writerow({"config": config, "n_seeds": data["n_seeds"], "metric": metric, **values})
    if plt is not None and curves:
        plt.figure(figsize=(11, 6))
        for label, curve in curves.items():
            if curve:
                window = max(1, min(200, len(curve) // 20))
                smooth = np.convolve(curve, np.ones(window) / window, mode="valid")
                plt.plot(np.arange(len(smooth)) + window, smooth, label=label)
        plt.xlabel("Training episode")
        plt.ylabel("Moving average training score")
        plt.title("Phase 2 learning curves")
        plt.legend()
        plt.tight_layout()
        plt.savefig(out_dir / "phase2_learning_curves.png", dpi=160)
        plt.close()
        names, means, lows, highs = [], [], [], []
        for config, data in summary.items():
            names.append(config)
            means.append(data["evaluation_score_mean"]["mean"])
            lows.append(data["evaluation_score_mean"]["low"])
            highs.append(data["evaluation_score_mean"]["high"])
        plt.figure(figsize=(10, 5))
        x = np.arange(len(names))
        plt.bar(x, means, yerr=[np.asarray(means)-np.asarray(lows), np.asarray(highs)-np.asarray(means)], capsize=5)
        plt.xticks(x, names, rotation=25, ha="right")
        plt.ylabel("Mean evaluation score")
        plt.title("Phase 2 configuration comparison with 95% CIs")
        plt.tight_layout()
        plt.savefig(out_dir / "phase2_configuration_comparison.png", dpi=160)
        plt.close()


def train_tabular(config_name, seed, episodes, eval_episodes, max_steps):
    spec = CONFIGS[config_name]
    with patched_discretizer(spec["state"]):
        env = make_env(spec["reward"], max_steps=max_steps)
        agent = QLearningAgent(env=env, state_representation=("basic" if spec["state"] == "basic" else "expanded"), seed=seed)
        start = time.perf_counter()
        scores = agent.train(episodes=episodes, seed=seed)
        train_time = time.perf_counter() - start
        eval_scores, survivals = evaluate_tabular(agent, env, eval_episodes, seed + 7919)
        q_states = len(agent.q_values)
        env.close()
    return EpisodeRecord(
        config=config_name, seed=seed, training_episodes=episodes, evaluation_episodes=eval_episodes,
        evaluation_score_mean=float(np.mean(eval_scores)), evaluation_score_best=float(np.max(eval_scores)),
        evaluation_score_median=float(np.median(eval_scores)), evaluation_score_std=float(np.std(eval_scores)),
        survival_steps_mean=float(np.mean(survivals)), pipes_passed_mean=float(np.mean(eval_scores)),
        training_time_seconds=float(train_time), q_states=q_states,
        evaluation_score_samples=[float(x) for x in eval_scores], learning_curve=[float(x) for x in scores],
    ), agent


def robustness_eval(agent, seeds, eval_episodes, max_steps):
    rows = {}
    for name, changes in {
        "default": {},
        "narrow_gap": {"GAP": 105},
        "wider_pipe_spacing": {"PIPE_SPACING": 175},
        "stronger_gravity": {"GRAVITY": -8.0},
    }.items():
        with patched_environment(**changes):
            env = make_env("none", max_steps=max_steps)
            scores, survivals = evaluate_tabular(agent, env, eval_episodes, 10000 + sum(ord(c) for c in name))
            env.close()
        rows[name] = {"score_mean": float(np.mean(scores)), "score_std": float(np.std(scores)), "survival_steps_mean": float(np.mean(survivals))}
    return rows


class Net(nn.Module if torch is not None else object):
    def __init__(self, n_actions):
        if torch is None:
            return
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(5, 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, n_actions))
    def forward(self, x):
        return self.layers(x)


def norm_obs(obs):
    x = np.asarray(obs, dtype=np.float32).copy()
    x[0] /= max(1.0, float(fbe.HEIGHT)); x[1] /= 10.0; x[2] /= max(1.0, float(fbe.WIDTH)); x[3] /= max(1.0, float(fbe.HEIGHT)); x[4] /= max(1.0, float(fbe.HEIGHT))
    return x


def train_dqn(seed, episodes, eval_episodes, max_steps):
    if torch is None:
        raise RuntimeError("PyTorch is not installed; DQN was not run")
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    env = make_env("none", max_steps=max_steps)
    n_actions = env.get_action_space().n
    online, target = Net(n_actions), Net(n_actions)
    target.load_state_dict(online.state_dict()); target.eval()
    optimizer = optim.Adam(online.parameters(), lr=1e-3)
    replay = deque(maxlen=20000)
    gamma, batch_size, learn_start = 0.99, 64, 500
    epsilon_start, epsilon_end = 1.0, 0.05
    total_steps = 0; scores = []
    start = time.perf_counter()
    for episode in range(episodes):
        obs, _ = env.reset(seed=seed * 100000 + episode)
        episode_score = 0.0
        while True:
            frac = min(1.0, episode / max(1, episodes * 0.7))
            epsilon = epsilon_start + frac * (epsilon_end - epsilon_start)
            if np.random.random() < epsilon:
                action = int(np.random.randint(n_actions))
            else:
                with torch.no_grad():
                    action = int(torch.argmax(online(torch.tensor(norm_obs(obs)).unsqueeze(0))).item())
            next_obs, reward, terminated, truncated, info = env.step(action)
            replay.append((norm_obs(obs), action, float(reward), norm_obs(next_obs), bool(terminated or truncated)))
            obs = next_obs; episode_score = float(info.get("score", episode_score)); total_steps += 1
            if len(replay) >= max(batch_size, learn_start):
                batch = random.sample(replay, batch_size)
                states = torch.tensor(np.asarray([b[0] for b in batch]), dtype=torch.float32)
                actions = torch.tensor([b[1] for b in batch], dtype=torch.int64).unsqueeze(1)
                rewards = torch.tensor([b[2] for b in batch], dtype=torch.float32)
                next_states = torch.tensor(np.asarray([b[3] for b in batch]), dtype=torch.float32)
                dones = torch.tensor([b[4] for b in batch], dtype=torch.float32)
                q = online(states).gather(1, actions).squeeze(1)
                with torch.no_grad():
                    target_q = rewards + gamma * (1.0 - dones) * target(next_states).max(1).values
                loss = nn.functional.smooth_l1_loss(q, target_q)
                optimizer.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(online.parameters(), 5.0); optimizer.step()
                if total_steps % 500 == 0:
                    target.load_state_dict(online.state_dict())
            if terminated or truncated:
                break
        scores.append(episode_score)
    train_time = time.perf_counter() - start
    eval_scores, survivals = [], []
    online.eval()
    for i in range(eval_episodes):
        obs, _ = env.reset(seed=seed * 100000 + 500000 + i); info = {}
        while True:
            with torch.no_grad():
                action = int(torch.argmax(online(torch.tensor(norm_obs(obs)).unsqueeze(0))).item())
            obs, _, terminated, truncated, info = env.step(action)
            if terminated or truncated: break
        eval_scores.append(float(info.get("score", getattr(env, "score", 0))))
        inner = env
        while hasattr(inner, "env"):
            inner = inner.env
        survivals.append(float(info.get("steps", getattr(inner, "steps", 0))))
    env.close()
    return EpisodeRecord(
        config="dqn", seed=seed, training_episodes=episodes, evaluation_episodes=eval_episodes,
        evaluation_score_mean=float(np.mean(eval_scores)), evaluation_score_best=float(np.max(eval_scores)),
        evaluation_score_median=float(np.median(eval_scores)), evaluation_score_std=float(np.std(eval_scores)),
        survival_steps_mean=float(np.mean(survivals)), pipes_passed_mean=float(np.mean(eval_scores)),
        training_time_seconds=float(train_time), q_states=None,
        evaluation_score_samples=[float(x) for x in eval_scores], learning_curve=[float(x) for x in scores],
    )


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--configs", nargs="+", default=["baseline", "reduced_state", "shaping_distance", "shaping_survival", "shaping_balanced", "robustness", "dqn"], choices=list(CONFIGS) + ["all"])
    parser.add_argument("--episodes", type=int, default=3000)
    parser.add_argument("--dqn-episodes", type=int, default=1500)
    parser.add_argument("--eval-episodes", type=int, default=20)
    parser.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2, 3, 4])
    parser.add_argument("--max-steps", type=int, default=3000)
    parser.add_argument("--output-dir", default="phase2_results")
    parser.add_argument("--skip-dqn", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    configs = list(CONFIGS) if "all" in args.configs else list(dict.fromkeys(args.configs))
    if args.skip_dqn and "dqn" in configs: configs.remove("dqn")
    out_dir = Path(args.output_dir)
    records: List[EpisodeRecord] = []; curves: Dict[str, List[float]] = {}
    for config in configs:
        if config == "robustness":
            continue
        for seed in args.seeds:
            print(f"START config={config} seed={seed}", flush=True)
            if config == "dqn":
                record = train_dqn(seed, args.dqn_episodes, args.eval_episodes, args.max_steps)
                agent = None
            else:
                record, agent = train_tabular(config, seed, args.episodes, args.eval_episodes, args.max_steps)
            records.append(record); curves[f"{config}_seed{seed}"] = record.learning_curve or []
            print(f"DONE config={config} seed={seed} eval_mean={record.evaluation_score_mean:.3f} states={record.q_states} time={record.training_time_seconds:.1f}s", flush=True)
            if config == "baseline" and seed == args.seeds[0] and "robustness" in configs:
                record.robustness = robustness_eval(agent, args.seeds, args.eval_episodes, args.max_steps)
                (out_dir / "robustness_results.json").parent.mkdir(parents=True, exist_ok=True)
                (out_dir / "robustness_results.json").write_text(json.dumps(record.robustness, indent=2))
                print(f"ROBUSTNESS {json.dumps(record.robustness)}", flush=True)
    summary = make_summary(records)
    save_outputs(out_dir, records, curves, summary)
    (out_dir / "experiment_manifest.json").write_text(json.dumps({"configs": configs, "seeds": args.seeds, "episodes": args.episodes, "dqn_episodes": args.dqn_episodes, "eval_episodes": args.eval_episodes, "max_steps": args.max_steps, "note": "All values are from real runs in the JupyterHub environment."}, indent=2))
    print(f"SAVED {out_dir}", flush=True)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
