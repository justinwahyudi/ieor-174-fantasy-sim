"""Task 2: is the player model stationary, and does it matter?

Run (after run_final.sh has produced the variant_* outputs; the drift part needs only the game log):
    python -m fantasy_experiment.run_nonstationarity            # everything available
    python -m fantasy_experiment.run_nonstationarity --drift-only

(a) Drift test: each player's games before Jan 12, 2026 split into first and
    second half; Welch t-test of fantasy points per game; share of players with
    p < 0.05, also after Benjamini-Hochberg. Players: the 97 drafted in at least
    one of the 50 leagues (main) and the full draft pool (>= 25 games).
(b) Recency estimators (last 15 games, EWMA half-life 10 games) vs the
    full-season estimator in Experiment 1 (same leagues, same week): share of
    decisions where the picks differ and held-out gain; and how often the
    ESTIMATOR changes the points pick.
(c) Backtest, Jan 19-25, 2026 (estimates use only games before Jan 19):
    predicted P(win) vs real outcomes (Brier score, calibration table),
    predicted lineup totals vs real totals (MAE, 90% interval coverage), and
    the same for every drafted player's weekly total.

Saves outputs/ns_*.csv and outputs/ns_drift.png, outputs/ns_backtest.png.
"""
import argparse

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402
from .data_prep import attach_schedule, load_gamelog, player_estimates  # noqa: E402
from .estimators import ESTIMATORS, drift_test  # noqa: E402
from .model import simulate_weekly_totals, weekly_theory  # noqa: E402
from .stats_utils import cluster_bootstrap  # noqa: E402
from .variants import actual_week_points  # noqa: E402

OUT = config.OUTPUT_DIR
KEYS = ["League", "Starters", "Team_X", "Team_Y"]
EST_COLORS = {"season": "#2a78d6", "last15": "#eb6834", "ewma10": "#1a9e77"}
SURFACE, INK, INK_2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
CUTOFF, BT_START, BT_END = "2026-01-12", "2026-01-19", "2026-01-25"


def _style(ax):
    ax.set_facecolor(SURFACE)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, labelsize=8.5, length=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def drift_part(gl):
    drafted = pd.read_csv(OUT / "leagues_player_counts.csv")["Player"]
    pool = player_estimates(gl, CUTOFF).query("GP >= 25")["Player"]
    rows, tables = [], {}
    for name, players in (("drafted", drafted), ("pool", pool)):
        d = drift_test(gl, CUTOFF, players)
        tables[name] = d
        rows.append({"Players": name, "N": len(d), "Share_p_lt_05": d["Sig"].mean(),
                     "N_p_lt_05": int(d["Sig"].sum()), "Share_BH_lt_05": d["Sig_BH"].mean(),
                     "N_BH_lt_05": int(d["Sig_BH"].sum()),
                     "Expected_Share_If_Stationary": 0.05,
                     "Share_Second_Half_Higher": (d["Diff"] > 0).mean(),
                     "Mean_Diff": d["Diff"].mean(), "Median_Abs_Diff": d["Diff"].abs().median(),
                     "Median_GP": d["GP"].median()})
    tables["drafted"].sort_values("p").to_csv(OUT / "ns_drift_players.csv", index=False)
    tables["pool"].sort_values("p").to_csv(OUT / "ns_drift_pool.csv", index=False)
    summ = pd.DataFrame(rows)
    summ.to_csv(OUT / "ns_drift_summary.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), facecolor=SURFACE)
    d = tables["drafted"]
    axes[0].hist(d["p"], bins=np.linspace(0, 1, 21), color="#2a78d6", edgecolor=SURFACE)
    axes[0].axhline(len(d) / 20, color=INK_2, lw=1, ls="--")
    axes[0].text(0.98, len(d) / 20, " expected if stationary", ha="right", va="bottom", fontsize=8, color=INK_2)
    axes[0].set_title("Drift test p-values, 97 drafted players", loc="left", fontsize=11, color=INK)
    axes[0].set_xlabel("p-value (Welch t, first vs second half of games before Jan 12)", fontsize=9, color=INK_2)
    axes[0].set_ylabel("Players", fontsize=9, color=INK_2)
    order = d.sort_values("Diff")
    colors = np.where(order["Sig_BH"], "#d6338a", np.where(order["Sig"], "#eb6834", "#c3c2b7"))
    axes[1].barh(np.arange(len(order)), order["Diff"], color=colors, height=0.8)
    axes[1].axvline(0, color=INK_2, lw=0.8)
    axes[1].set_yticks([])
    axes[1].set_title("Change in fantasy points per game, second minus first half", loc="left",
                      fontsize=11, color=INK)
    axes[1].set_xlabel("Points per game (orange: p < 0.05; pink: also BH p < 0.05)", fontsize=9, color=INK_2)
    for ax in axes:
        _style(ax)
    fig.tight_layout()
    fig.savefig(OUT / "ns_drift.png", dpi=200, facecolor=SURFACE)
    plt.close(fig)
    return summ


def load_detail(tag):
    if tag == "exp1":
        return pd.read_csv(OUT / "exp1_leagues_detail.csv").assign(Tag="exp1", Estimator="season")
    return pd.read_csv(OUT / f"variant_{tag}_detail.csv")


def recency_part(rng):
    runs = {"season": ("exp1", "exp1_leagues_summary.csv"),
            "last15": ("last15", "variant_last15_summary.csv"),
            "ewma10": ("ewma10", "variant_ewma10_summary.csv")}
    rows, details = [], {}
    for est, (tag, summ_file) in runs.items():
        s = pd.read_csv(OUT / summ_file)
        details[est] = load_detail(tag).set_index(KEYS).sort_index()
        for r in s.itertuples():
            rows.append({"Estimator": est, "Starters": r.Starters, "Decisions": r.Decisions,
                         "Differ": r.Differ, "Share_Differ": r.Share_Differ,
                         "Share_Differ_CI_low": r.Share_Differ_CI_low, "Share_Differ_CI_high": r.Share_Differ_CI_high,
                         "Gain_All": r.Gain_All, "Gain_All_CI_low": r.Gain_All_CI_low,
                         "Gain_All_CI_high": r.Gain_All_CI_high, "Gain_When_Differ": r.Gain_When_Differ,
                         "Gain_When_Differ_CI_low": r.Gain_When_Differ_CI_low,
                         "Gain_When_Differ_CI_high": r.Gain_When_Differ_CI_high})
    comp = pd.DataFrame(rows)
    comp.to_csv(OUT / "ns_recency_exp1.csv", index=False)

    # how often does the estimator itself change the lineup? (points pick and win-prob pick)
    base = details["season"]
    rows = []
    for est in ("last15", "ewma10"):
        d = details[est]
        for k in sorted(base.index.get_level_values("Starters").unique()):
            b, e = base.xs(k, level="Starters"), d.xs(k, level="Starters")
            e = e.loc[b.index]
            df = pd.DataFrame({"League": b.index.get_level_values("League"),
                               "Pts_Changed": (b["Best_Pts"] != e["Best_Pts"]).astype(float).to_numpy(),
                               "Pwin_Changed": (b["Best_Pwin"] != e["Best_Pwin"]).astype(float).to_numpy(),
                               "Opp_Changed": (b["Opp_Lineup"] != e["Opp_Lineup"]).astype(float).to_numpy()})
            row = {"Estimator": est, "Starters": k, "Decisions": len(df)}
            for col in ("Pts_Changed", "Pwin_Changed", "Opp_Changed"):
                m, lo, hi = cluster_bootstrap(df, "League", col, rng=rng)
                row.update({f"Share_{col}": m, f"Share_{col}_CI_low": lo, f"Share_{col}_CI_high": hi})
            rows.append(row)
    ch = pd.DataFrame(rows)
    ch.to_csv(OUT / "ns_estimator_changes_pick.csv", index=False)

    # the largest held-out gains per estimator and k, with the players swapped
    top = []
    for est, d in details.items():
        dd = d.reset_index()
        for k, g in dd[dd["Differ"]].groupby("Starters"):
            for r in g.nlargest(10, "Holdout_Gain").itertuples():
                pts, pw = set(r.Best_Pts.split(", ")), set(r.Best_Pwin.split(", "))
                top.append({"Estimator": est, "Starters": k, "League": r.League, "Team_X": r.Team_X,
                            "Team_Y": r.Team_Y, "Holdout_P_win_pts_pick": r.Holdout_P_win_pts_pick,
                            "Holdout_Gain": r.Holdout_Gain, "Benched_By_Pwin": "; ".join(sorted(pts - pw)),
                            "Started_By_Pwin": "; ".join(sorted(pw - pts))})
    pd.DataFrame(top).to_csv(OUT / "ns_recency_top_gains.csv", index=False)
    return comp, ch


def estimates_table(gl):
    """Mean, SD and availability of every drafted player under each estimator (cutoff Jan 12)."""
    drafted = pd.read_csv(OUT / "leagues_player_counts.csv")["Player"]
    frames = []
    for name, fn in ESTIMATORS.items():
        e = fn(gl, CUTOFF).set_index("Player").loc[drafted, ["Mean_PPG", "Std_PPG", "Avail"]]
        frames.append(e.add_suffix("_" + name))
    t = pd.concat(frames, axis=1).reset_index()
    t.to_csv(OUT / "ns_estimates_drafted.csv", index=False)
    rows = []
    for name in ("last15", "ewma10"):
        for v in ("Mean_PPG", "Std_PPG", "Avail"):
            diff = t[f"{v}_{name}"] - t[f"{v}_season"]
            rows.append({"Estimator": name, "Input": v, "Mean_Season": t[f"{v}_season"].mean(),
                         "Mean_Estimator": t[f"{v}_{name}"].mean(), "Mean_Abs_Diff": diff.abs().mean(),
                         "Max_Abs_Diff": diff.abs().max(), "Corr_With_Season": t[f"{v}_{name}"].corr(t[f"{v}_season"])})
    pd.DataFrame(rows).to_csv(OUT / "ns_estimates_summary.csv", index=False)
    return pd.DataFrame(rows)


def brier_rows(d, est):
    rows = []
    for k, g in d.groupby("Starters"):
        for pick, pcol, ycol in (("points pick", "Holdout_P_win_pts_pick", "Actual_Win_Pts"),
                                 ("win-prob pick", "Holdout_P_win_best", "Actual_Win_Pwin")):
            p, y = g[pcol], g[ycol]
            rows.append({"Estimator": est, "Starters": k, "Pick": pick, "Decisions": len(g),
                         "Brier": float(((p - y) ** 2).mean()),
                         "Brier_Coin_Flip": float(((0.5 - y) ** 2).mean()),
                         "Mean_Predicted": float(p.mean()), "Actual_Win_Rate": float(y.mean())})
    return rows


def calib_rows(d, est, edges=(0, 0.2, 0.4, 0.6, 0.8, 1.0)):
    rows = []
    for k, g in d.groupby("Starters"):
        b = pd.cut(g["Holdout_P_win_pts_pick"], list(edges), include_lowest=True)
        for interval, gg in g.groupby(b, observed=True):
            rows.append({"Estimator": est, "Starters": k, "Bin": f"{interval.left:.1f}-{interval.right:.1f}",
                         "Decisions": len(gg), "Mean_Predicted": gg["Holdout_P_win_pts_pick"].mean(),
                         "Actual_Win_Rate": gg["Actual_Win_Pts"].mean(),
                         "Distinct_X_Lineups": gg.reset_index()[["League", "Best_Pts"]].drop_duplicates().shape[0]})
    return rows


def totals_rows(d, est):
    rows = []
    for k, g in d.reset_index().groupby("Starters"):
        u = g.drop_duplicates(["League", "Team_X"])      # each team's points pick once per league
        err = u["Pred_Mean_Pts"] - u["Actual_Pts"]
        cover = (u["Actual_Pts"] >= u["Pred_Q05_Pts"]) & (u["Actual_Pts"] <= u["Pred_Q95_Pts"])
        rows.append({"Estimator": est, "Starters": k, "Team_Lineups": len(u),
                     "Distinct_Lineups": u["Best_Pts"].nunique(),
                     "MAE": float(err.abs().mean()), "Bias_Pred_Minus_Actual": float(err.mean()),
                     "Coverage_90": float(cover.mean()),
                     "Mean_Actual": float(u["Actual_Pts"].mean()), "Mean_Predicted": float(u["Pred_Mean_Pts"].mean())})
    return rows


def player_backtest(gl, rng, n):
    """Every drafted player's predicted weekly total (Jan 19-25) vs his real total, per estimator."""
    drafted = pd.read_csv(OUT / "leagues_player_counts.csv")["Player"]
    actual = actual_week_points(gl, BT_START, BT_END)
    rows, per = [], []
    for est_name, fn in ESTIMATORS.items():
        est = attach_schedule(fn(gl, BT_START), gl, BT_START, BT_END)
        est = est[est["Player"].isin(drafted)].reset_index(drop=True)
        th = weekly_theory(est)
        sims = simulate_weekly_totals(est, n, rng)
        for r in est.itertuples():
            q05, q95 = np.quantile(sims[r.Player], [0.05, 0.95])
            a = actual.get(r.Player, 0.0)
            per.append({"Estimator": est_name, "Player": r.Player, "Games": r.Games,
                        "Pred_Mean": th.loc[r.Player, "Theory_Mean"], "Pred_SD": th.loc[r.Player, "Theory_SD"],
                        "Q05": q05, "Q95": q95, "Actual": a, "Covered": q05 <= a <= q95})
    per = pd.DataFrame(per)
    per["Abs_Err"] = (per["Pred_Mean"] - per["Actual"]).abs()
    per["Z"] = (per["Actual"] - per["Pred_Mean"]) / per["Pred_SD"]
    base = per[per.Estimator == "season"].set_index("Player")["Abs_Err"]
    for est_name, g in per.groupby("Estimator", sort=False):
        diff = (g.set_index("Player")["Abs_Err"] - base.loc[g["Player"]]).to_numpy()
        idx = rng.integers(0, len(diff), size=(10_000, len(diff)))
        lo, hi = np.percentile(diff[idx].mean(1), [2.5, 97.5])
        rows.append({"Estimator": est_name, "Players": len(g), "MAE": g["Abs_Err"].mean(),
                     "MAE_Minus_Season": diff.mean(), "MAE_Minus_Season_CI_low": lo,
                     "MAE_Minus_Season_CI_high": hi,
                     "Bias_Pred_Minus_Actual": (g["Pred_Mean"] - g["Actual"]).mean(),
                     "Coverage_90": g["Covered"].mean(), "SD_of_Z": g["Z"].std(ddof=1)})
    return pd.DataFrame(rows), per


def realized_rows(d, est):
    rows = []
    for k, g in d.groupby("Starters"):
        g = g[g["Differ"]]
        rows.append({"Estimator": est, "Starters": k, "Decisions_Differ": len(g),
                     "Pwin_Pick_Won": float(g["Actual_Win_Pwin"].sum()),
                     "Pts_Pick_Won": float(g["Actual_Win_Pts"].sum()),
                     "Pwin_Won_Pts_Lost": int(((g["Actual_Win_Pwin"] == 1) & (g["Actual_Win_Pts"] == 0)).sum()),
                     "Pts_Won_Pwin_Lost": int(((g["Actual_Win_Pts"] == 1) & (g["Actual_Win_Pwin"] == 0)).sum()),
                     "Mean_Predicted_Gain": float(g["Holdout_Gain"].mean()) if len(g) else np.nan})
    return rows


def backtest_part(gl, rng, n):
    brier, calib, totals, realized, summ = [], [], [], [], []
    for est in ("season", "last15", "ewma10"):
        d = load_detail(f"bt_{est}").set_index(KEYS)
        brier += brier_rows(d, est)
        calib += calib_rows(d, est)
        totals += totals_rows(d, est)
        realized += realized_rows(d, est)
        s = pd.read_csv(OUT / f"variant_bt_{est}_summary.csv")
        summ.append(s)
    pd.DataFrame(brier).to_csv(OUT / "ns_backtest_brier.csv", index=False)
    cal = pd.DataFrame(calib)
    cal.to_csv(OUT / "ns_backtest_calibration.csv", index=False)
    pd.DataFrame(totals).to_csv(OUT / "ns_backtest_totals.csv", index=False)
    pd.DataFrame(realized).to_csv(OUT / "ns_backtest_realized.csv", index=False)
    pd.concat(summ).to_csv(OUT / "ns_backtest_exp1_summary.csv", index=False)
    pl, per = player_backtest(gl, rng, n)
    pl.to_csv(OUT / "ns_backtest_players.csv", index=False)
    per.to_csv(OUT / "ns_backtest_players_detail.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), facecolor=SURFACE)
    for ax, k in zip(axes, (10, 5)):
        ax.plot([0, 1], [0, 1], color=MUTED, lw=1, ls="--", zorder=1)
        for est, c in EST_COLORS.items():
            t = cal[(cal.Estimator == est) & (cal.Starters == k)]
            ax.plot(t["Mean_Predicted"], t["Actual_Win_Rate"], "o-", color=c, ms=6, lw=1.4,
                    mec=SURFACE, label=est)
        ax.set_title(f"{k} starters: predicted vs real win rate", loc="left", fontsize=11, color=INK)
        ax.set_xlabel("Predicted P(win) of the points pick (bin mean)", fontsize=9, color=INK_2)
        ax.set_ylabel("Share of decisions actually won", fontsize=9, color=INK_2)
        _style(ax)
    axes[0].legend(frameon=False, fontsize=9, labelcolor=INK_2)
    fig.text(0.01, 0.01, "Backtest Jan 19-25, 2026; 1,500 decisions per lineup size, but all graded on one real "
             "week of the same 97 players, so they are far from independent.", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / "ns_backtest.png", dpi=200, facecolor=SURFACE)
    plt.close(fig)
    return pd.DataFrame(brier), pd.DataFrame(totals), pl


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--drift-only", action="store_true")
    p.add_argument("--no-backtest", action="store_true", help="skip part (c)")
    p.add_argument("--n", type=int, default=config.N_SIM)
    p.add_argument("--seed", type=int, default=config.SEED)
    args = p.parse_args(argv)
    rng = np.random.default_rng(args.seed)
    gl = load_gamelog(config.RAW_GAMELOG)
    with pd.option_context("display.width", 220, "display.max_columns", 30):
        print(drift_part(gl).round(4).to_string(index=False))
        if args.drift_only:
            return
        print(estimates_table(gl).round(3).to_string(index=False))
        comp, ch = recency_part(rng)
        print(comp.round(4).to_string(index=False))
        print(ch.round(4).to_string(index=False))
        if args.no_backtest:
            return
        for t in backtest_part(gl, rng, args.n):
            print(t.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
