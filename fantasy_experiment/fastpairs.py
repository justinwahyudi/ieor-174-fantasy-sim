"""Fast, exact re-implementation of run_exp1_pairs.run_all_pairs.

run_all_pairs scores every lineup separately for every opponent and also
computes each lineup's simulated mean and SD, which the decision does not use.
Here each team's lineup totals are built once (in row chunks, so memory stays
small) and compared with all opponents at the same time.

Exactness: a lineup total is accumulated in the same order as
lineups.lineup_total (sum over the lineup's players in roster order), so the
totals are bit-identical; win counts are integers; P(win) = (wins + ties/2)/n
as in simulation.estimate_win_prob; the ranking uses the same pandas
sort_values call, so ties are broken identically. tests/test_final.py checks
the output equals run_all_pairs; run_exp1 outputs were not regenerated.

all_lineup_pwin also returns P(win) of every lineup (used by the correlation
analysis).
"""
from itertools import combinations, permutations

import numpy as np
import pandas as pd

from .lineups import (expected_week_pts, holdout_gain, lineup_total, opponent_lineup,
                      paired_win_diff, team_expected_total)
from .run_exp1 import roster_of

ROW_CHUNK = 25_000
LINEUP_BLOCK = 64


def all_lineup_pwin(totals, roster, k, opp_totals):
    """P(win) of every k-subset of roster (combinations order) against each opponent total.

    opp_totals: list of arrays (n,). Returns (names, P) with P of shape (lineups, opponents).
    Wins + ties/2 = (n + #(t > o) - #(t < o)) / 2, an exact integer identity.
    """
    idx = np.array(list(combinations(range(len(roster)), k)))
    M = np.stack([totals[p] for p in roster])                 # (roster, n), rows contiguous
    O = np.stack(opp_totals)                                  # (opponents, n)
    n = M.shape[1]
    net = np.zeros((len(idx), O.shape[0]), dtype=np.int64)   # #(t > o) - #(t < o)
    for r0 in range(0, n, ROW_CHUNK):
        m, o = M[:, r0:r0 + ROW_CHUNK], O[:, r0:r0 + ROW_CHUNK]
        for b0 in range(0, len(idx), LINEUP_BLOCK):
            blk = idx[b0:b0 + LINEUP_BLOCK]
            t = m[blk[:, 0]].copy()               # same order as sum(totals[p] for p in lineup)
            for j in range(1, k):
                t += m[blk[:, j]]
            for c in range(O.shape[0]):
                net[b0:b0 + len(blk), c] += (np.count_nonzero(t > o[c], axis=1)
                                             - np.count_nonzero(t < o[c], axis=1))
    names = [", ".join(roster[j] for j in row) for row in idx]
    return names, (n + net) / 2 / n


def fast_all_pairs(players, rosters, totals, k, totals_eval=None, keep_lineups=False):
    """Same rows and columns as run_all_pairs. With keep_lineups, also returns
    {(team_x, team_y): DataFrame(Lineup, P_win, Theory_Pts)} for every decision."""
    teams = sorted(rosters["Team"].unique())
    exp = expected_week_pts(players)
    y_lineups = {t: opponent_lineup(players, rosters, t, k) for t in teams}
    opp_tot = {t: lineup_total(totals, y_lineups[t]) for t in teams}
    results, kept = {}, {}
    for tx in teams:
        roster = roster_of(rosters, tx)
        others = [t for t in teams if t != tx]
        names, P = all_lineup_pwin(totals, roster, k, [opp_tot[t] for t in others])
        theory = {s: float(exp[s.split(", ")].sum()) for s in names}
        for c, ty in enumerate(others):
            table = pd.DataFrame({"Lineup": names, "P_win": P[:, c]})
            table = table.sort_values("P_win", ascending=False).reset_index(drop=True)
            table["Theory_Pts"] = table["Lineup"].map(theory)
            results[(tx, ty)] = _summary(table, totals, totals_eval, y_lineups[ty], opp_tot[ty])
            if keep_lineups:
                kept[(tx, ty)] = table
    rows = []
    for tx, ty in permutations(teams, 2):
        rows.append({"Team_X": tx, "Team_Y": ty, "Pair": "-".join(sorted((tx, ty))),
                     "Exp_X": team_expected_total(players, roster_of(rosters, tx), k),
                     "Exp_Y": team_expected_total(players, roster_of(rosters, ty), k), **results[(tx, ty)]})
    df = pd.DataFrame(rows)
    df["Gain_Significant"] = df["Differ"] & (df["Diff_CI_low"] > 0)
    if totals_eval is not None:
        df["Holdout_Significant"] = df["Differ"] & (df["Holdout_CI_low"] > 0)
    return (df, kept) if keep_lineups else df


def _summary(table, totals, totals_eval, y_lineup, opp):
    best_pwin = table.iloc[0]
    best_pts = table.loc[table["Theory_Pts"].idxmax()]
    differ = best_pwin["Lineup"] != best_pts["Lineup"]
    other = best_pts if differ else table.iloc[1]
    diff, (lo, hi) = paired_win_diff(totals, best_pwin["Lineup"].split(", "), other["Lineup"].split(", "), opp)
    s = {"Opp_Lineup": ", ".join(y_lineup),
         "Opp_Mean": float(opp.mean()), "Opp_SD": float(opp.std(ddof=1)),
         "Best_Pwin": best_pwin["Lineup"], "Best_Pts": best_pts["Lineup"],
         "Differ": bool(differ),
         "P_win_best": float(best_pwin["P_win"]), "P_win_pts_pick": float(best_pts["P_win"]),
         "Compared_To": "points pick" if differ else "runner-up",
         "Diff": diff, "Diff_CI_low": lo, "Diff_CI_high": hi}
    if totals_eval is not None:
        s.update(holdout_gain(totals_eval, best_pwin["Lineup"].split(", "),
                              best_pts["Lineup"].split(", "), y_lineup))
    return s
