# Results: how strongly are expected points and win probability related?

*Draft section, responding to instructor feedback 1: "Expected points and win
probability are probably strongly positively correlated. Can you characterize
the correlation between them in this setting?"*

## Method

We use every Experiment 1 decision: 50 drafted leagues x 30 ordered pairs x 2
lineup sizes = 3,000 decisions. For every candidate lineup L in a decision
(286 lineups with 10 starters, 1,287 with 5), we record:

- mu_L, the exact expected weekly total under the model, including the clip at 0;
- sigma_L, the exact SD of the weekly total. Players are independent, so the
  lineup variance is the sum of the player variances;
- P(win)_L, the simulated win probability from the same selection run
  (n = 200,000, common random numbers) that Experiment 1 used to choose its
  pick.

The script re-creates Experiment 1 exactly, with the same child generators,
drafts and simulated weeks. Its picks match `outputs/exp1_leagues_detail.csv`
in all 3,000 decisions. In total that is 2,359,500 lineups.

For each decision we compute:

1. **Rank correlation** (Spearman and Kendall tau-b) between mu_L and
   P(win)_L, once over all candidate lineups and once over the 20 lineups
   with the highest mu_L. The top 20 is where the choice is actually made.
2. **Normal approximation.** P(win)_L ~= Phi((mu_L - mu_O) / sqrt(sigma_L^2 +
   sigma_O^2)), where mu_O and sigma_O are the opponent lineup's exact mean
   and SD. We record its error against the simulated P(win).
3. **Probit regression.** Within a decision, Phi^-1(P(win)_L) is regressed on
   mu_L alone, then on mu_L and sigma_L. We report R^2 and the partial R^2 of
   sigma_L, i.e. the share of the variance left by mu_L that sigma_L explains.
   Lineups with simulated P(win) outside [0.001, 0.999] are dropped, because
   the probit of a Monte Carlo 0 or 1 is infinite or pure noise.
4. **Decisions where the picks differ.** For these we record the expected
   points given up, the change in SD, and the held-out gain from Experiment 1.

Decisions are grouped by matchup balance as in Experiment 1, using the
held-out P(win) of the points pick. Every CI is a 95% percentile bootstrap
over leagues (10,000 resamples), because decisions in the same league share
rosters and simulated weeks.

Code: `fantasy_experiment/correlation.py`, `fantasy_experiment/run_corr.py`.

## Results

### 1. The correlation is extremely strong overall, and weaker where the decision is made

Source: `outputs/corr_summary.csv` (mean over decisions, league-bootstrap CI; P10 = 10th percentile over decisions).

| Lineups compared | Statistic | 10 starters: mean (95% CI) | 10 starters: P10 | 5 starters: mean (95% CI) | 5 starters: P10 |
|---|---|---|---|---|---|
| All candidates | Spearman | 0.997 (0.997, 0.997) | 0.993 | 0.991 (0.990, 0.991) | 0.980 |
| All candidates | Kendall | 0.966 (0.964, 0.967) | 0.931 | 0.927 (0.926, 0.928) | 0.878 |
| Top 20 by mu_L | Spearman | 0.967 (0.963, 0.972) | 0.917 | 0.944 (0.939, 0.949) | 0.859 |
| Top 20 by mu_L | Kendall | 0.899 (0.891, 0.907) | 0.779 | 0.857 (0.849, 0.865) | 0.695 |

- Across all candidate lineups, ranking by expected points and ranking by
  win probability are almost the same: Spearman 0.997 (10 starters) and
  0.991 (5 starters). The instructor's intuition is right.
- Among the 20 best lineups by expected points the agreement is weaker.
  Kendall's tau is 0.90 and 0.86. A Kendall tau of 0.86 means about 7% of the
  pairs of top-20 lineups are ordered differently by the two criteria
  ((1 - 0.86) / 2). For the worst 10% of decisions it is 0.78 and 0.70.
- This is not Monte Carlo noise. On the top 20, the selection-run and
  independent evaluation-run P(win) have Spearman 0.996-0.997 with each other.
  The top-20 correlations are nearly identical on the evaluation run (0.967
  and 0.945).

![Figure C1](../outputs/corr_example.png)

*Figure C1. One decision (league 39, T5 vs T1, 10 starters; chosen as the
decision with the largest held-out gain, a rule fixed before plotting). Each
dot is one of 286 lineups, coloured by its SD. P(win) rises almost
monotonically with expected points. Near the top, lineups with similar means
are separated by their SD. Here the underdog's win-probability pick has
almost the same mean as the points pick but a higher SD (99.4 vs 92.2;
`outputs/corr_decisions.csv`).*

### 2. The correlation dips in lopsided matchups, mirroring where the picks disagree

Source: `outputs/corr_by_balance.csv`; figure `outputs/corr_by_balance.png`.

| Points-pick P(win) | Decisions (k=10) | Picks differ (k=10) | Top-20 Spearman (k=10) | Top-20 Kendall (k=10) | Decisions (k=5) | Picks differ (k=5) | Top-20 Spearman (k=5) | Top-20 Kendall (k=5) |
|---|---|---|---|---|---|---|---|---|
| 0.0-0.2 | 297 | 40 | 0.912 (0.897, 0.925) | 0.786 (0.766, 0.804) | 269 | 50 | 0.862 (0.844, 0.877) | 0.715 (0.696, 0.734) |
| 0.2-0.4 | 295 | 21 | 0.973 (0.970, 0.975) | 0.898 (0.891, 0.905) | 333 | 31 | 0.934 (0.926, 0.940) | 0.825 (0.814, 0.835) |
| 0.4-0.6 | 316 | 9 | 0.992 (0.991, 0.993) | 0.962 (0.957, 0.966) | 296 | 5 | 0.980 (0.977, 0.983) | 0.927 (0.920, 0.934) |
| 0.6-0.8 | 295 | 17 | 0.993 (0.991, 0.994) | 0.961 (0.957, 0.966) | 333 | 21 | 0.987 (0.984, 0.989) | 0.946 (0.939, 0.952) |
| 0.8-1.0 | 297 | 56 | 0.967 (0.962, 0.971) | 0.886 (0.875, 0.897) | 269 | 28 | 0.948 (0.939, 0.957) | 0.851 (0.835, 0.868) |

![Figure C2](../outputs/corr_by_balance.png)

*Figure C2. Mean Spearman correlation between expected points and P(win) by
matchup balance. Left: all candidate lineups. Right: the 20 lineups with the
highest expected points. 95% CIs from the league bootstrap.*

Near the decision, the correlation is highest in near-even to mildly
favoured matchups (0.4-0.8) and lowest for clear underdogs, with clear
favourites in between. This resembles the U-shape in how often the picks
disagree (Figure 1, `outputs/exp1_balance.png`) but is not its mirror image.
Disagreement is also lowest near even, but at 10 starters clear favourites
have the most disagreements (56) while keeping a higher top-20 correlation
(0.967) than clear underdogs (40 disagreements, 0.912). Over all lineups the
correlation rises with our team's P(win) (at 10 starters it flattens for
favourites). One possible reason, not tested here: for a big underdog many
weak lineups have P(win) near 0, so their ranking is compressed and noisy.
The top-20 panel is the relevant one for the decision.

### 3. A two-number summary (mean and SD) almost completely determines P(win)

Source: `outputs/corr_normal_approx.csv`, `outputs/corr_summary.csv`.

| | 10 starters | 5 starters |
|---|---|---|
| Lineups checked | 429,000 | 1,930,500 |
| Mean absolute error of the normal approximation | 0.0008 | 0.0010 |
| 99th percentile of absolute error | 0.0032 | 0.0045 |
| Maximum absolute error | 0.0063 | 0.0102 |
| Decisions where the approximation's best lineup = the simulated win-probability pick | 1,477 of 1,500 | 1,478 of 1,500 |

The mean error (about 0.1 percentage points) is the same size as the Monte
Carlo standard error of one P(win) estimate at n = 200,000, which is at most
0.0011. So the weekly total is close to normal, despite the clip at 0 and the
Bernoulli availability. Simulation still matters in two places. It
validates this shortcut, and the shortcut would break if scores were skewed
or correlated, which a normal formula cannot capture.

**Probit regression** (per decision; source `outputs/corr_probit.csv`):

| | 10 starters | 5 starters |
|---|---|---|
| R^2, mean only (median over decisions) | 0.997 | 0.987 |
| R^2, mean and SD (median) | 0.9995 | 0.998 |
| Partial R^2 of SD: share of what the mean leaves unexplained (median) | 0.85 | 0.91 |

The mean alone explains about 99% of the variation in probit(P(win)) across
lineups. The SD explains most of the remaining 1% across all lineups. This
fit does not show that the residual matters near the top; Section 5 shows
that directly, on the two picks.

*Caveat for the write-up.* The sign of the SD coefficient in these linear fits
agrees with theory in only 62% (10 starters) and 51% (5 starters) of
decisions (`Coef_Sigma_Sign_As_Theory`). The fit is over all lineups, and in
one decision the weak lineups (many bench players) can be underdogs while the
strong ones are favourites, so the SD effect changes sign inside one
regression. The mean and SD of a lineup are also correlated. The pooled fits
with decision fixed effects have the same problem. The direct test in
Section 5, on the two picks themselves, is the clean check of the sign.

### 4. Why SD helps underdogs and hurts favourites, and why disagreement is U-shaped

Let d = mu_L - mu_O and s = sqrt(sigma_L^2 + sigma_O^2). Under the normal
approximation P = Phi(d/s), so

- dP/dmu_L = phi(d/s) / s > 0. More expected points always help.
- dP/dsigma_L = phi(d/s) x d x (-1/s^2) x (sigma_L / s) = -phi(d/s) x d x sigma_L / s^3.

The second derivative's sign is **the sign of -(mu_L - mu_O)**. A team
expected to lose (d < 0) gains from more variance, and a team expected to
win (d > 0) loses from it.

Dividing the two gives the rate at which variance can stand in for expected
points:

  (dP/dsigma_L) / (dP/dmu_L) = -(d/s) x (sigma_L / s).

So one point of extra SD is worth -(d/s)(sigma_L/s) points of expected
total: positive for underdogs (d < 0), negative for favourites (d > 0).
This rate is zero in an even matchup (d = 0) and grows in proportion to
|d/s|, the matchup's z-score. In an even matchup no change in SD can make up
for giving up expected points, so the two picks agree. The further the
matchup is from even, the more points of mean a change in SD is worth, so
lineups with slightly lower means but a better SD (higher for underdogs,
lower for favourites) can overtake the points pick. The U-shape needs only
this one-line argument. It shows up in both the disagreement rate (Figure 1)
and the top-20 correlation (Figure C2).

At the extremes (P(win) near 0 or 1), phi(d/s) is tiny, so both derivatives
vanish. The rate of substitution keeps growing, but there is little
probability left to gain. That explains why the gains stay small even where
disagreement is most common.

### 5. When the picks differ: what is traded

Source: `outputs/corr_picks_differ.csv` (league-bootstrap CIs; the held-out gain
CI of the two "all" rows is quoted from `outputs/exp1_leagues_summary.csv`, the
headline bootstrap, so it matches the other sections). "Underdog"
means the points pick's expected total is below the opponent's (z < 0).

| Starters | Side | Decisions | Expected points given up | Change in SD (win-prob pick minus points pick) | Held-out gain in P(win) (pct. pts) | SD moved in the direction theory predicts |
|---|---|---|---|---|---|---|
| 10 | all | 143 | 1.30 (0.95, 1.70) | +0.16 (-0.96, +1.30) | +0.18 (+0.14, +0.22) | 97.9% |
| 10 | favourite | 79 | 1.39 (0.96, 1.94) | -3.02 (-3.64, -2.45) | +0.14 (+0.10, +0.17) | 96.2% |
| 10 | underdog | 64 | 1.20 (0.72, 1.69) | +4.07 (+3.38, +4.79) | +0.22 (+0.16, +0.29) | 100% |
| 5 | all | 135 | 2.62 (1.97, 3.29) | +0.84 (-0.88, +2.48) | +0.34 (+0.25, +0.43) | 99.3% |
| 5 | favourite | 54 | 2.53 (1.61, 3.59) | -6.45 (-7.52, -5.28) | +0.49 (+0.31, +0.67) | 100% |
| 5 | underdog | 81 | 2.69 (1.94, 3.49) | +5.69 (+4.62, +6.84) | +0.24 (+0.17, +0.31) | 98.8% |

- The win-probability pick gives up very little expected points: 1.3 points
  on average with 10 starters (largest 8.9) and 2.6 with 5 (largest 10.1).
  That is a tiny fraction of the mean weekly total, 1,266 points at 10
  starters (`outputs/corr_picks_differ.csv`; total: `outputs/exp1_leagues_detail.csv`, Opp_Mean).
- It never strays far from the points pick. It is the 2nd-best lineup by
  expected points in the median decision, and it is always in the top 5
  (`Pwin_Pick_Rank_Pts_*` columns of `outputs/corr_picks_differ.csv`).
- The derivation's sign prediction holds in 98-99% of the disagreements
  (`outputs/corr_picks_differ.csv`).
  Favourites switch to a lower-SD lineup (-3.0 points of SD at k = 10) and
  underdogs to a higher-SD one (+4.1). Pooled over both sides, the average
  SD change is close to 0, because the two cancel out.

## Interpretation (for the report)

Expected points and win probability are very strongly but not perfectly
related (`outputs/corr_summary.csv`, `outputs/corr_by_balance.csv`). Across all lineups the rank correlation is above 0.99, so for most
of the 286 (or 1,287) lineups the two criteria rank them the same way. Near
the top the relationship loosens (Kendall 0.86-0.90). In lopsided matchups it
loosens further (top-20 Kendall 0.72-0.79 for clear underdogs). A normal
approximation using only each lineup's mean and SD reproduces the simulated
win probability to within about 0.1 percentage points on average. Under that
approximation, SD helps an underdog and hurts a favourite, at a rate that
grows with how lopsided the matchup is. This one mechanism explains how
often the picks disagree (about 1 decision in 10), when (lopsided matchups),
in which direction (underdogs add risk, favourites shed it) and why the gain
is small (the win-probability pick is always a near neighbour of the points
pick in expected points).

**Bottom line for a manager.** Expected points gets the ranking almost right.
Win probability is a tie-breaker among the top few lineups, worth a fraction
of a percentage point, and it matters most when you are clearly behind or
clearly ahead.
