"""Presentation figures for the final report, read only from saved CSVs.

Run:  python -m fantasy_experiment.make_figures
Saves PNGs to final_report_drafts/figures/:
  fig1_u_shape.png            picks differ by matchup balance (outputs/exp1_balance.csv)
  fig2_example_decision.png   expected points vs P(win), one decision, both picks marked
                              (outputs/fig_example_lineups.csv; extracted once from the
                              run_corr cache data/derived/corr_lineups.csv.gz)
  fig3_recency_vs_objective.png  how often the pick changes: objective vs estimator
                              (outputs/ns_recency_exp1.csv, outputs/ns_estimator_changes_pick.csv)
  fig4_backtest_calibration.png  predicted vs actual win rate, Jan 19-25
                              (outputs/ns_backtest_calibration.csv, outputs/ns_backtest_brier.csv)
  fig5_sensitivity.png        picks differ and gain vs SD and availability multipliers
                              (outputs/sens_summary.csv)
All CIs are the 95% league-bootstrap CIs stored in the CSVs. The calibration
figure has none: one real week, and each matchup appears from both sides.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402

OUT = config.OUTPUT_DIR
FIG = config.OUTPUT_DIR.parent / "final_report_drafts" / "figures"
CACHE = config.OUTPUT_DIR.parent / "data" / "derived" / "corr_lineups.csv.gz"
EXAMPLE = dict(League=39, Team_X="T5", Team_Y="T1", Starters=10)   # same decision as outputs/corr_example.png

NAVY, ORANGE, BLUE = "#23284A", "#E8590C", "#2F6FD6"
INK, INK_2, MUTED, GRID, SURFACE, OTHER = "#1a1a1a", "#4a4a4a", "#7a7a7a", "#e4e4e4", "#ffffff", "#b9bccb"
K_COLOR = {10: NAVY, 5: ORANGE}

plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#9a9a9a", "axes.labelcolor": INK_2,
                     "xtick.color": INK_2, "ytick.color": INK_2, "axes.titlesize": 12.5,
                     "axes.titleweight": "bold", "axes.titlecolor": INK, "figure.facecolor": SURFACE,
                     "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE, "legend.frameon": False})


def _style(ax, ygrid=True):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if ygrid:
        ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def _note(fig, text):
    import textwrap
    width = int(fig.get_figwidth() * 15.5)
    wrapped = "\n".join(textwrap.fill(part, width) for part in text.split("\n"))
    fig.text(0.01, 0.01, wrapped, fontsize=8.5, color=MUTED, ha="left", va="bottom")


def _save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, dpi=200)
    plt.close(fig)
    print(f"saved final_report_drafts/figures/{name}")


def _err(ax, x, y, lo, hi, color, label, marker="o", ls="-"):
    ax.plot(x, y, color=color, lw=2, ls=ls, zorder=2)
    ax.errorbar(x, y, yerr=[y - lo, hi - y], fmt=marker, ms=8, color=color, ecolor=color, elinewidth=1.6,
                capsize=0, mec=SURFACE, mew=1.8, label=label, zorder=3)


# ------------------------------------------------------------------ figures

def fig1_u_shape():
    b = pd.read_csv(OUT / "exp1_balance.csv")
    bins = list(dict.fromkeys(b["Bin"]))
    x = np.arange(len(bins))
    fig, ax = plt.subplots(figsize=(9, 5.4))
    for k, off in ((10, -0.06), (5, 0.06)):
        g = b[b.Starters == k].set_index("Bin").loc[bins]
        y, lo, hi = (100 * g[c].to_numpy() for c in ("Share_Differ", "Share_Differ_CI_low", "Share_Differ_CI_high"))
        _err(ax, x + off, y, lo, hi, K_COLOR[k], f"{k} starters")
        ax.annotate(f"{k} starters", (x[0] + off, y[0]), xytext=(-12, 0), textcoords="offset points",
                    ha="right", va="center", color=INK_2, fontsize=10)
    labels = [f"{s}\n" + ("clear underdog" if i == 0 else "clear favourite" if i == len(bins) - 1
                          else "even" if i == len(bins) // 2 else "") for i, s in enumerate(bins)]
    ax.set_xticks(x, labels)
    ax.set_xlim(-0.8, len(bins) - 0.6)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Matchup balance: held-out P(win) of the expected-points lineup")
    ax.set_ylabel("Decisions where the two picks differ (%)")
    ax.set_title("The two objectives disagree mostly in lopsided matchups", loc="left")
    ax.legend(loc="upper center", ncol=2)
    _style(ax)
    _note(fig, "Experiment 1: 50 drafted leagues x 30 ordered pairs, Jan 12-18, 2026, n = 200,000. "
               "Bars: 95% CI, bootstrap over leagues. Source: outputs/exp1_balance.csv")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    _save(fig, "fig1_u_shape.png")


def example_lineups():
    path = OUT / "fig_example_lineups.csv"
    if not path.exists():
        rows = []
        for chunk in pd.read_csv(CACHE, chunksize=500_000):
            m = np.ones(len(chunk), bool)
            for c, v in EXAMPLE.items():
                m &= (chunk[c] == v).to_numpy()
            rows.append(chunk[m])
        pd.concat(rows).to_csv(path, index=False)
    return pd.read_csv(path)


def fig2_example():
    d = example_lineups()
    pts, pw = d[d.Is_Pts_Pick].iloc[0], d[d.Is_Pwin_Pick].iloc[0]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.4), gridspec_kw={"width_ratios": [1.15, 1]})
    a1.scatter(d.Mu, 100 * d.P_sel, s=14, color=OTHER, lw=0, label=f"other lineups ({len(d) - 2})")
    top = d.nlargest(20, "Mu")
    x0, x1 = top.Mu.min() - 2, top.Mu.max() + 2
    y0, y1 = 100 * top.P_sel.min() - 0.5, 100 * top.P_sel.max() + 0.5
    a1.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=INK_2, lw=1, ls="--"))
    a1.annotate("zoomed at right", (x0, y0), xytext=(-6, 2), textcoords="offset points", ha="right",
                va="bottom", fontsize=9.5, color=INK_2)
    for ax in (a1, a2):
        for r, c, lab in ((pts, BLUE, "expected-points pick"), (pw, ORANGE, "win-probability pick")):
            ax.scatter(r.Mu, 100 * r.P_sel, s=90, color=c, ec=SURFACE, lw=1.8, zorder=3, label=lab)
    a2.scatter(top.Mu, 100 * top.P_sel, s=40, color=OTHER, lw=0, zorder=2)
    for r, c, lab, ty in ((pw, ORANGE, "win-probability pick", 0.36), (pts, BLUE, "expected-points pick", 0.16)):
        a2.annotate(f"{lab}: mean {r.Mu:,.1f}, SD {r.Sigma:.1f},\nP(win) {100 * r.P_sel:.1f}%",
                    (r.Mu, 100 * r.P_sel), xytext=(0.97, ty), textcoords="axes fraction", ha="right",
                    va="center", fontsize=9.5, color=INK,
                    arrowprops=dict(arrowstyle="-", color=c, lw=1.2, shrinkB=6))
    a2.set_xlim(x0, x1)
    a2.set_ylim(y0, y1)
    a1.set_title("All 286 lineups: P(win) rises with expected points", loc="left")
    a2.set_title("Top 20 by expected points: SD breaks near-ties", loc="left")
    for ax in (a1, a2):
        ax.set_xlabel("Expected weekly fantasy points of the lineup")
        ax.set_ylabel("Win probability (%)")
        _style(ax)
        ax.grid(axis="x", color=GRID, lw=0.8)
    a1.legend(loc="upper left", fontsize=9.5)
    _note(fig, f"One decision: league {EXAMPLE['League']}, {EXAMPLE['Team_X']} vs {EXAMPLE['Team_Y']}, "
               f"10 starters (underdog; opponent mean {pts.Opp_Mu:,.0f}). P(win) from the selection run, n = 200,000. "
               "Source: outputs/fig_example_lineups.csv (from run_corr), outputs/corr_decisions.csv")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    _save(fig, "fig2_example_decision.png")


def fig3_recency_vs_objective():
    r = pd.read_csv(OUT / "ns_recency_exp1.csv")
    c = pd.read_csv(OUT / "ns_estimator_changes_pick.csv")
    rows = []   # (label, k, value, lo, hi, group)
    for k in (10, 5):
        for est, name in (("season", "season"), ("last15", "last 15 games"), ("ewma10", "EWMA")):
            g = r[(r.Estimator == est) & (r.Starters == k)].iloc[0]
            rows.append((f"Objective: win prob. vs points\n(estimator: {name})", k, g.Share_Differ,
                         g.Share_Differ_CI_low, g.Share_Differ_CI_high))
        for est, name in (("last15", "last 15 games"), ("ewma10", "EWMA")):
            g = c[(c.Estimator == est) & (c.Starters == k)].iloc[0]
            rows.append((f"Estimator: {name} vs season\n(points pick)", k, g.Share_Pts_Changed,
                         g.Share_Pts_Changed_CI_low, g.Share_Pts_Changed_CI_high))
    t = pd.DataFrame(rows, columns=["Label", "K", "V", "Lo", "Hi"])
    labels = list(dict.fromkeys(t.Label))
    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    h = 0.36
    for k, off in ((10, -h / 2), (5, h / 2)):
        g = t[t.K == k].set_index("Label").loc[labels]
        y = np.arange(len(labels)) + off
        v = 100 * g.V.to_numpy()
        ax.barh(y, v, height=h - 0.04, color=K_COLOR[k], label=f"{k} starters", zorder=2)
        ax.errorbar(v, y, xerr=[v - 100 * g.Lo.to_numpy(), 100 * g.Hi.to_numpy() - v], fmt="none",
                    ecolor=INK_2, elinewidth=1.3, capsize=0, zorder=3)
        for yi, vi, hi in zip(y, v, 100 * g.Hi.to_numpy()):
            ax.text(hi + 1, yi, f"{vi:.1f}%", va="center", fontsize=9.5, color=INK)
    ax.axhline(2.5, color=GRID, lw=1.2)
    ax.set_yticks(np.arange(len(labels)), labels, fontsize=9.8)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Decisions where the chosen lineup changes (%)")
    fig.suptitle("Changing the data moves the lineup far more often than changing the objective",
                 x=0.01, ha="left", fontsize=12.5, fontweight="bold", color=INK)
    ax.legend(loc="lower right")
    _style(ax, ygrid=False)
    ax.grid(axis="x", color=GRID, lw=0.8)
    _note(fig, "1,500 decisions per bar (50 leagues x 30 ordered pairs, Jan 12-18, 2026), n = 200,000. "
               "Whiskers: 95% CI, bootstrap over leagues. Sources: outputs/ns_recency_exp1.csv, "
               "outputs/ns_estimator_changes_pick.csv")
    fig.tight_layout(rect=(0, 0.07, 1, 0.96))
    _save(fig, "fig3_recency_vs_objective.png")


def fig4_calibration():
    cal = pd.read_csv(OUT / "ns_backtest_calibration.csv")
    br = pd.read_csv(OUT / "ns_backtest_brier.csv")
    br = br[br.Pick == "points pick"]
    colors = {"season": NAVY, "last15": ORANGE, "ewma10": BLUE}
    names = {"season": "full season", "last15": "last 15 games", "ewma10": "EWMA (half-life 10)"}
    marks = {"season": "o", "last15": "s", "ewma10": "D"}
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.6), sharey=True)
    for ax, k in zip(axes, (10, 5)):
        ax.plot([0, 1], [0, 1], ls="--", color=MUTED, lw=1.2, zorder=1)
        ax.text(0.97, 0.93, "perfect calibration", rotation=0, ha="right", fontsize=9, color=MUTED)
        for est in ("season", "last15", "ewma10"):
            g = cal[(cal.Estimator == est) & (cal.Starters == k)].sort_values("Mean_Predicted")
            b = br[(br.Estimator == est) & (br.Starters == k)].Brier.iloc[0]
            ax.plot(g.Mean_Predicted, g.Actual_Win_Rate, color=colors[est], lw=2, marker=marks[est], ms=8,
                    mec=SURFACE, mew=1.5, label=f"{names[est]} (Brier {b:.3f})", zorder=3)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_aspect("equal")
        ax.set_title(f"{k} starters", loc="left")
        ax.set_xlabel("Predicted P(win), bin average")
        ax.legend(loc="upper left", fontsize=9.5, title="Estimator (coin flip Brier 0.250)",
                  title_fontsize=9.5)
        _style(ax)
        ax.grid(axis="x", color=GRID, lw=0.8)
    axes[0].set_ylabel("Actual win rate in the week")
    fig.suptitle("Backtest, Jan 19-25, 2026: forecasts are informative; last-15 is over-confident at the extremes",
                 x=0.01, ha="left", fontsize=12.5, fontweight="bold", color=INK)
    _note(fig, "Points-pick lineup of each decision, graded against the real week. Bins of predicted P(win): "
               "0-0.2, ..., 0.8-1.0. No CIs: one real week, and every matchup appears from both sides\n"
               "(so the 0.4-0.6 bin is 0.5 by construction). Sources: outputs/ns_backtest_calibration.csv, "
               "outputs/ns_backtest_brier.csv")
    fig.tight_layout(rect=(0, 0.09, 1, 0.95))
    _save(fig, "fig4_backtest_calibration.png")


def fig5_sensitivity():
    s = pd.read_csv(OUT / "sens_summary.csv")
    factors = (("SD multiplier", "SD multiplier (x season SD)"),
               ("Availability multiplier", "Availability multiplier (x season availability)"))
    metrics = (("Share_Differ", "Decisions where the picks differ (%)"),
               ("Gain_When_Differ", "Held-out gain when they differ\n(percentage points of P(win))"))
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8))
    for j, (f, xlabel) in enumerate(factors):
        for i, (m, ylabel) in enumerate(metrics):
            ax = axes[i, j]
            span = s.loc[s.Factor == f, "Value"].max() - s.loc[s.Factor == f, "Value"].min()
            for k, off in ((10, -0.012), (5, 0.012)):
                g = s[(s.Factor == f) & (s.Starters == k)].sort_values("Value")
                x = g.Value.to_numpy() + off * span
                y, lo, hi = (100 * g[c].to_numpy() for c in (m, m + "_CI_low", m + "_CI_high"))
                _err(ax, x, y, lo, hi, K_COLOR[k], f"{k} starters")
                ax.annotate(f"{k}", (x[-1], y[-1]), xytext=(10, 0), textcoords="offset points",
                            va="center", fontsize=9.5, color=INK_2)
            base = 1.0
            ax.axvline(base, color=GRID, lw=1.2, zorder=0)
            ax.set_xticks(sorted(s.loc[s.Factor == f, "Value"].unique()))
            ax.set_ylim(bottom=0)
            ax.set_xlabel(xlabel)
            ax.set_ylabel(ylabel)
            _style(ax)
    axes[0, 0].legend(loc="upper right")
    axes[0, 0].set_title("More score variance (SD)", loc="left")
    axes[0, 1].set_title("Lower availability", loc="left")
    fig.suptitle("Noisier or less available players: the picks disagree less, and gain less when they do",
                 x=0.01, ha="left", fontsize=12.5, fontweight="bold", color=INK)
    _note(fig, "One setting changed at a time; 1.0 = Experiment 1 baseline (grey line). 1,500 decisions per point, "
               "n = 200,000, same 50 leagues. Bars: 95% CI, bootstrap over leagues. Source: outputs/sens_summary.csv")
    fig.tight_layout(rect=(0, 0.05, 1, 0.96))
    _save(fig, "fig5_sensitivity.png")


def main():
    fig1_u_shape()
    fig2_example()
    fig3_recency_vs_objective()
    fig4_calibration()
    fig5_sensitivity()


if __name__ == "__main__":
    main()
