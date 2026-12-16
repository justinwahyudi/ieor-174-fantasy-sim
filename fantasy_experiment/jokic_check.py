"""How much of the recency (last15) gain comes from Nikola Jokić?

Re-analyses saved runs (no new simulation: removing decisions does not change
the others, which keep their own generators). For each estimator run
(Experiment 1 week, Jan 12-18) the held-out summary is recomputed on:
  all           every decision (should equal variant_<tag>_summary.csv point estimates)
  without       decisions where Jokić is in neither the points pick nor the win-prob pick
  jokic_only    decisions where he is in at least one pick
CIs: league bootstrap as in multileague.bootstrap_summary (ratio of sums over
resampled leagues, 10,000 resamples), one generator seeded 42 re-created for
each subset and k, so every subset uses the same resampled leagues. A league
with no decision in a subset counts as 0 decisions (so it can still be drawn).

Run:  python -m fantasy_experiment.jokic_check
Saves outputs/ns_jokic_check.csv.
"""
import numpy as np
import pandas as pd

from . import config
from .multileague import league_table

OUT = config.OUTPUT_DIR
PLAYER = "Nikola Jokić"
SEP = ", "
RUNS = (("season", "exp1_leagues_detail.csv"), ("last15", "variant_last15_detail.csv"),
        ("ewma10", "variant_ewma10_detail.csv"))


def in_either_pick(detail, player=PLAYER):
    """Boolean Series: player starts in the points pick or the win-prob pick."""
    def has(s):
        return s.str.split(SEP).apply(lambda xs: player in xs)
    return has(detail["Best_Pts"]) | has(detail["Best_Pwin"])


def subset_summary(d, leagues, k, seed=42, n_boot=10_000):
    """Share differ, gain per decision and gain when differ (95% CIs) for one subset and k."""
    lt = league_table(d[d.Starters == k]).set_index("League").reindex(leagues, fill_value=0)
    D, N, G = (lt[c].to_numpy(dtype=float) for c in ("Differ", "Decisions", "Gain_Sum"))
    idx = np.random.default_rng(seed).integers(0, len(leagues), size=(n_boot, len(leagues)))
    dd, nn, gg = D[idx].sum(1), N[idx].sum(1), G[idx].sum(1)
    row = {"Starters": k, "Decisions": int(N.sum()), "Differ": int(D.sum()), "Gain_Sum": G.sum()}
    for key, num, den, bn, bd in (("Share_Differ", D.sum(), N.sum(), dd, nn), ("Gain_All", G.sum(), N.sum(), gg, nn),
                                  ("Gain_When_Differ", G.sum(), D.sum(), gg, dd)):
        row[key] = num / den if den else np.nan
        b = bn[bd > 0] / bd[bd > 0]
        row[key + "_CI_low"], row[key + "_CI_high"] = np.percentile(b, [2.5, 97.5]) if len(b) else (np.nan, np.nan)
    return row


def check(detail, estimator, seed=42):
    mask = in_either_pick(detail)
    leagues = np.sort(detail["League"].unique())
    rows = []
    for subset, d in (("all", detail), ("without", detail[~mask]), ("jokic_only", detail[mask])):
        for k in sorted(detail["Starters"].unique()):
            rows.append({"Estimator": estimator, "Subset": subset, **subset_summary(d, leagues, k, seed)})
    return pd.DataFrame(rows)


def main():
    out = pd.concat([check(pd.read_csv(OUT / f), est) for est, f in RUNS], ignore_index=True)
    tot = out[out.Subset == "all"].set_index(["Estimator", "Starters"])["Gain_Sum"]
    out["Share_Of_Total_Gain"] = [g / tot[(e, k)] for e, k, g in zip(out.Estimator, out.Starters, out.Gain_Sum)]
    out.to_csv(OUT / "ns_jokic_check.csv", index=False)
    cols = ["Estimator", "Subset", "Starters", "Decisions", "Differ", "Share_Differ", "Gain_When_Differ",
            "Gain_When_Differ_CI_low", "Gain_When_Differ_CI_high", "Gain_All", "Share_Of_Total_Gain"]
    with pd.option_context("display.width", 220):
        print(out[cols].round(4).to_string(index=False))
    print("Saved outputs/ns_jokic_check.csv")


if __name__ == "__main__":
    main()
