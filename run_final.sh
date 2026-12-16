#!/bin/bash
# Final-report runs, in priority order (each about 20 min with 6 workers at n = 200,000).
# Usage: bash run_final.sh   (logs in logs/)
set -e
PY=${PY:-python}
W=${WORKERS:-6}
run() { tag=$1; shift; echo "== $tag $(date)"; $PY -m fantasy_experiment.run_exp1_variant --tag "$tag" --workers "$W" "$@" > "logs/variant_$tag.log" 2>&1; }
mkdir -p logs
# Task 1: correlation (re-creates Experiment 1 and keeps every lineup)
[ -f data/derived/corr_lineups.csv.gz ] || $PY -m fantasy_experiment.run_corr --workers "$W" > logs/run_corr.log 2>&1
# Task 2: non-stationarity (same week, recency estimators) and the Jan 19-25 backtest
run last15 --estimator last15
run ewma10 --estimator ewma10
BT="--week-start 2026-01-19 --week-end 2026-01-25 --actual"
run bt_season --estimator season $BT
run bt_last15 --estimator last15 $BT
run bt_ewma10 --estimator ewma10 $BT
# Task 3: sensitivity (baseline SD x1 / availability x1 = Experiment 1 itself)
run sd075 --sd-mult 0.75
run sd125 --sd-mult 1.25
run sd150 --sd-mult 1.5
run av090 --avail-mult 0.9
run av080 --avail-mult 0.8
# Task 4 (optional): teammate correlation via a shared team-game shock
run rho010 --rho 0.1
run rho020 --rho 0.2
echo "== all done $(date)"
