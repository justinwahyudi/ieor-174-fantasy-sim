# Limitations (rewrite for the final report)

*Reordered per instructor feedback: non-stationarity first, then
correlation and streaky absences, then the rest (from the draft report,
Section 6).*

## 1. Non-stationarity (primary limitation)

The model assumes each player's scoring distribution and availability are
the same in every week of the season. Its inputs are equally weighted
averages over every game before the cutoff. Three pieces of evidence show
this matters (details in `results_nonstationarity.md`):

- **Drift is plausible but hard to detect player by player.** A first-half
  vs second-half Welch test flags 7 of 97 drafted players (7.2%) at p < 0.05,
  where 5% is expected by chance. In the 298-player pool it flags 44
  (14.8%). No player survives a Benjamini-Hochberg correction, and the test
  only has power against changes of several points per game
  (`outputs/ns_drift_summary.csv`).
- **Availability is the least stable input, but part of that is sampling
  noise.** Recent availability correlates 0.58 (last 15 games) and 0.78
  (EWMA, half-life 10) with the full-season value, compared with 0.94 and
  0.98 for the mean (`outputs/ns_estimates_summary.csv`). A share over 15
  games is much noisier than a 15-game mean, so this comparison alone does
  not prove that availability changed; we did not compute a benchmark for
  stationary availability. Single cases are clear: Jokić's availability fell
  from 0.82 to 0.53 after a late-December injury
  (`outputs/ns_estimates_drafted.csv`).
- **The choice of estimator changes decisions far more often than the
  choice of objective.** Recency weighting changes the points pick in 41-61%
  of decisions with 10 starters (68-88% with 5). Win probability vs expected
  points changes it in 5-14% (`outputs/ns_estimator_changes_pick.csv`,
  `outputs/ns_recency_exp1.csv`).
- **Backtest (Jan 19-25, one real week).** Win-probability forecasts are
  informative (Brier 0.18-0.20 at 10 starters vs 0.25 for a coin flip), but
  the full-season estimator over-predicts weekly totals (+18 points per
  10-man lineup). The model's 90% intervals cover the real total only 71-85%
  of the time, so variance is understated under every estimator. EWMA
  forecast best and last-15 worst, but one week cannot separate them
  reliably (`outputs/ns_backtest_*.csv`).

**Consequence.** Our headline numbers (how often the picks differ, and the
gain) are conditional on the player model. At 10 starters the gain when
the picks differ is robust to the estimator (+0.18 to +0.19 pct. pts for all
three), but the share of decisions that differ is not (9.5% with season
estimates, 5.5% with EWMA; `outputs/ns_recency_exp1.csv`). At 5 starters the gain depends on the estimator:
+0.34 pts with season estimates, +1.04 with last15. Most of the +1.04
comes from one player: decisions involving Nikola Jokić (recent
availability 0.53, `outputs/ns_estimates_drafted.csv`) supply 61% of the total gain, and without them the gain
is +0.56 (`outputs/ns_jokic_check.csv`). Which estimator gives
better forecasts is a separate question that one backtest week cannot settle
(see (c)).

## 2. Correlation and streaky absences (secondary)

- **Teammates are independent in the model.** Real teammates' scores are
  correlated: pace and blowouts push them together, and competition for
  shots pushes them apart. Opponents' players can also share NBA games.
  We tested a simple version: one shared Normal shock per NBA team and game,
  so that teammates' game scores have correlation rho. At rho = 0.1 and 0.2
  the share of decisions that differ (9.9% and 9.5% vs 9.5% at 10 starters)
  and the gain when they differ are unchanged within their CIs
  (`outputs/sens_summary.csv`). This is not because lineups lack
  teammates: 82% of 10-man lineups contain at least one NBA-teammate pair
  (`outputs/teammate_pairs.csv`). The shock adds little variance (lineup SD
  +0.5-1.0% on average), and it largely cancels in the score difference,
  because the two lineups share about as many cross-team pairs as they have
  within-lineup pairs (`outputs/teammate_sd_effect.csv`). This only covers
  positive, symmetric
  correlation of scores. Negative correlation (competition for shots) and
  correlated absences were not modelled.
- **Missed games are independent coin flips.** Real absences come in
  streaks: an injured player misses several games in a row. This makes the
  number of games played per week more variable than a Binomial, so weekly
  variance is understated. The Jokić example in the recency analysis shows
  how much a single uncertain star can matter to the win-probability pick.
- **Normal, symmetric game scores.** Real fantasy scores are right-skewed.
  Clipping at 0 handles only the left tail.

## 3. Other limitations (from the draft report)

- **Positions and daily lineups are ignored.** Any 10 of 13 can start, and
  the lineup is fixed for the week.
- **Placeholder scoring.** A points formula, not the author's real
  9-category league.
- **Availability is a proxy.** Games played / team games is not an injury
  forecast, and it is biased for players traded mid-season. The recency
  estimators attribute recent games to the player's current team by date.
- **Fixed opponent.** The opponent does not react to our lineup.
- **Synthetic leagues that share most players.** 97 distinct players across
  the 50 leagues, 60 of them in every league
  (`outputs/leagues_player_counts.csv`). Results describe how the same
  player pool is split among teams.
- **One experiment week plus one backtest week.** All decisions are for Jan
  12-18, 2026. The backtest adds only Jan 19-25.
