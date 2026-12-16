# New slides for the final video (draft)

Three slides that answer the presentation feedback. Each has a suggested
headline, a figure and speaker notes (about 45-60 seconds each).

---

## Slide A: Expected points and win probability agree almost everywhere, except at the top

**Headline:** "Rank correlation above 0.99 overall, but it loosens where the
decision is made." (`outputs/corr_summary.csv`)

**Figure:** `outputs/corr_example.png` (one decision, every lineup's expected
points vs P(win), both picks highlighted). Optionally add
`outputs/corr_by_balance.png` (right panel) as a second build.

**Key numbers** (source: `outputs/corr_summary.csv`, `outputs/corr_by_balance.csv`, `outputs/corr_picks_differ.csv`):
- Spearman across all lineups: 0.997 (10 starters), 0.991 (5 starters).
- Kendall among the top 20 lineups: 0.90 and 0.86. For clear underdogs
  (points-pick P(win) < 0.2) it falls to 0.79 and 0.72.
- Normal approximation Phi((mu_L - mu_O)/sqrt(sigma_L^2 + sigma_O^2)): mean
  error 0.08-0.10 percentage points over 2.36 million lineups.

**Speaker notes:**
- "You asked whether expected points and win probability are strongly
  correlated. They are: across all lineups the rank correlation is above
  0.99."
- "But the decision is made among the best few lineups, and there the
  correlation drops, especially in lopsided matchups."
- "A two-number formula, the lineup's mean and SD, reproduces our simulated
  win probability to about a tenth of a percentage point."
- "Its derivative explains everything. The effect of SD on P(win) has the
  sign of minus (our mean minus their mean). Underdogs want variance and
  favourites avoid it. The rate at which variance is worth expected points
  is zero in an even matchup and grows with the mismatch. That gives the
  U-shape we showed last time."
- "When the picks differ, the win-probability pick gives up only 1.3 (10
  starters) to 2.6 (5 starters) expected points, and it moves SD in the
  predicted direction in 98-99% of cases."

---

## Slide B: Which data you trust matters more than which objective you use

**Headline:** "Recency weighting changes the best lineup in 41-61% of
decisions; switching to win probability changes it in 5-14%."
(`outputs/ns_estimator_changes_pick.csv`, `outputs/ns_recency_exp1.csv`)

**Figure:** a simple bar chart built from `outputs/ns_estimator_changes_pick.csv`
and `outputs/ns_recency_exp1.csv` (share of decisions whose pick changes:
objective vs estimator), or `outputs/ns_backtest.png` (calibration) as the
second build. Backup: `outputs/ns_drift.png`.

**Key numbers:**
- Drift test: 7 of 97 drafted players significant at 5% (5% expected), 0
  after BH. Low power (`ns_drift_summary.csv`).
- Availability is the unstable input. Recent vs season availability
  correlation is 0.58 (last 15) and 0.78 (EWMA) (`ns_estimates_summary.csv`).
- Points pick changes with the estimator: 61% / 41% (10 starters), 88% / 68%
  (5 starters) (`ns_estimator_changes_pick.csv`).
- Backtest Jan 19-25 (one real week): Brier 0.198 (season), 0.204 (last 15),
  0.181 (EWMA) vs 0.25 for a coin flip. 90% intervals cover only 71-85% of
  real lineup totals (`ns_backtest_brier.csv`, `ns_backtest_totals.csv`).

**Speaker notes:**
- "You pointed out we assume stationarity. A simple first-half vs
  second-half test finds little evidence of drift in scoring averages. But
  availability, whether a player plays at all, changes a lot
  (`ns_estimates_drafted.csv`). Jokić's
  availability drops from 0.82 over the season to 0.53 over his last 15
  games."
- "When we re-estimate with recent games only, the best lineup changes in
  41-88% of decisions, depending on the estimator and lineup size. That is
  several times more often than
  switching from expected points to win probability."
- "Our main finding holds under every estimator: win probability changes a
  minority of decisions, by small amounts. The largest gains appear when a
  star's availability is uncertain: a favourite should bench a coin-flip
  superstar for a steady player. In our data that is mostly one player:
  Jokić decisions supply 61% of the gain at 5 starters, and without them the
  gain is 0.56 instead of 1.04 percentage points (`ns_jokic_check.csv`)."
- "In a one-week backtest the forecasts are informative. EWMA did best.
  All models understate the real week-to-week variance, which is our
  next-biggest limitation: streaky absences and skewed scores. Teammate
  correlation as we modelled it is too small to explain it."
- "Caveat: one week, the same 97 players, so we do not claim one estimator
  is better."

---

## Slide C: The conclusion survives every setting; availability matters most

**Headline:** "More noise makes the objectives agree more, and availability
is the input that matters."

**Figure:** `outputs/sens_summary.png` (top: share of decisions where the
picks differ; bottom: held-out gain when they differ; columns: SD
multiplier, availability multiplier, teammate correlation rho).

**Key numbers** (source: `outputs/sens_summary.csv`, `outputs/sens_balance.csv`; 1,500 decisions per setting, n = 200,000, 95% CIs over leagues):
- SD x 0.75 to x 1.5: picks differ in 12.3% to 8.3% of decisions (10
  starters); gain when they differ falls from 0.20 to 0.10 pct. pts.
- Availability x 0.8: picks differ in 5.7% (10 starters) / 3.8% (5
  starters) vs 9.5% / 9.0% at baseline. The gain drops to 0.05 / 0.12 pct.
  pts.
- Teammate correlation rho = 0.1, 0.2: no visible change (9.9%, 9.5% vs
  9.5%).

**Speaker notes:**
- "We changed one input at a time on the same 50 leagues."
- "In every setting the two objectives agree in roughly nine of ten
  decisions, and the gain when they differ stays below half a percentage
  point."
- "Counter-intuitively, more noise means less disagreement. Extra variance
  pushes every matchup toward a coin flip, and in an even matchup variance
  is worth nothing. That is the same derivative as on the earlier slide.
  The share of near-even matchups rises from 19% to 27% as SD grows."
- "Availability has the largest effect: 20% less availability cuts the
  disagreement rate by 40-58%. Combined with the non-stationarity
  results, availability is the input to get right."
- "A modest shared shock between teammates changed nothing measurable.
  Most lineups do have teammates, but the shock adds about 1% to a lineup's
  SD, and it cancels between the two sides of a matchup
  (`teammate_pairs.csv`, `teammate_sd_effect.csv`).
  Streaky absences were not tested."
