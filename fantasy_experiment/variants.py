"""Experiment 1 re-runs with a changed player model, on the SAME drafted leagues.

variant_inputs builds the simulation inputs: an estimator (season / last15 /
ewma10, see estimators.py) on games before `cutoff`, the schedule of the
target week, then every player's SD multiplied by sd_mult and availability by
avail_mult (capped at 1). Rosters always come from the Experiment 1 draft
(baseline estimates before draft_cutoff), so only the player model changes.

variant_league is multileague.run_league, using the exact fast evaluator
fastpairs.fast_all_pairs (optionally with a shared
team-game shock, rho > 0, see model.simulate_weekly_totals_shock) plus, when `actual` (each player's
real fantasy points in the target week) is given, the predicted distribution
of each decision's lineup totals and the real outcome:
  Pred_Mean_*, Pred_Q05_*, Pred_Q95_* (evaluation run) and Actual_* for
  X's points pick (Pts), X's win-probability pick (Pwin) and Y's lineup (Opp);
  Actual_Win_Pts / Actual_Win_Pwin = 1 if that X lineup beat Y's real total
  (0.5 on a tie, 0 otherwise).
"""
import numpy as np
import pandas as pd

from .data_prep import attach_schedule, played_rows, player_estimates
from .draft import snake_draft
from .estimators import ESTIMATORS
from .lineups import lineup_total
from .model import simulate_weekly_totals, simulate_weekly_totals_shock
from .fastpairs import fast_all_pairs


def scale_inputs(est, sd_mult=1.0, avail_mult=1.0):
    out = est.copy()
    out["Std_PPG"] = out["Std_PPG"] * sd_mult
    out["Avail"] = (out["Avail"] * avail_mult).clip(upper=1.0)
    return out


def variant_inputs(gl, week_start, week_end, cutoff=None, estimator="season",
                   sd_mult=1.0, avail_mult=1.0):
    est = ESTIMATORS[estimator](gl, cutoff or week_start)
    return scale_inputs(attach_schedule(est, gl, week_start, week_end), sd_mult, avail_mult)


def actual_week_points(gl, start, end):
    """{player: real fantasy points summed over games played in [start, end]} (absent = 0)."""
    w = played_rows(gl[(gl["GAME_DATE"] >= pd.Timestamp(start)) & (gl["GAME_DATE"] <= pd.Timestamp(end))])
    return w.groupby("PLAYER_NAME")["FANTASY_PTS"].sum().to_dict()


def draft_estimates(gl, draft_cutoff):
    return player_estimates(gl, draft_cutoff)


def variant_league(est, sim_est, rng, ks, n, actual=None, rho=0.0):
    draft = snake_draft(est, rng)
    rosters = draft[["Team", "Player"]]
    players = sim_est[sim_est["Player"].isin(rosters["Player"])].reset_index(drop=True)
    if len(players) != len(rosters):
        raise ValueError("sim_est is missing drafted players")
    if rho > 0:      # teammate correlation (model.simulate_weekly_totals_shock)
        totals = simulate_weekly_totals_shock(players, n, rng, rho)
        totals_eval = simulate_weekly_totals_shock(players, n, rng, rho)
    else:
        totals = simulate_weekly_totals(players, n, rng)
        totals_eval = simulate_weekly_totals(players, n, rng)
    frames = []
    for k in ks:
        df = fast_all_pairs(players, rosters, totals, k, totals_eval).assign(Starters=k)
        if actual is not None:
            df = pd.concat([df, pd.DataFrame([_predict_actual(r, totals_eval, actual)
                                              for r in df.itertuples()])], axis=1)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def _predict_actual(r, totals_eval, actual):
    out = {}
    lineups = {"Pts": r.Best_Pts, "Pwin": r.Best_Pwin, "Opp": r.Opp_Lineup}
    for tag, s in lineups.items():
        names = s.split(", ")
        t = lineup_total(totals_eval, names)
        out[f"Pred_Mean_{tag}"] = float(t.mean())
        out[f"Pred_Q05_{tag}"], out[f"Pred_Q95_{tag}"] = (float(q) for q in np.quantile(t, [0.05, 0.95]))
        out[f"Actual_{tag}"] = float(sum(actual.get(p, 0.0) for p in names))
    for tag in ("Pts", "Pwin"):
        a, b = out[f"Actual_{tag}"], out["Actual_Opp"]
        out[f"Actual_Win_{tag}"] = 1.0 if a > b else (0.5 if a == b else 0.0)
    return out
