"""Re-run Experiment 1 (50 leagues, k = 10 and 5) with a changed player model.

Examples (each about 8 min with --workers 6 at n = 200,000):
  # non-stationarity: recency-weighted estimators, same week
  python -m fantasy_experiment.run_exp1_variant --tag last15 --estimator last15 --workers 6
  python -m fantasy_experiment.run_exp1_variant --tag ewma10 --estimator ewma10 --workers 6
  # backtest week (estimates from games before Jan 19; real outcomes attached)
  python -m fantasy_experiment.run_exp1_variant --tag bt_season --estimator season \\
      --week-start 2026-01-19 --week-end 2026-01-25 --actual --workers 6
  # sensitivity
  python -m fantasy_experiment.run_exp1_variant --tag sd150 --sd-mult 1.5 --workers 6
  python -m fantasy_experiment.run_exp1_variant --tag av080 --avail-mult 0.8 --workers 6
  # teammate correlation (optional)
  python -m fantasy_experiment.run_exp1_variant --tag rho020 --rho 0.2 --workers 6

The leagues are the Experiment 1 leagues: same seed, same child generator per
league, same draft (baseline estimates before --draft-cutoff, default
2026-01-12). Only the simulation inputs change. With the default settings
(season estimator, multipliers 1, Jan 12-18) the output equals Experiment 1.

Saves outputs/variant_<tag>_detail.csv (one row per league x k x ordered pair)
and outputs/variant_<tag>_summary.csv (per k, league-bootstrap 95% CIs).
"""
import argparse
import time
from math import comb

import numpy as np

from . import config
from .data_prep import load_gamelog
from .draft import N_ROUNDS
from .multileague import bootstrap_summary, map_leagues
from .variants import actual_week_points, draft_estimates, variant_inputs, variant_league


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tag", required=True)
    p.add_argument("--gamelog", default=str(config.RAW_GAMELOG))
    p.add_argument("--week-start", default="2026-01-12")
    p.add_argument("--week-end", default="2026-01-18")
    p.add_argument("--cutoff", help="estimates use games before this date (default: week start)")
    p.add_argument("--draft-cutoff", default="2026-01-12")
    p.add_argument("--estimator", default="season", choices=["season", "last15", "ewma10"])
    p.add_argument("--sd-mult", type=float, default=1.0)
    p.add_argument("--avail-mult", type=float, default=1.0)
    p.add_argument("--rho", type=float, default=0.0, help="teammate score correlation (shared team shock)")
    p.add_argument("--actual", action="store_true", help="attach real outcomes of the week")
    p.add_argument("--leagues", type=int, default=config.N_LEAGUES)
    p.add_argument("--starters", type=int, nargs="+", default=list(config.STARTERS_COMPARE))
    p.add_argument("--n", type=int, default=config.N_SIM)
    p.add_argument("--seed", type=int, default=config.SEED)
    p.add_argument("--workers", type=int, default=1)
    args = p.parse_args(argv)

    gl = load_gamelog(args.gamelog)
    est = draft_estimates(gl, args.draft_cutoff)
    sim_est = variant_inputs(gl, args.week_start, args.week_end, args.cutoff, args.estimator,
                             args.sd_mult, args.avail_mult)
    actual = actual_week_points(gl, args.week_start, args.week_end) if args.actual else None
    rng = np.random.default_rng(args.seed)
    t0 = time.time()
    detail = map_leagues(variant_league, rng, args.leagues, args.workers,
                         progress=lambda i: print(f"league {i} done ({time.time() - t0:.0f}s)", flush=True),
                         est=est, sim_est=sim_est, ks=tuple(args.starters), n=args.n, actual=actual,
                         rho=args.rho)
    summary, _ = bootstrap_summary(detail, rng)
    summary.insert(1, "Lineups_per_decision", [comb(N_ROUNDS, k) for k in summary["Starters"]])
    for col, val in (("Tag", args.tag), ("Estimator", args.estimator), ("SD_Mult", args.sd_mult),
                     ("Avail_Mult", args.avail_mult), ("Rho", args.rho), ("Week_Start", args.week_start), ("N_Sim", args.n)):
        summary.insert(0, col, val)
        detail[col] = val

    detail.to_csv(config.OUTPUT_DIR / f"variant_{args.tag}_detail.csv", index=False)
    summary.to_csv(config.OUTPUT_DIR / f"variant_{args.tag}_summary.csv", index=False)
    print(summary.T.to_string(header=False))
    print(f"Saved outputs/variant_{args.tag}_*.csv ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
