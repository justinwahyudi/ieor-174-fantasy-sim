"""Validate the weekly simulation against exact theory on the real-data league.

Run:  python -m fantasy_experiment.validate_model --week-start 2026-01-12 --week-end 2026-01-18

Simulates every player in data/rosters.csv once (n = config.N_SIM, one rng)
and compares the simulated mean and SD of each weekly total with the exact
values from model.weekly_theory (which includes the clip at 0). Does the same
for each team's points-pick lineup (top k by expected points), whose theory
SD is sqrt(sum of player variances) because players are independent.

z = (simulated mean - theory mean) / (theory SD / sqrt(n)). If the simulation
is right, z is roughly standard normal, so about 5% of |z| exceed 1.96.

Saves outputs/validation_players.csv and outputs/validation_lineups.csv.
"""
import argparse
import math

import numpy as np
import pandas as pd

from . import config
from .lineups import top_k_by_expected
from .model import simulate_weekly_totals, weekly_theory
from .run_exp1 import add_common_args, build_inputs, check_args


def compare(sim, mean_t, sd_t, n):
    m, s = float(sim.mean()), float(sim.std(ddof=1))
    return {"Sim_Mean": m, "Theory_Mean": mean_t, "Sim_SD": s, "Theory_SD": sd_t,
            "Z_Mean": (m - mean_t) / (sd_t / math.sqrt(n)) if sd_t > 0 else 0.0,
            "SD_Rel_Error": s / sd_t - 1 if sd_t > 0 else 0.0}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(p)
    args = check_args(p, p.parse_args(argv))
    players, rosters = build_inputs(args)
    n, k = args.n, args.starters

    totals = simulate_weekly_totals(players, n, np.random.default_rng(args.seed))
    theory = weekly_theory(players)
    no_clip = weekly_theory(players, clip_at_zero=False)

    prow = []
    for name in players["Player"]:
        t = theory.loc[name]
        prow.append({"Player": name, **compare(totals[name], t.Theory_Mean, t.Theory_SD, n)})
    pdf = pd.DataFrame(prow).merge(rosters[["Team", "Player"]], on="Player")
    pdf["Clip_Effect"] = pdf["Theory_Mean"] - pdf["Player"].map(no_clip["Theory_Mean"])

    lrow = []
    for team in sorted(rosters["Team"].unique()):
        lineup = top_k_by_expected(players[players["Player"].isin(
            rosters.loc[rosters["Team"] == team, "Player"])], k)
        sim = sum(totals[x] for x in lineup)
        mean_t = float(theory.loc[lineup, "Theory_Mean"].sum())
        sd_t = math.sqrt(float((theory.loc[lineup, "Theory_SD"] ** 2).sum()))
        lrow.append({"Team": team, "Starters": k, **compare(sim, mean_t, sd_t, n)})
    ldf = pd.DataFrame(lrow)

    config.OUTPUT_DIR.mkdir(exist_ok=True)
    pdf.to_csv(config.OUTPUT_DIR / "validation_players.csv", index=False)
    ldf.to_csv(config.OUTPUT_DIR / "validation_lineups.csv", index=False)

    over = int((pdf["Z_Mean"].abs() > 1.96).sum())
    print(f"n={n}, seed={args.seed}, {len(pdf)} players, {len(ldf)} lineups of {k}")
    print(f"Players: |z| > 1.96 for {over} of {len(pdf)} ({over / len(pdf):.1%}; expect about 5%); "
          f"max |z| {pdf['Z_Mean'].abs().max():.2f}; "
          f"max |SD rel. error| {pdf['SD_Rel_Error'].abs().max():.2%}; "
          f"clip at 0 adds at most {pdf['Clip_Effect'].max():.3f} pts to a weekly mean")
    print("\nPoints-pick lineups:")
    print(ldf.round(3).to_string(index=False))
    print("\nSaved outputs/validation_players.csv and outputs/validation_lineups.csv")


if __name__ == "__main__":
    main()
