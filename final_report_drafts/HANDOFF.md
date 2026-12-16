# Handoff: numbers, tables, figures and caveats for the final slides

For whoever builds the final presentation. It is self-contained: you do not
need the repository. Every number below was copied from a CSV produced by the
project code (file named next to it, all in `outputs/`). It was checked
automatically by `fantasy_experiment/verify_numbers.py`; see
`verification_report.md`. Figures are the PNG files in
`final_report_drafts/figures/`, sent with this document.

## The project in three sentences

A fantasy basketball manager picks which players start each week. We
compare two rules: start the lineup with the most expected fantasy points,
or start the lineup with the highest simulated probability of beating this
week's opponent. Using a Monte Carlo model of real NBA game logs (2025 to 2026 season)
(each player: Bernoulli "plays this game" x Normal fantasy score), we
simulate 50 drafted 6-team leagues and every ordered matchup in them (30 per
league), for 10 and 5 starters out of 13.

**Setup used everywhere unless stated:** week of Jan 12-18, 2026; 1,500
decisions per lineup size (50 leagues x 30 ordered pairs); n = 200,000
simulated weeks per run; picks made on one simulation run, gains measured
on an independent run ("held-out gain", which avoids the winner's curse);
95% CIs from a bootstrap over leagues (10,000 resamples). Gains are in
percentage points (pct. pts) of win probability.

## Headline numbers

<!-- BEGIN HEADLINE -->
| Finding | Number | Source CSV |
|---|---|---|
| Picks differ (win prob. vs expected points), 10 starters | 9.5% of decisions (95% CI 7.2-11.9%) | `exp1_leagues_summary.csv` |
| Picks differ, 5 starters | 9.0% (6.7-11.6%) | `exp1_leagues_summary.csv` |
| Held-out gain when the picks differ, 10 starters | +0.18 pct. pts (0.14-0.22) | `exp1_leagues_summary.csv` |
| Held-out gain when the picks differ, 5 starters | +0.34 pct. pts (0.25-0.43) | `exp1_leagues_summary.csv` |
| Rank correlation (Spearman) of expected points and P(win), all lineups | 0.997 (10 starters), 0.991 (5) | `corr_summary.csv` |
| Kendall's tau among the top 20 lineups by expected points | 0.899 (10), 0.857 (5) | `corr_summary.csv` |
| Top-20 Kendall for clear underdogs (points-pick P(win) 0-0.2) | 0.786 (10), 0.715 (5) | `corr_by_balance.csv` |
| Normal approximation Phi((mu_L - mu_O)/sqrt(sigma_L^2 + sigma_O^2)): mean abs. error of P(win) | 0.0008 (10), 0.0010 (5) | `corr_normal_approx.csv` |
| Its best lineup = the simulated win-prob. pick | 1,477 and 1,478 of 1,500 decisions | `corr_normal_approx.csv` |
| Expected points given up by the win-prob. pick when picks differ | 1.30 (10), 2.62 (5) per week | `corr_picks_differ.csv` |
| Win-prob. pick moves SD in the direction theory predicts | 97.9% (10), 99.3% (5) of differing decisions | `corr_picks_differ.csv` |
| Drift test, first vs second half (97 drafted players) | 7 players (7.2%) at p < 0.05; 0 after BH correction | `ns_drift_summary.csv` |
| Points pick changes when the estimator changes (10 starters) | 61.3% (last 15 games), 41.3% (EWMA) | `ns_estimator_changes_pick.csv` |
| Same, 5 starters | 87.7% (last 15), 68.3% (EWMA) | `ns_estimator_changes_pick.csv` |
| Backtest Jan 19-25, Brier score, 10 starters (coin flip 0.25) | 0.198 season, 0.204 last 15, 0.181 EWMA | `ns_backtest_brier.csv` |
| Backtest 90% interval coverage of real lineup totals | 71.0-84.7% | `ns_backtest_totals.csv` |
| SD x 1.5: picks differ, 10 starters | 8.3% (vs 9.5% baseline) | `sens_summary.csv` |
| Availability x 0.8: picks differ | 5.7% (10), 3.8% (5) | `sens_summary.csv` |
| Teammate correlation rho = 0.2: picks differ, 10 starters | 9.5% (vs 9.5% baseline) | `sens_summary.csv` |
| Convergence: slope of CI half-width vs n (log-log), real data | -0.508 (theory -0.5) | `convergence_real_summary.csv` |
| Common random numbers: variance reduction for a lineup difference (one matchup, T5 vs T4) | 3.78x | `convergence_real_summary.csv` |
<!-- END HEADLINE -->

**One-sentence answer to the research question:** the two rules pick the
same lineup about 9 times in 10. When they differ, the win-probability pick
wins slightly more often on independent simulations (+0.18 to +0.34 pct.
pts), mostly in lopsided matchups (`exp1_leagues_summary.csv`,
`exp1_balance.csv`).

## Key tables

**Table H1. Where the picks differ, by matchup balance** (`exp1_balance.csv`;
balance = held-out P(win) of the expected-points lineup)

<!-- BEGIN H1 -->
| Balance | Picks differ, 10 starters (95% CI) | Picks differ, 5 starters (95% CI) |
|---|---|---|
| 0.0-0.2 (clear underdog) | 13.5% (7.8-20.2%) | 18.6% (10.9-27.4%) |
| 0.2-0.4 | 7.1% (3.8-10.6%) | 9.3% (5.7-13.1%) |
| 0.4-0.6 (even) | 2.8% (0.9-5.4%) | 1.7% (0.3-3.6%) |
| 0.6-0.8 | 5.8% (2.6-9.4%) | 6.3% (3.5-9.5%) |
| 0.8-1.0 (clear favourite) | 18.9% (12.2-26.2%) | 10.4% (5.7-15.7%) |
<!-- END H1 -->

**Table H2. Objective vs estimator** (`ns_recency_exp1.csv`,
`ns_estimator_changes_pick.csv`)

<!-- BEGIN H2 -->
| Estimator of player inputs | Starters | Picks differ (win prob. vs points) | Gain when they differ, pct. pts (95% CI) | Points pick changes vs season estimator |
|---|---|---|---|---|
| Full season (baseline) | 10 | 9.5% | +0.18 (0.14-0.22) | n/a |
| Last 15 games | 10 | 9.1% | +0.18 (0.14-0.24) | 61.3% |
| EWMA, half-life 10 games | 10 | 5.5% | +0.19 (0.13-0.26) | 41.3% |
| Full season (baseline) | 5 | 9.0% | +0.34 (0.25-0.43) | n/a |
| Last 15 games | 5 | 14.3% | +1.04 (0.78-1.32) | 87.7% |
| EWMA, half-life 10 games | 5 | 11.8% | +0.60 (0.44-0.78) | 68.3% |
<!-- END H2 -->

**Table H3. Backtest, Jan 19-25, 2026** (`ns_backtest_brier.csv`,
`ns_backtest_totals.csv`, `ns_backtest_players.csv`; one real week)

<!-- BEGIN H3 -->
| Estimator | Brier, 10 starters | Brier, 5 starters | Lineup bias (pred. - actual), 10 starters | 90% coverage, lineups, 10 / 5 starters | Player 90% coverage | SD of player z-scores (target 1.0) |
|---|---|---|---|---|---|---|
| Full season | 0.198 | 0.213 | +18.3 | 80.7% / 71.0% | 86.6% | 1.30 |
| Last 15 games | 0.204 | 0.255 | +2.4 | 82.0% / 74.3% | 81.4% | 1.33 |
| EWMA | 0.181 | 0.200 | -15.1 | 83.3% / 84.7% | 86.6% | 1.22 |
<!-- END H3 -->

**Table H4. Sensitivity, one setting at a time** (`sens_summary.csv`)

<!-- BEGIN H4 -->
| Setting | Picks differ, 10 starters | Gain when differ, 10 (pct. pts) | Picks differ, 5 starters | Gain when differ, 5 (pct. pts) |
|---|---|---|---|---|
| Baseline | 9.5% | 0.18 | 9.0% | 0.34 |
| SD x 0.75 | 12.3% | 0.20 | 10.5% | 0.44 |
| SD x 1.25 | 8.1% | 0.14 | 7.5% | 0.28 |
| SD x 1.5 | 8.3% | 0.10 | 6.7% | 0.26 |
| Availability x 0.9 | 6.8% | 0.10 | 5.5% | 0.19 |
| Availability x 0.8 | 5.7% | 0.05 | 3.8% | 0.12 |
| Teammate rho = 0.1 | 9.9% | 0.16 | 8.9% | 0.34 |
| Teammate rho = 0.2 | 9.5% | 0.18 | 9.3% | 0.33 |
<!-- END H4 -->

## Figures (in `final_report_drafts/figures/`)

1. **fig1_u_shape.png.** Share of decisions where the two picks differ, by
   matchup balance, with 95% CIs, 10 and 5 starters (`exp1_balance.csv`).
   It is U-shaped: lowest for even matchups (1.7-2.8%), highest for clear
   underdogs and clear favourites (10.4-18.9%). Message: win probability only matters when
   the matchup is lopsided. Data: Table H1.
2. **fig2_example_decision.png.** One decision (league 39, team T5 vs T1,
   10 starters; T5 is the underdog). Left: all 286 possible lineups,
   expected weekly points vs simulated P(win), almost a monotone curve.
   Right: zoom on the top 20. The win-probability pick (orange) has the
   same mean as the expected-points pick (blue, 1,266.4 vs 1,266.5) but a
   higher SD (99.4 vs 92.2), so the underdog's P(win) rises from 19.7% to
   20.5% (selection run). Message: the mean decides almost everything,
   and SD breaks near-ties. Data: `fig_example_lineups.csv`,
   `corr_decisions.csv`.
3. **fig3_recency_vs_objective.png.** Horizontal bars: how often the chosen
   lineup changes when you switch the objective (5.5-14.3%) vs when you
   switch the data estimator (41.3-87.7%) (`ns_recency_exp1.csv`,
   `ns_estimator_changes_pick.csv`). Message: which data you trust
   matters far more than which objective you use. Data: Table H2.
4. **fig4_backtest_calibration.png.** Predicted P(win) vs actual win rate in
   the real week Jan 19-25, by estimator, 10 and 5 starters, with Brier
   scores. Points near the diagonal are well calibrated. EWMA is closest;
   last 15 games is over-confident at the extremes. No CIs (one week; the
   middle bin is 0.5 by construction because each matchup appears from both
   sides). Data: Table H3, `ns_backtest_calibration.csv`.
5. **fig5_sensitivity.png.** 2 x 2 panels: share of decisions that differ,
   and gain when they differ, against the SD multiplier and the
   availability multiplier, with 95% CIs. Both decline as players get
   noisier or less available. Data: Table H4.

## How to explain the mechanism (one slide)

With the normal approximation, P(win) = Phi(d / s), where d = mu_L - mu_O
(our expected total minus the opponent's) and s = sqrt(sigma_L^2 +
sigma_O^2). Its derivative with respect to our lineup's SD has the sign of
-d: an underdog (d < 0) gains from more variance, and a favourite loses from
it. In an even matchup (d = 0) variance is worth nothing, so the two rules
agree. That gives the U-shape. More noise (larger s) pushes every matchup
toward even, which is why the sensitivity runs show fewer disagreements
when SD rises or availability falls (`sens_balance.csv`: the share of
near-even matchups, P(win) 0.4-0.6, goes from 18.9% at SD x 0.75 to 26.7% at
SD x 1.5, 10 starters).

## Open caveats (say these out loud)

1. **The big recency gain is mostly one player (Jokić).** With last-15-game
   estimates at 5 starters, the gain when picks differ is +1.04 pct. pts,
   but decisions where Nikola Jokić is in either pick supply 61% of the
   total gain. Without them the gain is +0.56 (0.41-0.74); with them +2.32
   (1.61-2.99). His availability over his last 15 games was 0.53 vs 0.82
   for the season, so a favourite benches him for a steadier player
   (`ns_jokic_check.csv`, `ns_estimates_drafted.csv`). Present +1.04 as a
   one-star effect, not a general one.
2. **Teammate correlation cancels.** A shared game shock between NBA
   teammates (rho = 0.1, 0.2) changes nothing measurable. It is not that
   lineups lack teammates: 82% of 10-man lineups contain at least one
   teammate pair (mean 1.32 pairs). The shock raises a lineup's SD by only
   about 0.5-1.0% on average, and it cancels in the score difference,
   because our lineup and the opponent's share 2.62 cross-team pairs on
   average, about as many as their combined within-lineup pairs
   (`teammate_pairs.csv`, `teammate_sd_effect.csv`). Only positive score
   correlation was tested; correlated absences were not.
3. **The model's variance is wrong (too small).** In the backtest week the
   90% prediction intervals covered only 71.0-84.7% of real lineup totals
   and 81.4-86.6% of player totals. Real player totals were 1.22-1.33 times
   as variable as predicted (SD of z-scores) (`ns_backtest_totals.csv`,
   `ns_backtest_players.csv`). Likely causes: streaky absences, skewed
   scores and drift. This matters because the win-probability rule acts on
   variance.
4. **Non-stationarity is the main limitation.** Availability is the least
   stable input: recent vs season availability correlates 0.58 (last 15
   games) and 0.78 (EWMA) (`ns_estimates_summary.csv`). Part of that is
   sampling noise (a 15-game share is noisy), and no benchmark for
   stationary availability was computed, so do not call it proof of
   change; the Jokić injury is the clear case. One backtest week
   cannot tell which estimator is best.
5. **Synthetic leagues share players.** 97 distinct players across the 50
   leagues, 60 of them in every league (`leagues_player_counts.csv`). The CIs
   reflect how players are split among teams, not a different player pool.
6. **Scoring is a placeholder points formula**, not the author's real
   9-category league. Positions and daily lineup changes are ignored.
7. **Not done:** Experiment 2 (waiver pickups) is future work.

## Reproducibility (for the methods slide)

- One random generator seeded 42 per script, with an independent child
  generator per league. Re-running league 1 of Experiment 1 and the full SD
  x 1.5 sensitivity run from scratch reproduced the saved outputs exactly
  (`repro_check.csv`).
- Every number in the report drafts and in this handoff was checked
  against its cited CSV (`verification_numbers.csv`).
