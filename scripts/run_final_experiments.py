import os, json, csv, time, shutil
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np

from src.experiments import CONFIGURATIONS, evaluate
from src.environment import Environment
from src.agent_q_learning import QLearningAgent

OUT = "final_results_20261130"
EPISODES = 10000
EVAL_EPISODES = 30
SEEDS = [0, 1, 2]


def safe_name(label):
    return label.lower().replace(" ", "_").replace(",", "").replace("-", "_")


def run_one(task):
    label, seed = task
    reward_mode, state_representation = CONFIGURATIONS[label]
    run_dir = os.path.join(OUT, "results", safe_name(label), "seed_" + str(seed))
    os.makedirs(run_dir, exist_ok=True)
    t0 = time.perf_counter()
    env = Environment(reward_mode=reward_mode)
    try:
        agent = QLearningAgent(
            env,
            state_representation=state_representation,
            alpha=0.1,
            gamma=0.99,
            epsilon_start=0.1,
            seed=seed,
        )
        train_scores = list(agent.train(episodes=EPISODES, seed=seed))
        eval_scores = []
        eval_steps = []
        for episode in range(EVAL_EPISODES):
            observation, _ = env.reset(seed=10000 + seed * 1000 + episode)
            steps = 0
            while True:
                observation, _, terminated, truncated, info = env.step(agent.evaluate_action(observation))
                steps += 1
                if terminated or truncated:
                    eval_scores.append(int(info["score"]))
                    eval_steps.append(int(steps))
                    break
        video_path = None
        if seed == 0:
            video_dir = os.path.join(OUT, "videos", safe_name(label), "seed_0")
            os.makedirs(video_dir, exist_ok=True)
            evaluate(
                agent.evaluate_action,
                reward_mode=reward_mode,
                episodes=1,
                seed=10000,
                render=False,
                video_folder=video_dir,
                video_prefix="agent",
                video_episodes=1,
            )
            mp4s = [os.path.join(video_dir, f) for f in os.listdir(video_dir) if f.endswith(".mp4")]
            if mp4s:
                video_path = mp4s[0]
        elapsed = time.perf_counter() - t0
        result = {
            "configuration": label,
            "reward_mode": reward_mode,
            "state_representation": state_representation,
            "seed": int(seed),
            "training_episodes": EPISODES,
            "evaluation_episodes": EVAL_EPISODES,
            "training_time_seconds": round(elapsed, 3),
            "evaluation_score_mean": float(np.mean(eval_scores)),
            "evaluation_score_best": int(np.max(eval_scores)),
            "evaluation_score_median": float(np.median(eval_scores)),
            "evaluation_score_std": float(np.std(eval_scores)),
            "survival_steps_mean": float(np.mean(eval_steps)),
            "survival_steps_best": int(np.max(eval_steps)),
            "survival_steps_median": float(np.median(eval_steps)),
            "survival_steps_std": float(np.std(eval_steps)),
            "pipes_passed_mean": float(np.mean(eval_scores)),
            "pipes_passed_best": int(np.max(eval_scores)),
            "training_score_mean_last_500": float(np.mean(train_scores[-500:])),
            "training_score_best": int(np.max(train_scores)),
            "video_path": video_path,
            "training_scores": train_scores,
            "evaluation_scores": eval_scores,
            "evaluation_survival_steps": eval_steps,
        }
        with open(os.path.join(run_dir, "metrics.json"), "w") as f:
            json.dump(result, f, indent=2)
        return result
    finally:
        env.close()


def write_outputs(results):
    os.makedirs(os.path.join(OUT, "results"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "figures"), exist_ok=True)
    with open(os.path.join(OUT, "results", "seed_metrics.json"), "w") as f:
        json.dump(results, f, indent=2)
    fields = [k for k in results[0] if k not in ("training_scores", "evaluation_scores", "evaluation_survival_steps")]
    with open(os.path.join(OUT, "results", "seed_metrics.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in results:
            writer.writerow({k: row.get(k) for k in fields})
    summaries = []
    for label in CONFIGURATIONS:
        rows = [r for r in results if r["configuration"] == label]
        summaries.append({
            "configuration": label,
            "seeds": ",".join(str(r["seed"]) for r in rows),
            "training_episodes": EPISODES,
            "evaluation_episodes_per_seed": EVAL_EPISODES,
            "evaluation_score_mean_across_seeds": float(np.mean([r["evaluation_score_mean"] for r in rows])),
            "evaluation_score_best_across_seeds": int(np.max([r["evaluation_score_best"] for r in rows])),
            "evaluation_score_median_across_seeds": float(np.median([r["evaluation_score_mean"] for r in rows])),
            "evaluation_score_std_across_seeds": float(np.std([r["evaluation_score_mean"] for r in rows])),
            "survival_steps_mean_across_seeds": float(np.mean([r["survival_steps_mean"] for r in rows])),
            "pipes_passed_mean_across_seeds": float(np.mean([r["pipes_passed_mean"] for r in rows])),
            "training_time_seconds_mean": float(np.mean([r["training_time_seconds"] for r in rows])),
        })
    with open(os.path.join(OUT, "results", "configuration_summary.json"), "w") as f:
        json.dump(summaries, f, indent=2)
    with open(os.path.join(OUT, "results", "configuration_summary.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)
    best = max(summaries, key=lambda x: x["evaluation_score_mean_across_seeds"])
    weaker = min(summaries, key=lambda x: x["evaluation_score_mean_across_seeds"])
    best_video = next((r.get("video_path") for r in results if r["configuration"] == best["configuration"] and r["seed"] == 0), None)
    weaker_video = next((r.get("video_path") for r in results if r["configuration"] == weaker["configuration"] and r["seed"] == 0), None)
    if best_video and os.path.exists(best_video):
        shutil.copy2(best_video, os.path.join(OUT, "videos", "best_agent.mp4"))
    if weaker_video and os.path.exists(weaker_video):
        shutil.copy2(weaker_video, os.path.join(OUT, "videos", "weaker_agent.mp4"))
    manifest = {
        "training_episodes": EPISODES,
        "evaluation_episodes_per_seed": EVAL_EPISODES,
        "seeds": SEEDS,
        "best_configuration": best["configuration"],
        "weaker_configuration": weaker["configuration"],
        "video_files": ["videos/best_agent.mp4", "videos/weaker_agent.mp4"],
        "configuration_summary": summaries,
    }
    with open(os.path.join(OUT, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.figure(figsize=(10, 6))
        for label in CONFIGURATIONS:
            rows = [r for r in results if r["configuration"] == label]
            n = min(len(r["training_scores"]) for r in rows)
            curve = np.mean([r["training_scores"][:n] for r in rows], axis=0)
            window = 200
            smooth = np.convolve(curve, np.ones(window) / window, mode="valid")
            plt.plot(np.arange(window, n + 1), smooth, label=label)
        plt.xlabel("Training episode")
        plt.ylabel("Mean score (200-episode moving average)")
        plt.title("Final Flappy Bird training curves")
        plt.legend()
        plt.tight_layout()
        plt.savefig(os.path.join(OUT, "figures", "learning_curves.png"), dpi=160)
        plt.close()
        plt.figure(figsize=(9, 5))
        names = [s["configuration"] for s in summaries]
        values = [s["evaluation_score_mean_across_seeds"] for s in summaries]
        plt.bar(range(len(names)), values)
        plt.xticks(range(len(names)), names, rotation=15, ha="right")
        plt.ylabel("Mean evaluation score")
        plt.title("Final configuration comparison")
        plt.tight_layout()
        plt.savefig(os.path.join(OUT, "figures", "configuration_comparison.png"), dpi=160)
        plt.close()
    except Exception as exc:
        manifest["plotting_error"] = repr(exc)
        with open(os.path.join(OUT, "manifest.json"), "w") as f:
            json.dump(manifest, f, indent=2)


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "results"), exist_ok=True)
    tasks = [(label, seed) for label in CONFIGURATIONS for seed in SEEDS]
    results = []
    with ProcessPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(run_one, task) for task in tasks]
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            print(json.dumps({k: result[k] for k in ["configuration", "seed", "evaluation_score_mean", "survival_steps_mean", "training_time_seconds"]}), flush=True)
    results.sort(key=lambda r: (list(CONFIGURATIONS).index(r["configuration"]), r["seed"]))
    write_outputs(results)
    print(json.dumps({"status": "complete", "output": OUT}, indent=2), flush=True)
