"""How strongly are expected points and win probability related across lineups?

For every Experiment 1 decision (league x k x ordered pair) we keep, for every
candidate lineup L of Team X:
  Mu    = exact expected weekly total (model.weekly_theory, includes the clip at 0)
  Sigma = exact SD of the weekly total (players independent: variances add)
  P_sel = simulated P(win) on the SELECTION run (the run that chose the pick)
and, for the 20 lineups with the highest Mu, P_eval = P(win) on the independent
EVALUATION run (a noise check). The opponent's exact Opp_Mu and Opp_Sigma are
kept too.

corr_league re-creates Experiment 1 exactly: same child generator, same draft,
same two simulation runs, and the same evaluate_matchup call, so its picks equal
outputs/exp1_leagues_detail.csv (checked in run_corr).

Normal approximation: P(win) ~= Phi((Mu - Opp_Mu) / sqrt(Sigma^2 + Opp_Sigma^2)).
With d = Mu - Opp_Mu and s = sqrt(Sigma^2 + Opp_Sigma^2):
  dP/dMu    =  phi(d/s) / s                      > 0 always
  dP/dSigma = -phi(d/s) * d * Sigma / s^3        sign = -sign(d)
So an underdog (d < 0) gains from more variance and a favourite loses. The
rate at which variance substitutes for mean, -(dP/dSigma)/(dP/dMu) =
-(d/s) * Sigma / s, is 0 in an even matchup and grows with |d/s|, which is why
the two picks disagree least in even matchups and most in lopsided ones.
"""
from itertools import combinations

import numpy as np
import pandas as pd

from .draft import snake_draft
from .lineups import evaluate_matchup, lineup_total, opponent_lineup
from .model import simulate_weekly_totals, weekly_theory
from .run_exp1 import roster_of
from .stats_utils import kendall_tau_b, norm_cdf, norm_ppf, ols_r2, spearman
from simulation import estimate_win_prob

TOP = 20          # DECISION: "near the decision" = the 20 lineups with the highest Mu
PROBIT_CLIP = 0.001   # DECISION: probit fits use lineups with P_sel in [0.001, 0.999]


def lineup_moments(theory, roster, k):
    """Exact Mu and Sigma of every k-subset of roster, in itertools.combinations order."""
    m = theory.loc[roster, "Theory_Mean"].to_numpy()
    v = theory.loc[roster, "Theory_SD"].to_numpy() ** 2
    idx = np.array(list(combinations(range(len(roster)), k)))
    names = [", ".join(roster[j] for j in row) for row in idx]
    return pd.DataFrame({"Lineup": names, "Mu": m[idx].sum(1), "Sigma": np.sqrt(v[idx].sum(1))})


def corr_league(est, rng, ks, n, top=TOP):
    """Experiment 1 for one league, keeping every lineup's Mu, Sigma and P(win)."""
    draft = snake_draft(est, rng)
    rosters = draft[["Team", "Player"]]
    players = est[est["Player"].isin(rosters["Player"])].reset_index(drop=True)
    totals = simulate_weekly_totals(players, n, rng)
    totals_eval = simulate_weekly_totals(players, n, rng)
    theory = weekly_theory(players)
    teams = sorted(rosters["Team"].unique())
    frames = []
    for k in ks:
        for tx in teams:
            roster = roster_of(rosters, tx)
            mom = lineup_moments(theory, roster, k)
            lid = {s: i for i, s in enumerate(mom["Lineup"])}
            for ty in teams:
                if ty == tx:
                    continue
                y = opponent_lineup(players, rosters, ty, k)
                table, s = evaluate_matchup(totals, players, roster, y, k)
                t = mom.assign(Lineup_ID=np.arange(len(mom)))
                t = t.merge(table[["Lineup", "Theory_Pts", "P_win"]], on="Lineup", validate="1:1")
                t = t.rename(columns={"P_win": "P_sel"})
                t["Is_Pts_Pick"] = t["Lineup"] == s["Best_Pts"]
                t["Is_Pwin_Pick"] = t["Lineup"] == s["Best_Pwin"]
                t["P_eval"] = np.nan
                opp_eval = lineup_total(totals_eval, y)
                for i in t.nlargest(top, "Mu").index:
                    t.at[i, "P_eval"] = estimate_win_prob(
                        lineup_total(totals_eval, t.at[i, "Lineup"].split(", ")), opp_eval)[0]
                t["Opp_Mu"] = float(theory.loc[y, "Theory_Mean"].sum())
                t["Opp_Sigma"] = float(np.sqrt((theory.loc[y, "Theory_SD"] ** 2).sum()))
                frames.append(t.drop(columns="Lineup").assign(Starters=k, Team_X=tx, Team_Y=ty))
    return pd.concat(frames, ignore_index=True)


DECISION_KEYS = ["League", "Starters", "Team_X", "Team_Y"]


def normal_approx(df):
    """Phi((Mu - Opp_Mu) / sqrt(Sigma^2 + Opp_Sigma^2)) for every lineup row."""
    s = np.sqrt(df["Sigma"] ** 2 + df["Opp_Sigma"] ** 2)
    return norm_cdf((df["Mu"] - df["Opp_Mu"]) / s)


def decision_stats(g, top=TOP, clip=PROBIT_CLIP):
    """Correlation, normal-approximation and probit statistics for one decision's lineups."""
    out = {"Lineups": len(g)}
    out["Spearman_All"] = spearman(g["Mu"], g["P_sel"])
    out["Kendall_All"] = kendall_tau_b(g["Mu"], g["P_sel"])
    t = g.nlargest(top, "Mu")
    for run in ("sel", "eval"):
        out[f"Spearman_Top_{run}"] = spearman(t["Mu"], t[f"P_{run}"])
        out[f"Kendall_Top_{run}"] = kendall_tau_b(t["Mu"], t[f"P_{run}"])
    out["Spearman_Sel_vs_Eval_Top"] = spearman(t["P_sel"], t["P_eval"])   # MC noise check

    err = g["P_approx"] - g["P_sel"]
    out["Approx_MaxAbsErr"] = float(err.abs().max())
    out["Approx_MeanAbsErr"] = float(err.abs().mean())
    out["Approx_Picks_Same"] = bool(g.loc[g["P_approx"].idxmax(), "Is_Pwin_Pick"])

    ok = g[(g["P_sel"] >= clip) & (g["P_sel"] <= 1 - clip)]
    out["Probit_N"] = len(ok)
    if len(ok) >= 10 and ok["Sigma"].std() > 0:
        z = norm_ppf(ok["P_sel"])
        r2_mu, _, sse_mu = ols_r2(z, ok[["Mu"]])
        r2_full, coef, sse_full = ols_r2(z, ok[["Mu", "Sigma"]])
        out.update({"R2_Mu": r2_mu, "R2_Mu_Sigma": r2_full,
                    "Partial_R2_Sigma": 1 - sse_full / sse_mu if sse_mu > 0 else np.nan,
                    "Coef_Mu": coef[1], "Coef_Sigma": coef[2]})
    else:
        out.update({"R2_Mu": np.nan, "R2_Mu_Sigma": np.nan, "Partial_R2_Sigma": np.nan,
                    "Coef_Mu": np.nan, "Coef_Sigma": np.nan})

    pts, pw = g[g["Is_Pts_Pick"]].iloc[0], g[g["Is_Pwin_Pick"]].iloc[0]
    out["Pwin_Pick_Rank_Pts"] = int((g["Theory_Pts"] > pw["Theory_Pts"]).sum()) + 1   # 1 = points pick
    out.update({"Opp_Mu": pts["Opp_Mu"], "Opp_Sigma": pts["Opp_Sigma"],
                "Mu_Pts_Pick": pts["Mu"], "Sigma_Pts_Pick": pts["Sigma"],
                "Mu_Pwin_Pick": pw["Mu"], "Sigma_Pwin_Pick": pw["Sigma"],
                "Z_Pts_Pick": (pts["Mu"] - pts["Opp_Mu"]) / np.hypot(pts["Sigma"], pts["Opp_Sigma"])})
    return out


def all_decision_stats(lineups):
    lineups = lineups.assign(P_approx=normal_approx(lineups))
    rows = [{**dict(zip(DECISION_KEYS, key)), **decision_stats(g)}
            for key, g in lineups.groupby(DECISION_KEYS, sort=True)]
    return pd.DataFrame(rows), lineups


def pooled_fe_probit(lineups, by, clip=PROBIT_CLIP):
    """Probit-scale regression pooled over decisions with decision fixed effects.

    Within-decision demeaning of z = Phi^-1(P_sel), Mu and Sigma, then OLS.
    Run separately for each group in `by` (a Series aligned with lineups, e.g.
    favourite / underdog), since Sigma's effect has opposite signs in the two.
    Returns one row per group: within-R^2 with Mu only, with Mu and Sigma, and
    the Sigma coefficient.
    """
    d = lineups[(lineups["P_sel"] >= clip) & (lineups["P_sel"] <= 1 - clip)].copy()
    d["z"] = norm_ppf(d["P_sel"])
    d["Group"] = by.loc[d.index]
    rows = []
    for grp, g in d.groupby("Group"):
        w = g[["z", "Mu", "Sigma"]] - g.groupby(DECISION_KEYS)[["z", "Mu", "Sigma"]].transform("mean")
        y = w["z"].to_numpy()
        sst = (y ** 2).sum()
        b1, *_ = np.linalg.lstsq(w[["Mu"]].to_numpy(), y, rcond=None)
        b2, *_ = np.linalg.lstsq(w[["Mu", "Sigma"]].to_numpy(), y, rcond=None)
        sse1 = ((y - w[["Mu"]].to_numpy() @ b1) ** 2).sum()
        sse2 = ((y - w[["Mu", "Sigma"]].to_numpy() @ b2) ** 2).sum()
        rows.append({"Group": grp, "Lineups": len(g),
                     "Decisions": g.groupby(DECISION_KEYS).ngroups,
                     "Within_R2_Mu": 1 - sse1 / sst, "Within_R2_Mu_Sigma": 1 - sse2 / sst,
                     "Partial_R2_Sigma": 1 - sse2 / sse1,
                     "Coef_Mu": b2[0], "Coef_Sigma": b2[1]})
    return pd.DataFrame(rows)
