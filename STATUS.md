# STATUS: final stretch (branch `final-stretch`)

Last updated: Dec 16, 2026, afternoon (verification and packaging done; see the section below). Final report due Dec 16, 11 PM PT.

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
- Follow-ups (Dec 16): CLAUDE.md "1 of 30" -> "7 of 30"; teammate-pair count `teammate_pairs.py` -> `outputs/teammate_pairs{,_detail}.csv`, `outputs/teammate_sd_effect.csv`; Jokić exclusion `jokic_check.py` -> `outputs/ns_jokic_check.csv`. Drafts updated.
- 45 tests pass (`python -m unittest discover -s fantasy_experiment/tests -t .`).
- Experiment 2 (waiver add) not done, as instructed; it is listed as next steps in discussion.md.

## Verification and packaging (Dec 16)
- CLAUDE.md: the stale "gain about 0.05 pts" replaced with the 50-league numbers (9.5% differ at 10 starters, +0.18 pct. pts when they differ; `exp1_leagues_summary.csv`) and "7 of 30 pairs differ in the example league".
- Number audit `verify_numbers.py`: every number in `final_report_drafts/*.md` (including HANDOFF.md) checked against its cited CSV. Final: 0 FAIL, 0 NO-SOURCE. It found 8 wrong values (e.g. 0.852 -> 0.851, 5.5 -> 5.4, two HANDOFF CIs) and 1 unsourced claim (run times); all fixed. Full table in `final_report_drafts/verification_report.md`.
- Independent review by a fresh subagent: 19 findings, including 2 high (an "our rates are conservative" claim that had the direction backwards, and Brier 0.199 -> 0.198). 17 fixed, 1 softened (availability non-stationarity: no stationary benchmark computed, because that would be new analysis), 1 not an error (Giannis and Wembanyama's identical second-half means are a coincidence: different games, same 570.6 total).
- Reproducibility: re-running league 1 of Experiment 1 and the full SD x 1.5 run from scratch reproduced the saved CSVs exactly (0 differing cells; `outputs/repro_check.csv`).
- Tests: 45 of 45 pass.
- Figures: `make_figures.py` -> `final_report_drafts/figures/fig1-5` (U-shape, example decision, recency vs objective, backtest calibration, sensitivity). Colours navy/orange/blue as requested. Node is not installed, so the palette validator was not run.
- `final_report_drafts/HANDOFF.md`: self-contained summary for the slide builder. Its tables are generated from CSVs by `handoff_tables.py`.

## Key findings so far (one line each)
- Spearman(mu_L, P(win)) over all lineups: 0.997 (k=10), 0.991 (k=5); top 20: Kendall 0.90 / 0.86 (`corr_summary.csv`).
- Top-20 correlation is highest in near-even to mildly favoured matchups and lowest for clear underdogs (Kendall 0.79 / 0.72); it resembles, but does not mirror, the disagreement U (`corr_by_balance.csv`).
- Normal approximation error: mean 0.0008-0.0010, max 0.010; its argmax equals the simulated pick in 1,477-1,478 of 1,500 decisions (`corr_normal_approx.csv`).
- Probit: mean alone R^2 median 0.997 / 0.987; SD explains 85-91% of the remainder (`corr_probit.csv`).
- When picks differ: 1.3 / 2.6 expected pts given up; SD moves in the theory direction in 97.9% / 99.3%; win-prob pick always in top 5 by expected points (`corr_picks_differ.csv`).
- Drift: 7 of 97 drafted players (7.2%) have p < 0.05 for a first- vs second-half mean change, 0 after BH; pool 44 of 298 (14.8%), 0 after BH (`ns_drift_summary.csv`).
- Estimator changes the points pick in 61% (last15) / 41% (ewma10) of decisions at k=10, 88% / 68% at k=5, versus 5-14% for objective choice (`ns_estimator_changes_pick.csv`).
- With recency estimators win prob still changes a minority of decisions; gain when differ +0.18-0.19 pts (k=10), but +1.04 pts at k=5 with last15, driven by favourites benching Jokić (recent avail 0.53) (`ns_recency_exp1.csv`, `ns_recency_top_gains.csv`).
- Backtest Jan 19-25: Brier at k=10 season 0.198, last15 0.204, ewma10 0.181 (coin flip 0.25); season over-predicts lineup totals by +18 (k=10); 90% intervals cover 71-85% (lineups), 81-87% (players): variance understated (`ns_backtest_*.csv`).
- Real-data convergence slope -0.508; CRN cuts variance of a lineup difference ~3.8x (`convergence_real_summary.csv`).
- Sensitivity: SD x0.75 -> x1.5 lowers disagreement 12.3% -> 8.3% (k=10) and the gain when they differ 0.20 -> 0.10 pct. pts; more noise pushes matchups toward even (`sens_summary.csv`, `sens_balance.csv`).
- Availability x0.8 cuts disagreement by 40-58% (9.5% -> 5.7% k=10; 9.0% -> 3.8% k=5) and cuts the gain by about two thirds: the most influential input (`sens_summary.csv`).
- Teammate shock rho = 0.1, 0.2: no measurable change (k=10 differ 9.9%, 9.5% vs 9.5%) (`sens_summary.csv`).
- Teammate pairs: 10-man lineups have 1.32 NBA-teammate pairs on average (82% have >= 1), 5-man 0.34; cross pairs with the opponent 2.62 / 0.70 (`teammate_pairs.csv`). The shock raises lineup SD by only +0.5% / +1.0% (rho 0.1 / 0.2, k=10) and cancels in the difference (mean change 0.0%) (`teammate_sd_effect.csv`). The "few teammates" explanation was wrong and has been replaced.
- Jokić: last15 k=5 gain when differ +1.04 overall, +0.56 (0.41-0.74) without decisions where he is in either pick, +2.32 with him; he supplies 61% of the total gain (season 13%, ewma10 17%) (`ns_jokic_check.csv`).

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
17. **Jokić check is a re-analysis, not a new simulation**: removing decisions does not change the others. "Involving Jokić" = he starts in the points pick or the win-prob pick. Leagues with no such decision count as 0 decisions in the bootstrap (generator 42).
18. **Teammate pairs use the TEAM_ID the simulation used** (season estimator, Jan 12-18 schedule). The SD effect is an approximation (unclipped scores); it is not used in any simulation.
12. **Lineup-level cache** `data/derived/corr_lineups.csv.gz` (2.4M rows) is git-ignored, and so is `logs/`.

## Problems
- The machine has 2 performance and 4 efficiency cores. The original evaluator took ~100 min per 50-league run with 6 workers, so I wrote `fastpairs.py` (exact, see above).

## Read this first

**The five most important findings**
1. **Expected points and win probability are almost the same ranking.** Spearman 0.997 (k=10) / 0.991 (k=5) over all lineups. The relationship loosens at the top (top-20 Kendall 0.90 / 0.86, lowest for clear underdogs). A two-moment normal formula reproduces simulated P(win) to about 0.1 percentage point, and its derivative (sign of -(mu_L - mu_O)) explains the U-shape (`corr_*.csv`, `results_correlation.md`).
2. **Non-stationarity matters more than the objective.** Switching to a recency estimator changes the points pick in 41-61% of decisions (k=10), against 5-14% for switching objective. Availability is the unstable input (`ns_estimator_changes_pick.csv`, `ns_estimates_summary.csv`).
3. **The backtest (Jan 19-25, one week) shows informative forecasts with understated variance.** Brier 0.18-0.20 at k=10 vs 0.25 for a coin flip. 90% intervals cover only 71-85% of real lineup totals. The season estimator over-predicts by +18 pts (`ns_backtest_*.csv`).
4. **The headline result is robust.** In every sensitivity setting the picks agree in about 88-96% of decisions, and the held-out gain when they differ is positive but below 0.5 pct. pts. With recency estimators they agree in at least 86%; the gain stays at +0.18-0.19 at k=10 but reaches +0.60 (ewma10) and +1.04 (last15) at k=5. The +1.04 is mostly one player: without Jokić decisions it is +0.56 (`sens_summary.csv`, `ns_recency_exp1.csv`).
5. **More noise means less disagreement, and availability matters most.** SD x1.5 or availability x0.8 pushes matchups toward even, where variance is worth nothing (`sens_balance.csv`). Teammate correlation at rho <= 0.2 changes nothing measurable: the added covariance is small and cancels between the two lineups (`teammate_sd_effect.csv`).

**Check by hand**
- **CLAUDE.md fixed to "7 of 30".** The same sentence still says "gain about 0.05 pts", but the 7 differing pairs in `outputs/exp1_pairs.csv` have a mean held-out gain of 0.53 pct. pts (range 0.21-0.91). I did not change it, because you asked only for the count; that sentence also now says old and current drafts both give 7 of 30.
- **Mean predicted backtest P(win) is exactly 0.5** because every ordered pair appears in both directions (mirror symmetry). The Brier score is still valid, but the calibration table is symmetric by construction (`ns_backtest_calibration.csv`).
- **Jokić check done**: the drafts now present the +1.04 as mostly one player (61% of the gain; +0.56 without him), see `ns_jokic_check.csv` and `results_nonstationarity.md` (c)(3).
- **The pooled fixed-effects probit's sigma coefficient for favourites is positive** (theory says negative). It is confounded by collinearity with mu, so do not interpret it. Per-decision results are in `corr_probit.csv`.
- **The per-decision probit sigma sign matches theory in only 62% / 51%** of decisions. The draft explains why (mixed signs across lineups, collinearity), but read that paragraph in `results_correlation.md`.
- **rho explanation checked and replaced** (not "few teammates": 82% of 10-man lineups have one or more pairs). The SD effect uses an unclipped-score covariance formula, tested against the simulator to within 5%.
- **Variant detail CSVs are committed** (~2.4 MB each, 12 files) so that every number traces to a file. Delete them from git if size matters. They are reproducible with `run_final.sh`.
- Commit 41c898d "pre final-stretch" (adds report/draft_report.pdf) was already on the branch base. It is yours and harmless.
- The branch `final-stretch` was pushed to origin on Dec 16 at your request. Nothing was merged into main.
