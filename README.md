# CS 654 Project 4: Flappy Bird Reinforcement Learning

This repository contains the complete project in two phases.

Phase 1 is the modular tabular Q-learning system, with basic state representations, reward settings, pilot runs, and recorded demonstrations.

Phase 2 contains the extended 20,000-episode experiments, multiple random seeds, confidence intervals, reduced-state tests, reward-shaping comparisons, and the DQN comparison.

## Quick start

From the repository root:

```bash
python -m pip install -r requirements.txt
python main.py --episodes 100 --eval-episodes 10 --seeds 0 --workers 1 --output-dir results/local_smoke --skip-check
```

Record evaluation videos with:

```bash
python main.py --episodes 1000 --eval-episodes 20 --seeds 0 --workers 1 --record-video --video-episodes 5 --video-dir media/videos/local_run --output-dir results/local_video --skip-check
```

Run Phase 2 with:

```bash
python -m src.phase2_experiments --configs baseline reduced_state shaping_distance shaping_distance shaping_survival shaping_balanced robustness dqn --episodes 20000 --dqn-episodes 1500 --eval-episodes 20 --seeds 0 1 2 --output-dir results/phase2/local_run --skip-dqn
```

## Layout

- `main.py`: Phase 1 command-line entry point.
- `src/`: environment, agents, training, plotting, and Phase 2 code.
- `scripts/`: experiment, report, and presentation build scripts.
- `results/phase1/`: pilot, smoke, progress, and video-run outputs.
- `results/phase2/`: extended runs, aggregates, smoke tests, and logs.
- `figures/`: Phase 1 charts.
- `media/videos/`: recorded demonstrations.
- `media/evidence_frames/`: report screenshots.
- `reports/progress/`: Stage 2 report.
- `reports/final/`: final DOCX and PDF report.
- `presentation/`: final slide deck.
- `assets/`: setup images.
- `docs/`: project notes.

Use the CSV and JSON files in `results/phase2/` as the source of reported measurements. The final comparison uses fixed configurations, multiple seeds, held-out evaluation episodes, and 95% confidence intervals.