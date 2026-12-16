# STATUS: final stretch (branch `final-stretch`)

Last updated: Dec 15, 2026, ~22:30 PT. Final report due Dec 16, 11 PM PT.

## Done
- Branch `final-stretch` created from `main` (81aaa1e).
- New helpers: `stats_utils.py` (Spearman, Kendall tau-b, Welch t-test with an exact t CDF, BH, cluster bootstrap; numpy only).
- `multileague.map_leagues`: runs leagues in a process pool. Child generator i is identical whether serial or parallel (tested).
- `fastpairs.py`: exact fast version of `run_all_pairs`. It gives bit-identical output to Experiment 1 for leagues 1 and 2 (every column, checked against `outputs/exp1_leagues_detail.csv`) and passes an equality test with many forced ties. It is about 3x faster.
- Drift test (task 2a) done: `outputs/ns_drift_*.csv`, `outputs/ns_drift.png`.
- **Task 1 (correlation) done and committed** (b9cd2bb): `outputs/corr_*.csv`, `corr_by_balance.png`, `corr_example.png`; draft `final_report_drafts/results_correlation.md`.
- **Task 2 (non-stationarity) done and committed** (3544287): `outputs/ns_*`, `outputs/variant_{last15,ewma10,bt_*}_*`; draft `final_report_drafts/results_nonstationarity.md`.
- Real-data convergence + CRN check: `outputs/convergence_real*.{csv,png}` (optional task 4b).
- **Task 3 (sensitivity) and task 4 (teammate rho) done**: `outputs/sens_summary.{csv,png}`, `outputs/sens_balance.csv`, `outputs/variant_{sd*,av*,rho*}_*`; draft `final_report_drafts/results_sensitivity.md`.
- All writing deliverables drafted in `final_report_drafts/`: results_correlation, results_nonstationarity, results_sensitivity, limitations_rewrite, discussion, slides_outline. README commands and status checklist updated; CLAUDE.md Status updated.
- 39 tests pass (`python -m unittest discover -s fantasy_experiment/tests -t .`).
- Experiment 2 (waiver add) not done, as instructed; it is listed as next steps in discussion.md.

## Key findings so far (one line each)
- Spearman(mu_L, P(win)) over all lineups: 0.997 (k=10), 0.991 (k=5); top 20: Kendall 0.90 / 0.86 (`corr_summary.csv`).
- Top-20 correlation is an inverted U in matchup balance (lowest for clear underdogs: Kendall 0.79 / 0.72), mirroring the disagreement U (`corr_by_balance.csv`).
- Normal approximation error: mean 0.0008-0.0010, max 0.010; its argmax equals the simulated pick in 1,477-1,478 of 1,500 decisions (`corr_normal_approx.csv`).
- Probit: mean alone R^2 median 0.997 / 0.987; SD explains 85-91% of the remainder (`corr_probit.csv`).
- When picks differ: 1.3 / 2.6 expected pts given up; SD moves in the theory direction in 97.9% / 99.3%; win-prob pick always in top 5 by expected points (`corr_picks_differ.csv`).
- Drift: 7 of 97 drafted players (7.2%) have p < 0.05 for a first- vs second-half mean change, 0 after BH; pool 44 of 298 (14.8%), 0 after BH (`ns_drift_summary.csv`).
- Estimator changes the points pick in 61% (last15) / 41% (ewma10) of decisions at k=10, 88% / 68% at k=5, versus 5-14% for objective choice (`ns_estimator_changes_pick.csv`).
- With recency estimators win prob still changes a minority of decisions; gain when differ +0.18-0.19 pts (k=10), but +1.04 pts at k=5 with last15, driven by favourites benching Jokić (recent avail 0.53) (`ns_recency_exp1.csv`, `ns_recency_top_gains.csv`).
- Backtest Jan 19-25: Brier at k=10 season 0.199, last15 0.204, ewma10 0.181 (coin flip 0.25); season over-predicts lineup totals by +18 (k=10); 90% intervals cover 71-85% (lineups), 81-87% (players): variance understated (`ns_backtest_*.csv`).
- Real-data convergence slope -0.508; CRN cuts variance of a lineup difference ~3.8x (`convergence_real_summary.csv`).
- Sensitivity: SD x0.75 -> x1.5 lowers disagreement 12.3% -> 8.3% (k=10) and the gain when they differ 0.20 -> 0.10 pct. pts; more noise pushes matchups toward even (`sens_summary.csv`, `sens_balance.csv`).
- Availability x0.8 roughly halves disagreement (9.5% -> 5.7% k=10; 9.0% -> 3.8% k=5) and cuts the gain by about two thirds: the most influential input (`sens_summary.csv`).
- Teammate shock rho = 0.1, 0.2: no measurable change (k=10 differ 9.9%, 9.5% vs 9.5%) (`sens_summary.csv`).

## Running
- Nothing. All runs finished at 22:14 PT on Dec 15.

## Runs
| Run | Script | Status |
|---|---|---|
| Correlation (re-creates Exp 1, keeps every lineup) | `run_corr` | done (18:18-19:00); 0 pick mismatches vs Exp 1 |
| last15, ewma10 (Jan 12-18) | `run_exp1_variant` | done |
| bt_season, bt_last15, bt_ewma10 (Jan 19-25 backtest) | `run_exp1_variant --actual` | done |
| sd075, sd125, sd150, av090, av080 | `run_exp1_variant` | done (20:18-21:39), n = 200,000 (no reduction needed) |
| rho010, rho020 (optional) | `run_exp1_variant --rho` | done (21:39-22:14) |
| Sensitivity summary + balance table | `run_sensitivity` | done |

## Decisions made (all flagged for your review)
1. **No scipy.** Rank correlations, the t CDF (regularized incomplete beta) and BH are implemented in numpy and unit-tested against hand or table values.
2. **Correlation uses the selection-run P(win)** (the estimates the decision maker sees). For the top 20 lineups it is also computed on the independent evaluation run as a Monte Carlo noise check.
3. **mu_L is the exact mean including the clip at 0** (`model.weekly_theory`). The points pick is still defined by the unclipped Mean x Avail x Games, as in Experiment 1. Clipping moves a player's weekly mean by at most 0.12 pts.
4. **"Top 20" = the 20 lineups with the highest exact mu_L** in each decision.
5. **Probit regression**: per decision, OLS of Phi^-1(P_sel) on mu_L, then on mu_L + sigma_L. Lineups with P_sel outside [0.001, 0.999] are dropped, because the probit of a Monte Carlo 0 or 1 is infinite or pure noise. The pooled fit with decision fixed effects is run separately for favourites and underdogs, because sigma's effect has opposite signs in the two.
6. **Balance bins** = held-out P(win) of the points pick (same as `exp1_balance`).
7. **Bootstrap generator** for the correlation summaries: `default_rng(43)`, kept separate from the simulation generator (42), so that re-analysis from the cache gives identical numbers.
8. **Variant runs keep the Experiment 1 rosters.** The draft always uses full-season estimates before Jan 12 with the same child generator, so only the player model changes, and the backtest week uses the same 50 leagues.
9. **Recency estimators.** last15 takes Mean and SD from the last 15 games played, and Avail = share of the current team's last 15 games played. ewma10 uses weights 0.5^(age/10) over games played (Mean, SD) and over team games (Avail). The player set and the season GP are unchanged.
10. **Drift test** splits each player's games before Jan 12 into the first floor(n/2) games and the rest. Players: the 97 drafted in at least one league (main), plus the 298-player pool.
11. **Teammate shock (optional task):** one Normal(0,1) shock per NBA team and game, so teammates' game scores have correlation rho. Availability stays independent.
13. **Backtest grading**: no CIs on Brier scores (one real week; all decisions share it). Lineup totals scored once per team per league (300 per k). Player-level MAE difference CIs bootstrap over players (still one week).
14. **Variant outputs committed** (`outputs/variant_*_detail.csv`, about 2.4 MB each) so every number in the drafts traces to a file.
15. **Sensitivity multipliers apply to every player equally and only to the simulation**, not the draft, so rosters stay fixed. Availability x m is capped at 1.
16. **Balance table added to the sensitivity analysis** (`sens_balance.csv`, not in the original spec) to check the explanation that more noise means fewer disagreements.
12. **Lineup-level cache** `data/derived/corr_lineups.csv.gz` (2.4M rows) is git-ignored, and so is `logs/`.

## Problems
- The machine has 2 performance and 4 efficiency cores. The original evaluator took ~100 min per 50-league run with 6 workers, so I wrote `fastpairs.py` (exact, see above).

## Read this first

**The five most important findings**
1. **Expected points and win probability are almost the same ranking.** Spearman 0.997 (k=10) / 0.991 (k=5) over all lineups. The relationship loosens at the top (top-20 Kendall 0.90 / 0.86, lowest for clear underdogs). A two-moment normal formula reproduces simulated P(win) to about 0.1 percentage point, and its derivative (sign of -(mu_L - mu_O)) explains the U-shape (`corr_*.csv`, `results_correlation.md`).
2. **Non-stationarity matters more than the objective.** Switching to a recency estimator changes the points pick in 41-61% of decisions (k=10), against 5-14% for switching objective. Availability is the unstable input (`ns_estimator_changes_pick.csv`, `ns_estimates_summary.csv`).
3. **The backtest (Jan 19-25, one week) shows informative forecasts with understated variance.** Brier 0.18-0.20 at k=10 vs 0.25 for a coin flip. 90% intervals cover only 71-85% of real lineup totals. The season estimator over-predicts by +18 pts (`ns_backtest_*.csv`).
4. **The headline result is robust.** In every sensitivity setting the picks agree in about 88-96% of decisions, and the held-out gain when they differ is positive but below 0.5 pct. pts. With recency estimators they agree in at least 86%; the gain stays at +0.18-0.19 at k=10 but reaches +0.60 (ewma10) and +1.04 (last15) at k=5, driven largely by Jokić's recent availability (`sens_summary.csv`, `ns_recency_exp1.csv`).
5. **More noise means less disagreement, and availability matters most.** SD x1.5 or availability x0.8 pushes matchups toward even, where variance is worth nothing (`sens_balance.csv`). Teammate correlation at rho <= 0.2 changes nothing measurable.

**Check by hand**
- **CLAUDE.md "Known limitations" is stale**: it says the current draft has "1 of 30" pairs differing, but `outputs/exp1_pairs.csv` shows 7 of 30. I did not edit that sentence; please confirm which is right before it goes into the report.
- **Mean predicted backtest P(win) is exactly 0.5** because every ordered pair appears in both directions (mirror symmetry). The Brier score is still valid, but the calibration table is symmetric by construction (`ns_backtest_calibration.csv`).
- **last15 availability can be extreme** (e.g. Jokić 0.53). The +1.04 pct. pts gain at k=5 with last15 comes largely from that one player (`ns_recency_top_gains.csv`). Decide whether to headline it.
- **The pooled fixed-effects probit's sigma coefficient for favourites is positive** (theory says negative). It is confounded by collinearity with mu, so do not interpret it. Per-decision results are in `corr_probit.csv`.
- **The per-decision probit sigma sign matches theory in only 62% / 51%** of decisions. The draft explains why (mixed signs across lineups, collinearity), but read that paragraph in `results_correlation.md`.
- **The rho explanation is unverified**: "few NBA teammates on one fantasy roster" is a likely reason the shock does nothing. I did not count those pairs.
- **Variant detail CSVs are committed** (~2.4 MB each, 12 files) so that every number traces to a file. Delete them from git if size matters. They are reproducible with `run_final.sh`.
- Commit 41c898d "pre final-stretch" (adds report/draft_report.pdf) was already on the branch base. It is yours and harmless.
- Nothing was pushed or merged.
