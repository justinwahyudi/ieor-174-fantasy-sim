"""Alternative player estimators (non-stationarity) and a drift test.

The baseline (data_prep.player_estimates) uses every game before the cutoff
with equal weight, which assumes a player's scoring distribution and
availability do not change during the season (stationarity). Two
recency-weighted alternatives:

- last-N ("last15"): Mean_PPG and Std_PPG from the player's last N games
  played; Avail = share of his current team's last N games before the cutoff
  in which he played.
- exponentially weighted ("ewma10"): game weights 0.5 ** (age / half_life),
  age 0 = most recent. Mean_PPG and Std_PPG are weighted over games played
  (Std uses the reliability-weights correction V1 - V2/V1); Avail is the
  weighted share of the current team's games in which he played.

"Current team" = team of the player's last game played before the cutoff, as in
the baseline. A team game counts as played if the player has a played row
(minutes > 0) on that date, for any team, so a recent trade is handled as well
as the date match allows. Every estimator keeps the baseline's player set and
GP column (season games played), so the same players are eligible and the
draft is unchanged.

drift_test: first half vs second half of each player's games before the cutoff
(Welch t-test on fantasy points per game played), with BH-adjusted p-values.
"""
import numpy as np
import pandas as pd

from .data_prep import played_rows, player_estimates
from .stats_utils import bh_adjust, welch_t_test


def _team_dates(hist):
    """{TEAM_ID: sorted array of distinct game dates}."""
    g = hist.drop_duplicates(["TEAM_ID", "GAME_ID"])
    return {t: np.sort(d["GAME_DATE"].unique()) for t, d in g.groupby("TEAM_ID")}


def _weighted_mean_sd(x, w):
    v1, v2 = w.sum(), (w ** 2).sum()
    m = float((w * x).sum() / v1)
    denom = v1 - v2 / v1
    sd = float(np.sqrt((w * (x - m) ** 2).sum() / denom)) if denom > 0 else 0.0
    return m, sd


def recency_estimates(gl, cutoff, method="last", window=15, half_life=10.0, min_games=5):
    """Baseline columns re-estimated with recency weighting. method: 'last' or 'ewma'."""
    base = player_estimates(gl, cutoff, min_games=min_games)
    hist = gl[gl["GAME_DATE"] < pd.Timestamp(cutoff)]
    played = played_rows(hist).sort_values("GAME_DATE")
    team_dates = _team_dates(hist)
    by_player = {p: d for p, d in played.groupby("PLAYER_NAME")}

    rows = []
    for r in base.itertuples():
        d = by_player[r.Player]
        pts = d["FANTASY_PTS"].to_numpy(dtype=float)
        dates = team_dates[r.TEAM_ID]
        played_flag = np.isin(dates, d["GAME_DATE"].unique()).astype(float)
        if method == "last":
            x = pts[-window:]
            mean, sd = float(x.mean()), float(x.std(ddof=1)) if len(x) > 1 else 0.0
            avail = float(played_flag[-window:].mean())
        elif method == "ewma":
            age = np.arange(len(pts))[::-1]
            mean, sd = _weighted_mean_sd(pts, 0.5 ** (age / half_life))
            wa = 0.5 ** (np.arange(len(dates))[::-1] / half_life)
            avail = float((wa * played_flag).sum() / wa.sum())
        else:
            raise ValueError(method)
        rows.append({"Player": r.Player, "Mean_PPG": mean, "Std_PPG": sd,
                     "Avail": min(avail, 1.0)})
    new = pd.DataFrame(rows).set_index("Player")
    out = base.set_index("Player")
    out[["Mean_PPG", "Std_PPG", "Avail"]] = new[["Mean_PPG", "Std_PPG", "Avail"]]
    return out.reset_index()


ESTIMATORS = {
    "season": lambda gl, cutoff: player_estimates(gl, cutoff),
    "last15": lambda gl, cutoff: recency_estimates(gl, cutoff, "last", window=15),
    "ewma10": lambda gl, cutoff: recency_estimates(gl, cutoff, "ewma", half_life=10.0),
}


def drift_test(gl, cutoff, players=None, alpha=0.05):
    """Per player: Welch t-test of first-half vs second-half fantasy points per game played.

    Games before the cutoff, in date order; the first floor(n/2) games are the
    first half and the rest the second half. Returns one row per player with
    GP, the two half means, their difference, t, df, p and BH-adjusted p.
    """
    hist = played_rows(gl[gl["GAME_DATE"] < pd.Timestamp(cutoff)]).sort_values("GAME_DATE")
    if players is not None:
        hist = hist[hist["PLAYER_NAME"].isin(set(players))]
    rows = []
    for name, d in hist.groupby("PLAYER_NAME"):
        x = d["FANTASY_PTS"].to_numpy(dtype=float)
        h = len(x) // 2
        if h < 2:
            continue
        t, df, p, diff = welch_t_test(x[:h], x[h:])
        rows.append({"Player": name, "GP": len(x), "Mean_First": x[:h].mean(),
                     "Mean_Second": x[h:].mean(), "Diff": diff, "t": t, "df": df, "p": p})
    out = pd.DataFrame(rows)
    out["p_BH"] = bh_adjust(out["p"].to_numpy())
    out["Sig"] = out["p"] < alpha
    out["Sig_BH"] = out["p_BH"] < alpha
    return out

