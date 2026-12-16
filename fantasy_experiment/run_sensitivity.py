"""Task 3 (and optional task 4): sensitivity of Experiment 1 to the player model.

Run (after run_final.sh; reads saved outputs, no new simulation, seconds):
    python -m fantasy_experiment.run_sensitivity

One setting changes at a time; everything else is the Experiment 1 baseline
(same 50 leagues, same seed, n = 200,000, Jan 12-18). The baseline row
(SD x 1.0, availability x 1.0, rho 0) is Experiment 1 itself
(outputs/exp1_leagues_summary.csv): re-running it with run_exp1_variant gives
identical output because the generator streams are identical.

Saves outputs/sens_summary.csv and outputs/sens_summary.png (and includes the
teammate-correlation runs rho = 0.1, 0.2 if their outputs exist), plus
outputs/sens_balance.csv: how far from even the matchups are in each run
(held-out P(win) of the points pick), which explains the direction of the
SD and availability effects.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402

OUT = config.OUTPUT_DIR
SERIES = {10: "#2a78d6", 5: "#eb6834"}
SURFACE, INK, INK_2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
RUNS = [("SD multiplier", 0.75, "sd075"), ("SD multiplier", 1.0, None), ("SD multiplier", 1.25, "sd125"),
        ("SD multiplier", 1.5, "sd150"),
        ("Availability multiplier", 1.0, None), ("Availability multiplier", 0.9, "av090"),
        ("Availability multiplier", 0.8, "av080"),
        ("Teammate correlation rho", 0.0, None), ("Teammate correlation rho", 0.1, "rho010"),
        ("Teammate correlation rho", 0.2, "rho020")]
COLS = ["Starters", "Decisions", "Differ", "Holdout_Significant", "Share_Differ", "Share_Differ_CI_low",
        "Share_Differ_CI_high", "Gain_All", "Gain_All_CI_low", "Gain_All_CI_high", "Gain_When_Differ",
        "Gain_When_Differ_CI_low", "Gain_When_Differ_CI_high"]


def load():
    frames = []
    for factor, value, tag in RUNS:
        path = OUT / ("exp1_leagues_summary.csv" if tag is None else f"variant_{tag}_summary.csv")
        if not path.exists():
            print(f"missing {path}, skipped")
            continue
        s = pd.read_csv(path)[COLS]
        s.insert(0, "Value", value)
        s.insert(0, "Factor", factor)
        s.insert(2, "Source", path.name)
        frames.append(s)
    return pd.concat(frames, ignore_index=True)


def balance_table(detail_by_run):
    """Per run and k: mean |P(win) of points pick - 0.5| and share of decisions with that P(win) in [0.4, 0.6].

    detail_by_run: list of (factor, value, detail DataFrame with Starters and Holdout_P_win_pts_pick).
    """
    rows = []
    for factor, value, d in detail_by_run:
        for k, g in d.groupby("Starters"):
            p = g["Holdout_P_win_pts_pick"]
            rows.append({"Factor": factor, "Value": value, "Starters": k, "Decisions": len(g),
                         "Mean_Abs_Pwin_Minus_Half": float((p - 0.5).abs().mean()),
                         "Share_Pwin_40_60": float(p.between(0.4, 0.6).mean()),
                         "Share_Pwin_Below_20_Or_Above_80": float(((p < 0.2) | (p > 0.8)).mean())})
    return pd.DataFrame(rows)


def load_details():
    out = []
    for factor, value, tag in RUNS:
        path = OUT / ("exp1_leagues_detail.csv" if tag is None else f"variant_{tag}_detail.csv")
        if path.exists():
            out.append((factor, value, pd.read_csv(path, usecols=["Starters", "Holdout_P_win_pts_pick"])))
    return out


def plot(t, path):
    factors = [f for f in dict.fromkeys(t["Factor"])]
    fig, axes = plt.subplots(2, len(factors), figsize=(4.2 * len(factors), 7), facecolor=SURFACE, squeeze=False)
    for j, f in enumerate(factors):
        for i, (col, ylabel) in enumerate((("Share_Differ", "Decisions where the picks differ (%)"),
                                          ("Gain_When_Differ", "Held-out gain when they differ (pct. pts)"))):
            ax = axes[i, j]
            ax.set_facecolor(SURFACE)
            for k, off in ((10, -0.006), (5, 0.006)):
                g = t[(t.Factor == f) & (t.Starters == k)].sort_values("Value")
                x = g["Value"].to_numpy() + off * (g["Value"].max() - g["Value"].min() + 0.1) * 5
                y = g[col].to_numpy() * 100
                ax.plot(x, y, color=SERIES[k], lw=1.5)
                ax.errorbar(x, y, yerr=[y - g[col + "_CI_low"] * 100, g[col + "_CI_high"] * 100 - y], fmt="o",
                            ms=7, color=SERIES[k], elinewidth=1.2, capsize=0, mec=SURFACE, mew=1.5,
                            label=f"{k} starters")
            ax.set_xticks(sorted(t.loc[t.Factor == f, "Value"].unique()))
            ax.set_xlabel(f, fontsize=9, color=INK_2)
            ax.set_ylabel(ylabel, fontsize=9, color=INK_2)
            ax.set_ylim(bottom=0)
            ax.grid(axis="y", color=GRID, lw=0.6)
            ax.set_axisbelow(True)
            ax.tick_params(colors=MUTED, labelsize=8.5, length=0)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
    axes[0, 0].legend(frameon=False, fontsize=9, labelcolor=INK_2)
    fig.text(0.01, 0.01, "One setting changed at a time; baseline = Experiment 1 (SD x1, availability x1, rho 0). "
             "50 leagues x 30 decisions, n = 200,000. Bars: 95% CI, bootstrap over leagues.",
             fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)


def main():
    t = load()
    t.to_csv(OUT / "sens_summary.csv", index=False)
    plot(t, OUT / "sens_summary.png")
    show = t[["Factor", "Value", "Starters", "Differ", "Share_Differ", "Share_Differ_CI_low", "Share_Differ_CI_high",
              "Gain_When_Differ", "Gain_When_Differ_CI_low", "Gain_When_Differ_CI_high", "Gain_All"]]
    with pd.option_context("display.width", 200):
        print(show.round(4).to_string(index=False))
    b = balance_table(load_details())
    b.to_csv(OUT / "sens_balance.csv", index=False)
    with pd.option_context("display.width", 200):
        print(b.round(4).to_string(index=False))
    print("Saved outputs/sens_summary.csv, outputs/sens_summary.png and outputs/sens_balance.csv")


if __name__ == "__main__":
    main()
