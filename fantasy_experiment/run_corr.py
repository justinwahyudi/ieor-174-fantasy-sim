"""Task 1: correlation between expected points and win probability across lineups.

Run:  python -m fantasy_experiment.run_corr --week-start 2026-01-12 --week-end 2026-01-18 --workers 6
      (re-creates the 50 Experiment 1 leagues exactly; ~10 min with 6 workers)
      add --from-cache to skip the simulation and re-analyze data/derived/corr_lineups.csv.gz

Every lineup's exact Mu and Sigma and its simulated P(win) are cached in
data/derived/corr_lineups.csv.gz (2.4M rows, git-ignored). The picks are
checked against outputs/exp1_leagues_detail.csv before anything is saved.

Saves:
  outputs/corr_decisions.csv       one row per decision (3,000): correlations, normal-approx error, probit R^2
  outputs/corr_summary.csv         per k: distribution of each statistic, mean with league-bootstrap CI
  outputs/corr_by_balance.csv      per k and balance bin: mean correlations with league-bootstrap CIs
  outputs/corr_normal_approx.csv   per k: normal-approximation error over all lineups
  outputs/corr_probit.csv          per k: per-decision probit R^2 (median, mean) and pooled FE fits
  outputs/corr_picks_differ.csv    decisions where the picks differ: points given up, change in SD, held-out gain
  outputs/corr_by_balance.png, outputs/corr_example.png
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402
from .correlation import DECISION_KEYS, all_decision_stats, corr_league, pooled_fe_probit  # noqa: E402
from .data_prep import attach_schedule, load_gamelog, player_estimates  # noqa: E402
from .multileague import BALANCE_EDGES, map_leagues  # noqa: E402
from .stats_utils import cluster_bootstrap  # noqa: E402

CACHE = Path("data/derived/corr_lineups.csv.gz")
SERIES = {10: "#2a78d6", 5: "#eb6834"}
SURFACE, INK, INK_2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
BIN_LABELS = [f"{a:.1f}-{b:.1f}" for a, b in zip(BALANCE_EDGES[:-1], BALANCE_EDGES[1:])]


def add_bins(df):
    df = df.copy()
    df["Bin"] = pd.cut(df["Holdout_P_win_pts_pick"], list(BALANCE_EDGES), labels=BIN_LABELS,
                       include_lowest=True).astype(str)
    return df


def boot_mean(df, col, rng):
    d = df[np.isfinite(df[col])]
    return cluster_bootstrap(d, "League", col, rng=rng) if len(d) else (np.nan,) * 3


SUMMARY_STATS = ["Spearman_All", "Kendall_All", "Spearman_Top_sel", "Kendall_Top_sel",
                 "Spearman_Top_eval", "Kendall_Top_eval", "Spearman_Sel_vs_Eval_Top",
                 "Approx_MaxAbsErr", "Approx_MeanAbsErr", "R2_Mu", "R2_Mu_Sigma", "Partial_R2_Sigma"]


def summarize(dec, rng):
    rows = []
    for k, g in dec.groupby("Starters"):
        for col in SUMMARY_STATS:
            v = g[col].dropna()
            m, lo, hi = boot_mean(g, col, rng)
            rows.append({"Starters": k, "Statistic": col, "N": len(v), "N_undefined": int(g[col].isna().sum()),
                         "Mean": m, "Mean_CI_low": lo, "Mean_CI_high": hi, "Median": v.median(),
                         "P10": v.quantile(0.1), "P90": v.quantile(0.9), "Min": v.min(), "Max": v.max()})
    return pd.DataFrame(rows)


def by_balance(dec, rng):
    rows = []
    for (k, b), g in dec.groupby(["Starters", "Bin"]):
        row = {"Starters": k, "Bin": b, "Decisions": len(g), "Differ": int(g["Differ"].sum())}
        for col in ("Spearman_All", "Kendall_All", "Spearman_Top_sel", "Kendall_Top_sel",
                    "Partial_R2_Sigma"):
            m, lo, hi = boot_mean(g, col, rng)
            row.update({col: m, col + "_CI_low": lo, col + "_CI_high": hi,
                        col + "_N_undefined": int(g[col].isna().sum())})
        rows.append(row)
    return pd.DataFrame(rows)


def picks_differ(dec, rng):
    d = dec[dec["Differ"]].copy()
    d["Mu_Given_Up"] = d["Mu_Pts_Pick"] - d["Mu_Pwin_Pick"]
    d["Sigma_Change"] = d["Sigma_Pwin_Pick"] - d["Sigma_Pts_Pick"]
    d["Side"] = np.where(d["Z_Pts_Pick"] < 0, "underdog", "favourite")
    d["Sign_As_Theory"] = np.sign(d["Sigma_Change"]) == -np.sign(d["Z_Pts_Pick"])
    d["Sign_As_Theory"] = d["Sign_As_Theory"].astype(float)
    rows = []
    for k, gk in d.groupby("Starters"):
        for side, g in [("all", gk)] + list(gk.groupby("Side")):
            row = {"Starters": k, "Side": side, "Decisions": len(g)}
            for col in ("Mu_Given_Up", "Sigma_Change", "Holdout_Gain", "Sign_As_Theory"):
                m, lo, hi = boot_mean(g, col, rng)
                row.update({col: m, col + "_CI_low": lo, col + "_CI_high": hi})
            row["Mu_Given_Up_Max"] = g["Mu_Given_Up"].max()
            row["Pwin_Pick_Rank_Pts_Median"] = g["Pwin_Pick_Rank_Pts"].median()
            row["Pwin_Pick_Rank_Pts_Max"] = g["Pwin_Pick_Rank_Pts"].max()
            row["Share_Pwin_Pick_In_Top5_Pts"] = (g["Pwin_Pick_Rank_Pts"] <= 5).mean()
            rows.append(row)
    return pd.DataFrame(rows), d


def plot_by_balance(tab, path):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), facecolor=SURFACE)
    x = np.arange(len(BIN_LABELS))
    panels = [("Spearman_All", "All candidate lineups"),
              ("Spearman_Top_sel", "Top 20 lineups by expected points")]
    for ax, (col, title) in zip(axes, panels):
        ax.set_facecolor(SURFACE)
        for k, off in ((10, -0.08), (5, 0.08)):
            t = tab[tab["Starters"] == k].set_index("Bin").reindex(BIN_LABELS)
            y = t[col].to_numpy()
            ax.plot(x + off, y, color=SERIES[k], lw=1.5, zorder=2)
            ax.errorbar(x + off, y, yerr=[y - t[col + "_CI_low"], t[col + "_CI_high"] - y], fmt="o",
                        ms=7, color=SERIES[k], elinewidth=1.2, capsize=0, mec=SURFACE, mew=1.5,
                        zorder=3, label=f"{k} starters")
        ax.set_title(title, loc="left", fontsize=11, color=INK, pad=10)
        ax.set_ylabel("Mean Spearman correlation,\nexpected points vs P(win)", fontsize=9, color=INK_2)
        ax.set_xticks(x, BIN_LABELS)
        ax.set_xlabel("P(win) of the expected-points lineup", fontsize=9, color=INK_2)
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(colors=MUTED, labelsize=8.5, length=0)
        for side in ("top", "right", "left", "bottom"):
            ax.spines[side].set_visible(False)
    axes[0].legend(frameon=False, fontsize=9, labelcolor=INK_2, loc="lower center")
    fig.text(0.01, 0.01, "1,500 decisions per lineup size (50 leagues x 30 ordered pairs), Jan 12-18, 2026. "
             "Bars: 95% CI, bootstrap over leagues. P(win) from the selection run (n = 200,000).",
             fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)


def plot_example(lineups, dec, path):
    """Mu vs P(win) for the k=10 decision with the largest held-out gain (rule fixed in advance)."""
    cand = dec[(dec["Starters"] == 10) & dec["Differ"]]
    key = cand.loc[cand["Holdout_Gain"].idxmax(), DECISION_KEYS]
    g = lineups
    for c in DECISION_KEYS:
        g = g[g[c] == key[c]]
    fig, ax = plt.subplots(figsize=(7, 4.6), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    sc = ax.scatter(g["Mu"], g["P_sel"], c=g["Sigma"], cmap="viridis", s=14, alpha=0.85, zorder=2)
    for flag, label, color, marker in (("Is_Pts_Pick", "Expected-points pick", "#eb6834", "s"),
                                       ("Is_Pwin_Pick", "Win-probability pick", "#d6338a", "D")):
        r = g[g[flag]].iloc[0]
        ax.scatter([r["Mu"]], [r["P_sel"]], s=90, marker=marker, facecolor="none",
                   edgecolor=color, lw=2, zorder=3, label=f"{label} (SD {r['Sigma']:.1f})")
    cb = fig.colorbar(sc, ax=ax)
    cb.set_label("SD of weekly total", fontsize=9, color=INK_2)
    cb.outline.set_visible(False)
    ax.set_xlabel("Exact expected weekly points of the lineup", fontsize=9, color=INK_2)
    ax.set_ylabel("Simulated P(win)", fontsize=9, color=INK_2)
    row = dec.set_index(DECISION_KEYS).loc[tuple(key)]
    ax.set_title(f"League {key['League']}, {key['Team_X']} vs {key['Team_Y']}, 10 starters: "
                 f"{len(g)} lineups, Spearman {row['Spearman_All']:.3f}",
                 loc="left", fontsize=10.5, color=INK, pad=10)
    ax.legend(frameon=False, fontsize=8.5, labelcolor=INK_2, loc="upper left")
    ax.grid(color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, labelsize=8.5, length=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    return key


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--gamelog", default=str(config.RAW_GAMELOG))
    p.add_argument("--week-start", default="2026-01-12")
    p.add_argument("--week-end", default="2026-01-18")
    p.add_argument("--leagues", type=int, default=config.N_LEAGUES)
    p.add_argument("--n", type=int, default=config.N_SIM)
    p.add_argument("--seed", type=int, default=config.SEED)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--from-cache", action="store_true")
    p.add_argument("--detail", default=str(config.OUTPUT_DIR / "exp1_leagues_detail.csv"))
    args = p.parse_args(argv)

    rng = np.random.default_rng(args.seed)
    if args.from_cache:
        lineups = pd.read_csv(CACHE)
    else:
        gl = load_gamelog(args.gamelog)
        est = attach_schedule(player_estimates(gl, args.week_start), gl, args.week_start, args.week_end)
        lineups = map_leagues(corr_league, rng, args.leagues, args.workers,
                              progress=lambda i: print(f"league {i} done", flush=True),
                              est=est, ks=tuple(config.STARTERS_COMPARE), n=args.n)
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        lineups.to_csv(CACHE, index=False, float_format="%.6g")
    rng = np.random.default_rng(args.seed + 1)   # bootstrap generator (separate from simulation)

    dec, lineups = all_decision_stats(lineups)
    detail = pd.read_csv(args.detail)[DECISION_KEYS + ["Differ", "Holdout_Gain", "Holdout_P_win_pts_pick"]]
    dec = dec.merge(detail, on=DECISION_KEYS, validate="1:1")
    # check: picks re-created here agree with Experiment 1 (Differ flag per decision)
    pick_rows = lineups[lineups["Is_Pts_Pick"] | lineups["Is_Pwin_Pick"]]
    same = pick_rows.groupby(DECISION_KEYS).size().rename("n_pick_rows").reset_index()
    chk = same.merge(detail, on=DECISION_KEYS)
    mismatch = int(((chk["n_pick_rows"] == 2) != chk["Differ"]).sum())
    print(f"Decisions: {len(dec)}; Differ-flag mismatches vs Experiment 1: {mismatch}")
    if mismatch:
        raise SystemExit("picks do not match Experiment 1")
    dec = add_bins(dec)

    out = config.OUTPUT_DIR
    dec.to_csv(out / "corr_decisions.csv", index=False)
    summ = summarize(dec, rng)
    summ.to_csv(out / "corr_summary.csv", index=False)
    bal = by_balance(dec, rng)
    bal.to_csv(out / "corr_by_balance.csv", index=False)

    approx = []
    for k, g in lineups.groupby("Starters"):
        e = (g["P_approx"] - g["P_sel"]).abs()
        dk = dec[dec["Starters"] == k]
        approx.append({"Starters": k, "Lineups": len(g), "Max_Abs_Err": e.max(), "Mean_Abs_Err": e.mean(),
                       "P99_Abs_Err": e.quantile(0.99),
                       "Decisions_Approx_Argmax_Equals_Pwin_Pick": int(dk["Approx_Picks_Same"].sum()),
                       "Decisions": len(dk)})
    pd.DataFrame(approx).to_csv(out / "corr_normal_approx.csv", index=False)

    z = dec.set_index(DECISION_KEYS)["Z_Pts_Pick"]
    side = pd.Series(np.where(lineups.set_index(DECISION_KEYS).index.map(z) < 0, "underdog", "favourite"),
                     index=lineups.index)
    probit = []
    for k in sorted(lineups["Starters"].unique()):
        dk = dec[dec["Starters"] == k]
        probit.append({"Starters": k, "Fit": "per decision", "Group": "all",
                       "Decisions": int(dk["R2_Mu"].notna().sum()),
                       "R2_Mu_Median": dk["R2_Mu"].median(), "R2_Mu_Mean": dk["R2_Mu"].mean(),
                       "R2_Mu_Sigma_Median": dk["R2_Mu_Sigma"].median(),
                       "R2_Mu_Sigma_Mean": dk["R2_Mu_Sigma"].mean(),
                       "Partial_R2_Sigma_Median": dk["Partial_R2_Sigma"].median(),
                       "Coef_Sigma_Sign_As_Theory": float((np.sign(dk["Coef_Sigma"]) == -np.sign(dk["Z_Pts_Pick"]))
                                                          [dk["Coef_Sigma"].notna()].mean()),
                       # same, only decisions with points-pick P(win) outside 0.4-0.6 (|z| > 0.253)
                       "Coef_Sigma_Sign_As_Theory_Lopsided": float(
                           (np.sign(dk["Coef_Sigma"]) == -np.sign(dk["Z_Pts_Pick"]))
                           [dk["Coef_Sigma"].notna() & (dk["Z_Pts_Pick"].abs() > 0.253)].mean())})
        mk = lineups["Starters"] == k
        fe = pooled_fe_probit(lineups[mk], side[mk])
        for r in fe.itertuples():
            probit.append({"Starters": k, "Fit": "pooled, decision FE", "Group": r.Group,
                           "Decisions": r.Decisions, "Lineups": r.Lineups,
                           "R2_Mu_Mean": r.Within_R2_Mu, "R2_Mu_Sigma_Mean": r.Within_R2_Mu_Sigma,
                           "Partial_R2_Sigma_Median": r.Partial_R2_Sigma, "Coef_Mu": r.Coef_Mu,
                           "Coef_Sigma": r.Coef_Sigma})
    pd.DataFrame(probit).to_csv(out / "corr_probit.csv", index=False)

    pdiff, pdetail = picks_differ(dec, rng)
    pdiff.to_csv(out / "corr_picks_differ.csv", index=False)

    plot_by_balance(bal, out / "corr_by_balance.png")
    key = plot_example(lineups, dec, out / "corr_example.png")

    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(summ.round(4).to_string(index=False))
        print(bal[["Starters", "Bin", "Decisions", "Spearman_All", "Kendall_All", "Spearman_Top_sel",
                   "Kendall_Top_sel"]].round(4).to_string(index=False))
        print(pd.DataFrame(approx).round(5).to_string(index=False))
        print(pd.DataFrame(probit).round(4).to_string(index=False))
        print(pdiff.round(4).to_string(index=False))
    print(f"Example decision: {dict(key)}")


if __name__ == "__main__":
    main()
