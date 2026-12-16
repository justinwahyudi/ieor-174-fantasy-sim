# Results: non-stationarity

*Draft section, responding to instructor feedback 2: "You assume the data
are stationary, but they may not be."*

The baseline model estimates each player's mean, SD and availability from
every game before the cutoff, with equal weights. That assumes a player's
scoring distribution and availability did not change between October and
January. We test this assumption three ways:

- (a) a direct drift test;
- (b) re-running Experiment 1 with recency-weighted estimators;
- (c) a backtest on the following week, where the model's predictions are
  compared with what actually happened.

Code: `fantasy_experiment/estimators.py`, `variants.py`,
`run_exp1_variant.py`, `run_nonstationarity.py`.

## (a) Drift test: first half vs second half of the season so far

**Method.** For each player, the games played before Jan 12, 2026 are put in
date order and split into the first floor(n/2) games and the rest. A Welch
two-sample t-test compares mean fantasy points per game in the two halves.
We report the share of players with p < 0.05 (about 5% expected if nothing
changed), also after a Benjamini-Hochberg (BH) false-discovery-rate
correction. Main set: the 97 players drafted in at least one of the 50
leagues. Secondary set: the full draft pool (298 players with at least 25
games).

Source: `outputs/ns_drift_summary.csv` (per player: `outputs/ns_drift_players.csv`, `outputs/ns_drift_pool.csv`).

| Players | N | p < 0.05 | BH-adjusted p < 0.05 | Second half higher | Median abs. change (pts/game) | Median games |
|---|---|---|---|---|---|---|
| Drafted | 97 | 7 (7.2%) | 0 | 51.5% | 3.8 | 36 |
| Pool | 298 | 44 (14.8%) | 0 | 52.7% | 2.8 | 33 |

![Figure N1](../outputs/ns_drift.png)

*Figure N1. Left: drift-test p-values for the 97 drafted players. The dashed
line is the count per bin expected if nothing changed. Right: each player's
change in fantasy points per game, second half minus first half. Colour
marks significance.*

**Interpretation** (`outputs/ns_drift_summary.csv`). Among drafted players the evidence for drift in the
*mean* is weak. 7.2% are significant at the 5% level against 5% expected by
chance, and none survive the BH correction. In the wider pool the share is
three times the nominal rate (14.8%), which points to real changes in some
players (role changes, rookies, returns from injury), but again no single
player survives BH. The test has low power. With about 18 games per half (median 36 games
played) and a per-game SD around 11 points, the standard error of a change
is about 3.7 points, so a change of about 7 points per game is detected
only half the time, and about 10 points is needed for 80% power. The median player moved 3.8 points per game between
halves, so non-stationarity cannot be ruled out. The largest moves among
drafted players are Josh Hart (+13.2), Giannis Antetokounmpo (-16.3), Victor
Wembanyama (-15.0) and Kawhi Leonard (+12.5) (`ns_drift_players.csv`). These
players have fewer games than the median (25-29), so their halves are
noisier still. The
test also looks only at the mean. Availability shifts (injuries) are the
bigger change, as (b) shows.

## (b) Recency-weighted estimators in Experiment 1

**Method.** Two alternative estimators (`estimators.py`), on the same games
before Jan 12:

- **last15:** mean and SD from the player's last 15 games played. Availability
  = share of his current team's last 15 games in which he played.
- **ewma10:** exponentially weighted, half-life 10 games. Game weights are
  0.5^(age/10), with age 0 for the most recent game. Mean and SD are weighted
  over games played. Availability is weighted over the team's games.

Experiment 1 is then re-run with each estimator on **exactly the same 50
leagues**: the same rosters (drafted from season estimates) and the same
random-number streams. Only the player inputs change.

**How much the inputs change** (97 drafted players; `outputs/ns_estimates_summary.csv`):

| Estimator | Input | Mean abs. change vs season | Largest change | Correlation with season |
|---|---|---|---|---|
| last15 | Mean (pts/game) | 2.2 | 6.7 | 0.94 |
| last15 | SD | 1.4 | 5.4 | 0.64 |
| last15 | Availability | 0.087 | 0.52 | 0.58 |
| ewma10 | Mean | 1.4 | 4.4 | 0.98 |
| ewma10 | SD | 0.7 | 2.5 | 0.87 |
| ewma10 | Availability | 0.052 | 0.34 | 0.78 |

Availability is the least stable input. Recent availability correlates only
0.58 (last15) with the season value. Part of this is sampling noise: a share
of 15 games is much noisier than a 15-game mean, and we did not compute a
benchmark for how low the correlation would be if availability were
stationary. Individual cases are clear, though. Example: Nikola Jokić's availability is
0.82 over the season, 0.53 over the last 15 games and 0.59 with EWMA, because
he was injured in late December (`outputs/ns_estimates_drafted.csv`).

**Objective vs estimator** (league-bootstrap 95% CIs; `outputs/ns_recency_exp1.csv`, `outputs/ns_estimator_changes_pick.csv`):

| Estimator | Starters | Picks differ (win prob. vs points) | Held-out gain when they differ (pct. pts) | Points pick changes vs season estimator | Win-prob. pick changes vs season estimator |
|---|---|---|---|---|---|
| season (Exp. 1) | 10 | 9.5% (7.2%, 11.9%) | +0.18 (+0.14, +0.22) | n/a | n/a |
| last15 | 10 | 9.1% (6.8%, 11.7%) | +0.18 (+0.14, +0.24) | 61.3% (55.3%, 67.3%) | 62.3% (56.9%, 67.8%) |
| ewma10 | 10 | 5.5% (3.5%, 7.7%) | +0.19 (+0.13, +0.26) | 41.3% (35.3%, 47.3%) | 43.3% (37.1%, 49.8%) |
| season (Exp. 1) | 5 | 9.0% (6.7%, 11.6%) | +0.34 (+0.25, +0.43) | n/a | n/a |
| last15 | 5 | 14.3% (11.2%, 17.4%) | +1.04 (+0.78, +1.32) | 87.7% (84.3%, 91.0%) | 87.4% (84.3%, 90.3%) |
| ewma10 | 5 | 11.8% (8.9%, 14.8%) | +0.60 (+0.44, +0.78) | 68.3% (63.3%, 73.3%) | 66.7% (62.1%, 71.1%) |

**Interpretation.**

1. **The estimator matters far more than the objective.** Switching from
   full-season to recency-weighted estimates changes the points pick in
   41-61% of decisions with 10 starters, and in 68-88% with 5. Switching
   from expected points to win probability, with the estimator held fixed,
   changes it in 5-14%. For a manager, the question "which data do I
   trust?" comes before "which objective do I optimize?".
2. **The main conclusion survives.** With either recency estimator, win
   probability still changes a minority of decisions, and the held-out gain
   is still well under one percentage point at 10 starters (+0.18 to +0.19).
3. **The large last15 gain at 5 starters is driven mostly by one player.**
   At 5 starters under last15, disagreement rises to 14.3% and the gain when
   the picks differ is +1.04 pts (CI +0.78, +1.32; `outputs/ns_recency_exp1.csv`).
   Most of that comes from Nikola Jokić, whose last-15 availability is 0.53
   (0.82 over the season; `outputs/ns_estimates_drafted.csv`).
   All ten of the largest last15 gains at k = 5 (up to +6.4 pts) are his team
   benching him for a steadier player (`outputs/ns_recency_top_gains.csv`).
   Excluding every decision where Jokić is in either pick:

   | last15, 5 starters | Decisions | Picks differ | Held-out gain when they differ (pct. pts) | Share of total gain |
   |---|---|---|---|---|
   | All decisions | 1,500 | 214 (14.3%) | +1.04 (+0.78, +1.32) | 100% |
   | Without Jokić in either pick | 1,277 | 156 (12.2%) | +0.56 (+0.41, +0.74) | 39% |
   | Jokić in either pick | 223 | 58 (26.0%) | +2.32 (+1.61, +2.99) | 61% |

   Source: `outputs/ns_jokic_check.csv` (re-analysis of
   `variant_last15_detail.csv`; league-bootstrap 95% CIs). In 27 decisions
   both picks bench him, so his team's decisions number 223, not 250.

   So the +1.04 is largely a one-player effect (`outputs/ns_jokic_check.csv`): 61% of the total gain comes
   from the 15% of decisions involving Jokić. Without him the gain is +0.56,
   still above the season estimator's +0.34 and close to ewma10's +0.60. The
   mechanism is general: a player who might not play is a large source of
   variance, which a favourite wants to avoid and expected points ignores.
   But in this player pool, one star supplies most of the effect. The same
   check gives a much smaller Jokić share elsewhere: 13% of the gain for
   the season estimator and 17% for ewma10 at 5 starters, with gains
   without him of +0.33 and +0.61 (`outputs/ns_jokic_check.csv`).

## (c) Backtest on Jan 19-25, 2026

**Method.** Estimates use only games before Jan 19, with each of the three
estimators. The schedule is the real Jan 19-25 schedule. The rosters are the
same 50 drafted leagues. Experiment 1 is re-run for that week (n = 200,000,
held-out evaluation). Each decision's predictions are then graded against
what actually happened. A lineup's real weekly total is the sum of its
players' real fantasy points that week (0 for games missed).

**Read this first: the sample is small.** There are 1,500 decisions per
lineup size, but they are all graded on **one real week of the same 97
players**. Leagues share most players, and the 30 ordered pairs in a league
are 15 matchups seen from both sides. For the points pick the two sides are
exact mirrors: predictions p and 1 - p, outcomes y and 1 - y. That is why
the mean predicted and actual win rates are exactly 0.5 in
`ns_backtest_brier.csv`. We therefore give no CIs for the Brier scores: a
league bootstrap would pretend the real week was replicated, and it was not.
Treat these results as a sanity check, not a ranking of estimators.

### P(win) vs real outcomes

Brier score = mean (predicted P(win) - actual outcome)^2, where the outcome
is 1 for a real win and 0 for a loss. Lower is better, and a constant 0.5
forecast scores 0.25. Source: `outputs/ns_backtest_brier.csv`.

| Estimator | Brier, 10 starters (points pick) | Brier, 10 starters (win-prob. pick) | Brier, 5 starters (points pick) | Brier, 5 starters (win-prob. pick) |
|---|---|---|---|---|
| season | 0.198 | 0.199 | 0.213 | 0.217 |
| last15 | 0.204 | 0.205 | 0.255 | 0.249 |
| ewma10 | 0.181 | 0.181 | 0.200 | 0.198 |

Calibration of the points pick's predicted P(win), with 10 starters
(source: `outputs/ns_backtest_calibration.csv`; the 5-starter rows are in
the same file):

| Predicted P(win) bin | season: predicted / actual | last15: predicted / actual | ewma10: predicted / actual |
|---|---|---|---|
| 0.0-0.2 | 0.11 / 0.16 (231) | 0.10 / 0.22 (354) | 0.10 / 0.12 (292) |
| 0.2-0.4 | 0.29 / 0.32 (339) | 0.30 / 0.31 (265) | 0.30 / 0.32 (317) |
| 0.6-0.8 | 0.71 / 0.68 (339) | 0.70 / 0.69 (265) | 0.70 / 0.68 (317) |
| 0.8-1.0 | 0.89 / 0.84 (231) | 0.90 / 0.78 (354) | 0.90 / 0.88 (292) |

(Number of decisions in brackets. The 0.4-0.6 bin is exactly 0.5 / 0.5 by
the mirror symmetry above.)

![Figure N2](../outputs/ns_backtest.png)

*Figure N2. Calibration of predicted P(win) in the backtest week. Points on
the dashed line are perfectly calibrated. A flatter line means
over-confident forecasts.*

### Weekly totals vs real totals

Each team's points-pick lineup, once per league (300 lineups per lineup
size; source `outputs/ns_backtest_totals.csv`), and each drafted player
(97; source `outputs/ns_backtest_players.csv`):

| Estimator | Lineup MAE, k=10 | Lineup bias (pred. - actual), k=10 | 90% interval coverage, k=10 | 90% interval coverage, k=5 | Player MAE | Player 90% coverage | SD of player z-scores |
|---|---|---|---|---|---|---|---|
| season | 103.1 | +18.3 | 80.7% | 71.0% | 27.5 | 86.6% | 1.30 |
| last15 | 94.0 | +2.4 | 82.0% | 74.3% | 28.2 | 81.4% | 1.33 |
| ewma10 | 91.5 | -15.1 | 83.3% | 84.7% | 26.0 | 86.6% | 1.22 |

Player MAE difference from season (bootstrap over players): last15 +0.7
points (-2.8, +4.2); ewma10 -1.5 points (-3.9, +0.7). Neither is
distinguishable from 0.

### What the backtest says

1. **Forecasts are informative.** All three estimators beat the
   0.25 coin-flip Brier score at 10 starters (0.18-0.20;
   `outputs/ns_backtest_brier.csv`, `outputs/ns_backtest_calibration.csv`). Predicted and
   actual win rates track each other across the calibration bins.
2. **EWMA did best in this week, and last15 worst** (`outputs/ns_backtest_brier.csv`,
   `outputs/ns_backtest_calibration.csv`, `outputs/ns_backtest_totals.csv`). EWMA has the lowest
   Brier score (0.181 at k = 10) and lineup MAE (91.5), and the best
   lineup coverage (player coverage ties with season at 86.6%,
   `outputs/ns_backtest_players.csv`). last15 is over-confident at the extremes: predicted 0.10 in
   the bottom bin against 0.22 actual. At 5 starters its Brier score (0.255)
   is no better than a coin flip. Fifteen games is a noisy sample, and its
   availability estimate can be extreme (e.g. 0.13 for Jerami Grant at the
   Jan 12 cutoff, `outputs/ns_estimates_drafted.csv`).
   The full-season estimator over-predicts totals (+18 points per lineup at
   k = 10, +34 at k = 5; `outputs/ns_backtest_totals.csv`). This is consistent with mild drift or more
   missed games later in the season. With one week, though, none of these
   differences can be called significant.
3. **The model understates variance** (`outputs/ns_backtest_totals.csv`,
   `outputs/ns_backtest_players.csv`). The 90% prediction intervals cover
   the real total only 71-85% of the time for lineups and 81-87% for
   players. Real player totals are 1.2-1.3 times as variable as the model
   predicts (SD of z-scores, where 1.0 is the target). This agrees with the
   main limitation in the draft report. Streaky absences, skewed scores and
   drift are the likely sources. Teammate correlation, as we modelled it,
   cannot explain it: it changes a lineup's SD by about 1%
   (`outputs/teammate_sd_effect.csv`). Per the derivation in
   `results_correlation.md`, more variance pushes matchups toward even,
   where SD matters less. So if the real variance is larger, our
   disagreement rates and gains are, if anything, overstated: with SD x 1.5
   the picks differ in 8.3% of decisions at 10 starters instead of 9.5%
   (`outputs/sens_summary.csv`).
4. **No measurable real-world gain from the win-probability pick.** In the
   decisions where the picks differ, the real outcomes split as follows
   (`outputs/ns_backtest_realized.csv`): with 10 starters and the season
   estimator, the win-probability pick won 41 of 78 and the points pick 39.
   With 5 starters: 72 and 78 of 138. The predicted gains are 0.2-0.5
   percentage points, so one real week cannot possibly detect them. These
   counts only show that nothing went badly wrong.

In the backtest week the picks differ in 5.2% (k = 10) and 9.2% (k = 5) of
decisions with season estimates (`outputs/ns_backtest_exp1_summary.csv`),
the same order of magnitude as in Experiment 1 (9.5% and 9.0%,
`outputs/exp1_leagues_summary.csv`), though
lower at 10 starters.

## Overall conclusion on non-stationarity

The stationarity assumption is not clearly violated for scoring means.
Player-level drift tests are weak, although the p-values lean small.
Availability is the least stable input, and individual injuries (Jokić)
clearly change it, although the correlation comparison mixes real change
with sampling noise. The choice of estimator changes which lineup is best
far more often than the choice of objective does. The
backtest shows the variance is understated under every estimator. It cannot
rank the estimators with confidence after one week, though EWMA did best and
last15 worst. For the report: non-stationarity is the main threat to the
*level* of the forecasts (means and win probabilities). The comparison
between objectives (win probability vs expected points) stays qualitatively
the same under every estimator: a minority of decisions change and the gains
are small, largest at 5 starters with unstable availability.
