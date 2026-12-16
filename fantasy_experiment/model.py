"""Weekly player simulation with availability.

For each scheduled game: the player plays with probability Avail; if he plays,
his fantasy score is Normal(Mean_PPG, Std_PPG), optionally clipped at 0.
Players are independent. Pass in ONE shared rng and simulate every rostered
player in a single call: the resulting scenario table is then reused for every
lineup, which gives common random numbers for free.
"""
import numpy as np
import pandas as pd

from .config import CLIP_AT_ZERO


def simulate_player_games(mean, std, avail, games, n, rng, clip_at_zero=CLIP_AT_ZERO):
    """Game-level scores, shape (n, games); 0 for games the player misses."""
    if games == 0:
        return np.zeros((n, 0))
    pts = rng.normal(mean, std, size=(n, games))
    if clip_at_zero:
        pts = np.maximum(pts, 0.0)
    played = rng.random(size=(n, games)) < avail
    return pts * played


def simulate_weekly_totals(players, n, rng, clip_at_zero=CLIP_AT_ZERO):
    """players: DataFrame with Player, Mean_PPG, Std_PPG, Avail, Games.

    Returns {player: weekly totals, shape (n,)}. Position i in every array is
    the same simulated week.
    """
    totals = {}
    for r in players.itertuples():
        games = simulate_player_games(
            float(r.Mean_PPG), float(r.Std_PPG), float(r.Avail), int(r.Games),
            n, rng, clip_at_zero,
        )
        totals[r.Player] = games.sum(axis=1)
    return totals


def weekly_theory(players, clip_at_zero=CLIP_AT_ZERO):
    """Exact mean and SD of each player's weekly total under the model.

    Per game: X = B * C, with B ~ Bernoulli(Avail) and C = the game score
    (Normal(mu, sigma), clipped at 0 if clip_at_zero). For Z = max(S, 0) with
    S ~ Normal(mu, sigma) and a = mu / sigma:
        E[Z]   = mu * Phi(a) + sigma * phi(a)
        E[Z^2] = (mu^2 + sigma^2) * Phi(a) + mu * sigma * phi(a)
    Then E[X] = p E[C], Var[X] = p E[C^2] - (p E[C])^2, and the weekly total
    is the sum of Games independent copies. Returns a DataFrame indexed by Player
    with Theory_Mean and Theory_SD.
    """
    import math

    rows = {}
    for r in players.itertuples():
        mu, sd, p, g = float(r.Mean_PPG), float(r.Std_PPG), float(r.Avail), int(r.Games)
        if clip_at_zero and sd > 0:
            a = mu / sd
            Phi = 0.5 * (1 + math.erf(a / math.sqrt(2)))
            phi = math.exp(-a * a / 2) / math.sqrt(2 * math.pi)
            m1 = mu * Phi + sd * phi
            m2 = (mu ** 2 + sd ** 2) * Phi + mu * sd * phi
        else:
            m1, m2 = mu, mu ** 2 + sd ** 2
        mean_game, var_game = p * m1, p * m2 - (p * m1) ** 2
        rows[r.Player] = {"Theory_Mean": g * mean_game, "Theory_SD": math.sqrt(g * var_game)}
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("Player")


def simulate_weekly_totals_shock(players, n, rng, rho, clip_at_zero=CLIP_AT_ZERO):
    """Like simulate_weekly_totals, but teammates' game scores are correlated.

    For each NBA team (TEAM_ID) and each of its games in the week, one shared
    shock Z ~ Normal(0, 1) is drawn. A player's score in that game is
    Mean + SD * (sqrt(rho) * Z + sqrt(1 - rho) * e), e independent, so two
    teammates' (unclipped) scores in the same game have correlation rho.
    Availability stays independent. Players on the same TEAM_ID must have the
    same Games (true when Games comes from the team schedule). All team shocks
    are drawn first (teams in sorted order), then players in row order.
    """
    games_by_team = players.groupby("TEAM_ID")["Games"].agg(["min", "max"])
    if (games_by_team["min"] != games_by_team["max"]).any():
        raise ValueError("teammates must have the same number of games")
    shocks = {t: rng.standard_normal(size=(n, int(g)))
              for t, g in games_by_team["max"].sort_index().items()}
    a, b = np.sqrt(rho), np.sqrt(1.0 - rho)
    totals = {}
    for r in players.itertuples():
        g = int(r.Games)
        if g == 0:
            totals[r.Player] = np.zeros(n)
            continue
        z = a * shocks[r.TEAM_ID] + b * rng.standard_normal(size=(n, g))
        pts = float(r.Mean_PPG) + float(r.Std_PPG) * z
        if clip_at_zero:
            pts = np.maximum(pts, 0.0)
        played = rng.random(size=(n, g)) < float(r.Avail)
        totals[r.Player] = (pts * played).sum(axis=1)
    return totals
