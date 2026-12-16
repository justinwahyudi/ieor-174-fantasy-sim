"""Convergence on real data, and what common random numbers buy.

Run:  python -m fantasy_experiment.convergence_real      (about 1 min)

Example league (data/rosters.csv, seed-42 draft), week Jan 12-18, 2026, 10
starters. Decision: the ordered pair in outputs/exp1_pairs.csv where the picks
differ and the held-out gain is largest (rule fixed before running this).
For n = 100 ... 1,000,000 (fresh default_rng(42) per n, as in convergence_plot.py):
  - 95% CI half-width of P(win) of the points pick (should fall like 1/sqrt(n));
  - half-width of the PAIRED difference P(win | win-prob pick) - P(win | points pick)
    on common random numbers, vs the half-width if the two lineups had been
    simulated independently: 1.96 * sqrt(se_a^2 + se_b^2).

Saves outputs/convergence_real.csv, outputs/convergence_real_summary.csv, outputs/convergence_real.png.
"""
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402
from .data_prep import attach_schedule, load_gamelog, player_estimates  # noqa: E402
from .lineups import lineup_total, paired_win_diff  # noqa: E402
from .model import simulate_weekly_totals  # noqa: E402
from simulation import estimate_win_prob  # noqa: E402

NS = [100, 300, 1_000, 3_000, 10_000, 30_000, 100_000, 300_000, 1_000_000]
SURFACE, INK, INK_2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9"


def main():
    gl = load_gamelog(config.RAW_GAMELOG)
    est = attach_schedule(player_estimates(gl, "2026-01-12"), gl, "2026-01-12", "2026-01-18")
    rosters = pd.read_csv(config.ROSTERS_CSV)
    players = est[est["Player"].isin(rosters["Player"])].reset_index(drop=True)
    pairs = pd.read_csv(config.OUTPUT_DIR / "exp1_pairs.csv")
    row = pairs[pairs["Differ"]].sort_values("Holdout_Gain", ascending=False).iloc[0]
    a, b, y = row["Best_Pwin"].split(", "), row["Best_Pts"].split(", "), row["Opp_Lineup"].split(", ")

    rows = []
    for n in NS:
        tot = simulate_weekly_totals(players, n, np.random.default_rng(config.SEED))
        opp = lineup_total(tot, y)
        pa, _ = estimate_win_prob(lineup_total(tot, a), opp)
        pb, (lo, hi) = estimate_win_prob(lineup_total(tot, b), opp)
        d, (dlo, dhi) = paired_win_diff(tot, a, b, opp)
        indep = 1.96 * math.sqrt((pa * (1 - pa) + pb * (1 - pb)) / n)
        rows.append({"N": n, "P_pts_pick": pb, "Half_Width_P": (hi - lo) / 2, "Diff": d,
                     "Half_Width_Paired": (dhi - dlo) / 2, "Half_Width_Independent": indep})
    df = pd.DataFrame(rows)
    df["Variance_Ratio_Indep_over_Paired"] = (df["Half_Width_Independent"] / df["Half_Width_Paired"]) ** 2
    slope_p = np.polyfit(np.log(df["N"]), np.log(df["Half_Width_P"]), 1)[0]
    ok = df["Half_Width_Paired"] > 0
    slope_d = np.polyfit(np.log(df.loc[ok, "N"]), np.log(df.loc[ok, "Half_Width_Paired"]), 1)[0]
    big = df[df["N"] >= 10_000]
    summ = pd.DataFrame([{"Team_X": row["Team_X"], "Team_Y": row["Team_Y"], "Starters": config.N_STARTERS,
                          "Slope_P": slope_p, "Slope_Paired_Diff": slope_d, "Expected_Slope": -0.5,
                          "Variance_Ratio_Median_n_ge_10000": big["Variance_Ratio_Indep_over_Paired"].median(),
                          "P_pts_pick_at_1e6": df["P_pts_pick"].iloc[-1], "Diff_at_1e6": df["Diff"].iloc[-1],
                          "Seed": config.SEED}])
    df.to_csv(config.OUTPUT_DIR / "convergence_real.csv", index=False)
    summ.to_csv(config.OUTPUT_DIR / "convergence_real_summary.csv", index=False)

    fig, ax = plt.subplots(figsize=(7.5, 4.6), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    for col, label, color in (("Half_Width_P", "P(win) of the points pick", "#2a78d6"),
                              ("Half_Width_Independent", "Difference, independent runs", "#898781"),
                              ("Half_Width_Paired", "Difference, common random numbers", "#eb6834")):
        ax.plot(df["N"], df[col], marker="o", lw=1.8, color=color, label=label, mec=SURFACE)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Simulated weeks (n)", fontsize=9, color=INK_2)
    ax.set_ylabel("95% CI half-width", fontsize=9, color=INK_2)
    ax.set_title(f"Real data, {row['Team_X']} vs {row['Team_Y']} (Jan 12-18): slope {slope_p:.3f}; "
                 f"CRN cuts variance {summ.iloc[0]['Variance_Ratio_Median_n_ge_10000']:.0f}x",
                 loc="left", fontsize=10.5, color=INK)
    ax.grid(True, which="major", color=GRID, lw=0.6)
    ax.tick_params(colors=MUTED, labelsize=8.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK_2)
    fig.tight_layout()
    fig.savefig(config.OUTPUT_DIR / "convergence_real.png", dpi=200, facecolor=SURFACE)
    plt.close(fig)
    print(df.round(5).to_string(index=False))
    print(summ.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
