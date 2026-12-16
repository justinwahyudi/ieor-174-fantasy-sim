"""Reproducibility spot check: re-run saved results from scratch and compare exactly.

  A. Experiment 1, league 1: the original evaluator (multileague.run_league), the
     first child of default_rng(42), same inputs as run_exp1_leagues (Jan 12-18).
     Compared with the League == 1 rows of outputs/exp1_leagues_detail.csv.
  B. Sensitivity SD x 1.5: the full 50-league command
     `python -m fantasy_experiment.run_exp1_variant --tag repro_sd150 --sd-mult 1.5 --workers 6`
     run in a subprocess. Its detail and summary are compared with
     outputs/variant_sd150_{detail,summary}.csv (all columns except Tag), then moved
     out of outputs/ to data/derived/repro/.

Each fresh frame goes through the same CSV write/read as the saved file, then
is compared cell by cell with exact equality (no tolerance).

Run:  python -m fantasy_experiment.repro_check [--skip-a] [--skip-b]
Saves outputs/repro_check.csv.
"""
import argparse
import shutil
import subprocess
import sys
import time

import numpy as np
import pandas as pd

from . import config
from .data_prep import attach_schedule, load_gamelog, player_estimates
from .multileague import run_league

OUT = config.OUTPUT_DIR
SCRATCH = config.OUTPUT_DIR.parent / "data" / "derived" / "repro"


def compare(fresh, saved, name, drop=()):
    """Exact comparison after aligning columns. Returns a result row."""
    fresh = fresh.drop(columns=[c for c in drop if c in fresh], errors="ignore").reset_index(drop=True)
    saved = saved.drop(columns=[c for c in drop if c in saved], errors="ignore").reset_index(drop=True)
    same_shape = fresh.shape == saved.shape and list(fresh.columns) == list(saved.columns)
    mismatched_cells, max_abs = 0, 0.0
    if same_shape:
        for c in saved.columns:
            a, b = fresh[c], saved[c]
            eq = (a == b) | (a.isna() & b.isna())
            mismatched_cells += int((~eq).sum())
            if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b) and (~eq).any():
                max_abs = max(max_abs, float((a - b).abs().max()))
    return {"Check": name, "Rows": len(saved), "Columns": saved.shape[1], "Same_Shape_And_Columns": same_shape,
            "Mismatched_Cells": mismatched_cells if same_shape else None, "Max_Abs_Diff": max_abs,
            "Exact_Match": bool(same_shape and mismatched_cells == 0)}


def roundtrip(df, path):
    df.to_csv(path, index=False)
    return pd.read_csv(path)


def part_a():
    gl = load_gamelog(config.RAW_GAMELOG)
    est = attach_schedule(player_estimates(gl, "2026-01-12"), gl, "2026-01-12", "2026-01-18")
    child = np.random.default_rng(config.SEED).spawn(1)[0]     # == child 0 of spawn(50)
    t0 = time.time()
    fresh = run_league(est, child, tuple(config.STARTERS_COMPARE), config.N_SIM)
    fresh["League"] = 1
    print(f"A: league 1 re-run in {time.time() - t0:.0f}s")
    fresh = roundtrip(fresh, SCRATCH / "exp1_league1_fresh.csv")
    saved = pd.read_csv(OUT / "exp1_leagues_detail.csv")
    saved = saved[saved["League"] == 1]
    fresh = fresh[saved.columns]
    return [compare(fresh, saved, "Experiment 1, league 1 (exp1_leagues_detail.csv, League == 1)")]


def part_b():
    t0 = time.time()
    cmd = [sys.executable, "-m", "fantasy_experiment.run_exp1_variant", "--tag", "repro_sd150",
           "--sd-mult", "1.5", "--workers", "6"]
    subprocess.run(cmd, check=True)
    print(f"B: SD x 1.5 re-run in {time.time() - t0:.0f}s")
    rows = []
    for kind in ("detail", "summary"):
        src = OUT / f"variant_repro_sd150_{kind}.csv"
        dst = SCRATCH / src.name
        shutil.move(src, dst)
        rows.append(compare(pd.read_csv(dst), pd.read_csv(OUT / f"variant_sd150_{kind}.csv"),
                            f"SD x 1.5, all 50 leagues (variant_sd150_{kind}.csv)", drop=("Tag",)))
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--skip-a", action="store_true")
    p.add_argument("--skip-b", action="store_true")
    args = p.parse_args()
    SCRATCH.mkdir(parents=True, exist_ok=True)
    rows = []
    if not args.skip_a:
        rows += part_a()
    if not args.skip_b:
        rows += part_b()
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "repro_check.csv", index=False)
    print(res.to_string(index=False))
    print("Saved outputs/repro_check.csv")


if __name__ == "__main__":
    main()
