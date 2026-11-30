"""Describe the leagues used in Experiment 1 (who was drafted, model inputs).

Run:  python -m fantasy_experiment.league_rosters --week-start 2026-01-12 --week-end 2026-01-18

Example league (data/rosters.csv, the seed-42 draft used by run_exp1 and
run_exp1_pairs): every player with NBA team, model inputs for the week and
whether he is in his team's points-pick lineup.

Multi-league run: re-creates the 50 drafts of run_exp1_leagues (same seed, no
simulation), checks them against that run's saved picks, and summarizes how
often each player was drafted.

Saves outputs/league_example.csv, outputs/leagues_rosters.csv,
outputs/leagues_player_counts.csv.
"""
import argparse

import numpy as np
import pandas as pd

from . import config
from .data_prep import attach_schedule, load_gamelog, player_estimates
from .lineups import top_k_by_expected
from .multileague import draft_leagues


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--gamelog", default=str(config.RAW_GAMELOG))
    p.add_argument("--rosters", default=str(config.ROSTERS_CSV))
    p.add_argument("--week-start", required=True)
    p.add_argument("--week-end", required=True)
    p.add_argument("--leagues", type=int, default=config.N_LEAGUES)
    p.add_argument("--starters", type=int, default=config.N_STARTERS)
    p.add_argument("--seed", type=int, default=config.SEED)
    args = p.parse_args(argv)

    gl = load_gamelog(args.gamelog)
    est = attach_schedule(player_estimates(gl, args.week_start), gl, args.week_start, args.week_end)
    abbr = gl.drop_duplicates("TEAM_ID").set_index("TEAM_ID")["TEAM_ABBREVIATION"]
    est["NBA_Team"] = est["TEAM_ID"].map(abbr)
    est["Exp_Week_Pts"] = est["Mean_PPG"] * est["Avail"] * est["Games"]
    cols = ["Player", "NBA_Team", "GP", "Mean_PPG", "Std_PPG", "Avail", "Games", "Exp_Week_Pts"]

    # Example league
    ros = pd.read_csv(args.rosters)[["Team", "Player"]]
    ex = ros.merge(est[cols], on="Player", how="left")
    starters = set()
    for team in ex["Team"].unique():
        starters |= set(top_k_by_expected(ex[ex["Team"] == team], args.starters))
    ex["Points_Pick_Starter"] = ex["Player"].isin(starters)
    order = pd.read_csv(config.OUTPUT_DIR / "draft_order.csv")[["Player", "Pick", "Round"]]
    ex = ex.merge(order, on="Player", how="left").sort_values(["Team", "Pick"])

    # 50 leagues
    drafts = draft_leagues(est, np.random.default_rng(args.seed), args.leagues)
    drafts = drafts.merge(est[["Player", "NBA_Team", "Games"]], on="Player", how="left")
    detail_path = config.OUTPUT_DIR / "exp1_leagues_detail.csv"
    if detail_path.exists():                     # consistency check with the saved run
        det = pd.read_csv(detail_path)
        roster_sets = drafts.groupby(["League", "Team"])["Player"].apply(set).to_dict()
        bad = sum(not set(r.Best_Pts.split(", ")) <= roster_sets[(r.League, r.Team_X)]
                  for r in det.itertuples())
        print(f"Check vs saved 50-league run: {len(det) - bad} of {len(det)} points picks "
              f"come from the re-created rosters")
    counts = (drafts.groupby(["Player", "NBA_Team"])
              .agg(Leagues=("League", "nunique"), Mean_Pick=("Pick", "mean"))
              .reset_index().sort_values(["Leagues", "Mean_Pick"], ascending=[False, True]))

    config.OUTPUT_DIR.mkdir(exist_ok=True)
    ex.to_csv(config.OUTPUT_DIR / "league_example.csv", index=False)
    drafts.to_csv(config.OUTPUT_DIR / "leagues_rosters.csv", index=False)
    counts.to_csv(config.OUTPUT_DIR / "leagues_player_counts.csv", index=False)

    print(f"\nExample league: {len(ex)} players, {ex['NBA_Team'].nunique()} NBA teams")
    print(ex.groupby("Team").agg(Players=("Player", "size"), Mean_PPG=("Mean_PPG", "mean"),
                                 Games=("Games", "sum")).round(1).to_string())
    print(f"\n50 leagues: {counts['Player'].nunique()} distinct players drafted "
          f"(pool {int((est['GP'] >= 25).sum())}); drafted in all {args.leagues}: "
          f"{int((counts['Leagues'] == args.leagues).sum())}; in at most 5: "
          f"{int((counts['Leagues'] <= 5).sum())}")
    print("Saved outputs/league_example.csv, outputs/leagues_rosters.csv, outputs/leagues_player_counts.csv")


if __name__ == "__main__":
    main()
