"""How many pairs of starters are NBA teammates in the teammate-correlation runs?

The team-game shock (model.simulate_weekly_totals_shock) only adds covariance
between players with the same TEAM_ID. This counts such pairs:
- within each lineup used in the rho runs (win-prob pick, points pick and
  opponent lineup of every decision, variant_rho010/020_detail.csv);
- across our lineup and the opponent's (those pairs reduce the variance of the
  score difference);
- within each full 13-man roster (outputs/leagues_rosters.csv), an upper bound
  for any lineup of that team.
TEAM_ID is the one the simulation used (variant_inputs, season estimator, Jan 12-18).

Run:  python -m fantasy_experiment.teammate_pairs
Saves outputs/teammate_pairs.csv (summary) and outputs/teammate_pairs_detail.csv.

Also outputs/teammate_sd_effect.csv: the approximate effect of the shock on the
SD of each lineup total and of the score difference (our points pick minus the
opponent lineup). Approximation: scores unclipped, so for teammates i, j in
the same week Cov(T_i, T_j) = rho * Games * Avail_i * Avail_j * SD_i * SD_j,
and Var(T_i) = Games * (Avail * (SD^2 + Mean^2) - (Avail * Mean)^2).
Within-lineup teammate pairs raise the variance of the difference;
cross pairs (one player on each side) lower it.
"""
from collections import Counter
from math import comb

import pandas as pd

from . import config
from .data_prep import load_gamelog
from .variants import variant_inputs

OUT = config.OUTPUT_DIR
SEP = ", "


def within_pairs(players, team_of):
    """Number of unordered pairs in `players` with the same team."""
    c = Counter(team_of[p] for p in players)
    return sum(comb(v, 2) for v in c.values())


def cross_pairs(a, b, team_of):
    """Number of (x in a, y in b) pairs with the same team."""
    cb = Counter(team_of[p] for p in b)
    return sum(cb[team_of[p]] for p in a)


def lineup_cov(a, b, est_by_player, rho, same=True):
    """Sum of approximate shock covariances: over unordered pairs within a (same=True) or over a x b."""
    tot = 0.0
    if same:
        for i in range(len(a)):
            for j in range(i + 1, len(a)):
                tot += _cov(a[i], a[j], est_by_player, rho)
    else:
        for x in a:
            for y in b:
                tot += _cov(x, y, est_by_player, rho)
    return tot


def _cov(x, y, e, rho):
    ex, ey = e[x], e[y]
    if ex["TEAM_ID"] != ey["TEAM_ID"]:
        return 0.0
    return rho * ex["Games"] * ex["Avail"] * ey["Avail"] * ex["Std_PPG"] * ey["Std_PPG"]


def player_var(e):
    a, m, s, g = e["Avail"], e["Mean_PPG"], e["Std_PPG"], e["Games"]
    return g * (a * (s * s + m * m) - (a * m) ** 2)


def sd_effect(est, rho_rows):
    """Per decision: relative change in SD of the points pick total and of the difference vs opponent."""
    e = est.set_index("Player")[["TEAM_ID", "Games", "Avail", "Mean_PPG", "Std_PPG"]].to_dict("index")
    rows = []
    for rho in (0.1, 0.2):
        for r in rho_rows.itertuples():
            own, opp = r.Best_Pts.split(SEP), r.Opp_Lineup.split(SEP)
            v_own = sum(player_var(e[p]) for p in own)
            v_opp = sum(player_var(e[p]) for p in opp)
            c_own = lineup_cov(own, None, e, rho)
            c_opp = lineup_cov(opp, None, e, rho)
            c_x = lineup_cov(own, opp, e, rho, same=False)
            v0 = v_own + v_opp
            rows.append({"Rho": rho, "Starters": r.Starters,
                         "Rel_Change_SD_Lineup": ((v_own + 2 * c_own) / v_own) ** 0.5 - 1,
                         "Rel_Change_SD_Diff": ((v0 + 2 * c_own + 2 * c_opp - 2 * c_x) / v0) ** 0.5 - 1})
    d = pd.DataFrame(rows)
    return d.groupby(["Rho", "Starters"]).agg(
        N=("Rel_Change_SD_Diff", "size"),
        Mean_Rel_Change_SD_Lineup=("Rel_Change_SD_Lineup", "mean"),
        Max_Rel_Change_SD_Lineup=("Rel_Change_SD_Lineup", "max"),
        Mean_Rel_Change_SD_Diff=("Rel_Change_SD_Diff", "mean"),
        Mean_Abs_Rel_Change_SD_Diff=("Rel_Change_SD_Diff", lambda x: x.abs().mean()),
        Min_Rel_Change_SD_Diff=("Rel_Change_SD_Diff", "min"),
        Max_Rel_Change_SD_Diff=("Rel_Change_SD_Diff", "max")).reset_index()


def detail_rows(team_of):
    rows = []
    for tag, rho in (("rho010", 0.1), ("rho020", 0.2)):
        d = pd.read_csv(OUT / f"variant_{tag}_detail.csv")
        for r in d.itertuples():
            own_p, own_w, opp = (r.Best_Pts.split(SEP), r.Best_Pwin.split(SEP), r.Opp_Lineup.split(SEP))
            base = {"Level": "lineup", "Rho": rho, "Starters": r.Starters, "League": r.League,
                    "Team_X": r.Team_X, "Team_Y": r.Team_Y}
            rows.append({**base, "Role": "points pick", "Pairs": within_pairs(own_p, team_of)})
            rows.append({**base, "Role": "win-prob pick", "Pairs": within_pairs(own_w, team_of)})
            rows.append({**base, "Role": "opponent lineup", "Pairs": within_pairs(opp, team_of)})
            rows.append({**base, "Role": "points pick x opponent (cross)", "Pairs": cross_pairs(own_p, opp, team_of)})
    ros = pd.read_csv(OUT / "leagues_rosters.csv")
    for (lg, team), g in ros.groupby(["League", "Team"]):
        rows.append({"Level": "roster", "Rho": None, "Starters": len(g), "League": lg, "Team_X": team,
                     "Team_Y": None, "Role": "full roster", "Pairs": within_pairs(g["Player"], team_of)})
    return pd.DataFrame(rows)


def summarize(det):
    out = []
    for (level, role, k), g in det.groupby(["Level", "Role", "Starters"], sort=False):
        p = g["Pairs"]
        out.append({"Level": level, "Role": role, "Starters": k, "N": len(g),
                    "Pairs_Possible": comb(k, 2) if role != "points pick x opponent (cross)" else k * k,
                    "Mean_Pairs": p.mean(), "Max_Pairs": int(p.max()),
                    "Share_0": (p == 0).mean(), "Share_1": (p == 1).mean(), "Share_2": (p == 2).mean(),
                    "Share_3plus": (p >= 3).mean()})
    return pd.DataFrame(out)


def main():
    gl = load_gamelog(config.RAW_GAMELOG)
    est = variant_inputs(gl, "2026-01-12", "2026-01-18")
    team_of = dict(zip(est["Player"], est["TEAM_ID"]))
    det = detail_rows(team_of)
    # sanity: every lineup is a subset of its team's roster
    ros = pd.read_csv(OUT / "leagues_rosters.csv")
    roster = {(r.League, r.Team): set() for r in ros.itertuples()}
    for r in ros.itertuples():
        roster[(r.League, r.Team)].add(r.Player)
    d = pd.read_csv(OUT / "variant_rho010_detail.csv")
    bad = sum(not set(r.Best_Pts.split(SEP)) <= roster[(r.League, r.Team_X)] for r in d.itertuples())
    print(f"points picks not inside their roster: {bad}")
    det.to_csv(OUT / "teammate_pairs_detail.csv", index=False)
    s = summarize(det)
    s.to_csv(OUT / "teammate_pairs.csv", index=False)
    with pd.option_context("display.width", 200):
        print(s.round(3).to_string(index=False))
    eff = sd_effect(est, d)
    eff.to_csv(OUT / "teammate_sd_effect.csv", index=False)
    with pd.option_context("display.width", 200):
        print(eff.round(4).to_string(index=False))
    print("Saved outputs/teammate_pairs.csv, teammate_pairs_detail.csv and teammate_sd_effect.csv")


if __name__ == "__main__":
    main()
