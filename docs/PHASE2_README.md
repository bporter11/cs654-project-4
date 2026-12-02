# Phase 2 experiments

This phase adds follow-up experiments for the Flappy Bird reinforcement-learning project. The original files are unchanged; the new runner is in phase2_experiments.py.

## What is included

- Repeated tabular Q-learning runs across multiple random seeds.
- Mean, standard deviation, and 95% confidence intervals across seed-level evaluation means.
- A coarser reduced expanded state to test whether a smaller table keeps useful information.
- Three reward-shaping variants: distance progress, survival bonus, and a balanced combination.
- An optional PyTorch DQN baseline using the same environment and evaluation metrics.
- Robustness evaluation of the baseline policy with a narrower gap, wider pipe spacing, and stronger gravity.
- CSV/JSON summaries and two plots generated from the actual runs.

## Smoke test

    python -m src.phase2_experiments --configs baseline reduced_state shaping_distance --episodes 100 --eval-episodes 5 --seeds 0 --skip-dqn --output-dir phase2_smoke

## Multi-seed Phase 2 run

The runner defaults to a practical cluster-sized run. Increase --episodes to 10000 for the final full-budget experiment.

    python -m src.phase2_experiments --configs baseline reduced_state shaping_distance shaping_survival shaping_balanced robustness dqn --episodes 3000 --dqn-episodes 1500 --eval-episodes 20 --seeds 0 1 2 3 4 --output-dir results/phase2/local_run

Use --skip-dqn if PyTorch is not installed or if only the tabular comparisons are needed.

## Output files

- per_seed_results.csv and per_seed_results.json: raw seed-level metrics.
- summary.csv and summary_with_95ci.json: aggregate results and confidence intervals.
- phase2_learning_curves.png: smoothed training curves.
- phase2_configuration_comparison.png: evaluation means with 95% CI error bars.
- robustness_results.json: changed-environment evaluation of the baseline policy.
- experiment_manifest.json: exact settings used for the run.

All reported values should be copied from these generated files; do not enter synthetic values in the final report.
