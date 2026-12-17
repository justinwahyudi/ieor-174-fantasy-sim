# Choosing a Fantasy Basketball Lineup: Expected Points or Win Probability?

**INDENG 174, Final Report.** Justin Wahyudi, December 16, 2026

Code and run instructions: https://github.com/justinwahyudi/ieor-174-fantasy-sim (branch `main`; see `README.md` and Appendix B).

---

## Summary

In head-to-head fantasy basketball, a manager chooses a weekly lineup to beat one opponent. Most tools rank lineups by expected fantasy points; the real goal is to win the week. Using Monte Carlo simulation on 2025-26 NBA game logs, 50 simulated six-team leagues and 1,500 lineup decisions per lineup size, we compare the lineup with the highest expected points to the lineup with the highest simulated win probability.

- **The two rules agree about 9 times in 10.** They pick different lineups in 9.5% of decisions with 10 starters and 9.0% with 5. When they differ, the win-probability pick gains +0.18 and +0.34 percentage points of win probability on independent (held-out) simulations, with CIs above zero (Section 5).
- **Expected points and win probability are almost perfectly correlated** (rank correlation 0.997 and 0.991 across all lineups), but the relationship loosens among the top lineups and in lopsided matchups. A normal approximation explains why: extra variance helps an underdog and hurts a favourite, and is worth nothing in an even matchup (Section 6).
- **Which data you trust matters more than which objective you use.** Re-estimating player inputs from recent games changes the best lineup in 41-88% of decisions, against 5-14% for switching the objective. A backtest on the following real week shows the forecasts are informative but overconfident (Section 7).
- **More noise makes the two rules agree more, not less**, the opposite of what the draft report predicted; availability is the most influential input (Section 8). Teammate correlation of 0.1-0.2 changes nothing measurable.

Sections 6 and 7 respond to the two pieces of feedback from the in-class presentation: characterizing the correlation between expected points and win probability, and questioning the stationarity assumption.


## 1. Problem and motivation

In a head-to-head fantasy basketball league, each week your team plays one
opponent. Whichever team scores more fantasy points that week wins. Before the
week starts, you choose which of your rostered players start. The usual rule
of thumb is to start the players with the highest *expected* points. But the
goal is to *win the week*, not to maximize the average. A team that is likely
to lose might do better taking a risk, and a team that is likely to win might
prefer a safer lineup.

**Question:** Does choosing a weekly lineup by simulated win probability
lead to different decisions than choosing by expected fantasy points, and if
so, how much does it help?

In my own head-to-head league, I have started the players with the highest
projected points and still found myself the underdog for the week, and I
wondered whether a riskier lineup would have given me a better chance.
Most fantasy tools only rank by projected points, so we want to test whether
optimizing for the win itself leads to different, and better, decisions.

## 2. Model and assumptions

**Data.** Player game logs from the 2025-26 NBA regular season (nba_api):
26,651 player-games in 1,230 games. The experiment week is Monday Jan 12 to
Sunday Jan 18, 2026. Player estimates use only games before Jan 12, so nothing
from the experiment week is used to build the model.

**Scoring.** A points formula: 1.0 per point, 1.2 per rebound, 1.5 per assist,
3 per steal, 3 per block, -1 per turnover, 0.5 per three-pointer made. This is
a placeholder. It is not the scoring of a real league (my own league uses
9-category scoring, which this project does not model).

**Player model.** For each player we estimate three numbers from games before
the cutoff:
- mean and standard deviation of fantasy points in games played;
- availability = games played / team games (game-log rows with 0 minutes
  are not counted as games played).

In a simulated week, each of the player's scheduled games is played with
probability equal to availability. If played, the score is drawn from a normal
distribution with the player's mean and SD, clipped at 0. A player's weekly
total is the sum over his team's games that week.

**Rosters.** Six-team leagues built by a simulated snake draft. The pool is
the 298 players with at least 25 games before the cutoff. Each team ranks
players by average fantasy points plus a small random disagreement
(Normal(0, 2) points per team and player). The draft runs 13 rounds, giving 78
players and 13 per team.

**Leagues and players used.**
- *Example league* (one seeded draft, seed 42): used for the single-league
  runs and the main matchup. Its 6 rosters are listed in Appendix A, and every
  player's inputs are in `outputs/league_example.csv`. Its 78 players come
  from all 30 NBA teams. Average fantasy points per game played range from
  30.5 to 64.6 (median 37.2). Availability ranges from 0.61 to 1.00 (median
  0.90). Games in the experiment week range from 2 to 5.
- *50 leagues* (Experiment 1 headline): 50 independent drafts from the same
  pool. Only 97 different players appear across the 50 leagues: 60 are drafted
  in every league, and 12 in 5 leagues or fewer. So the leagues differ mainly in
  which team each player goes to, not in which players are in the league.
  All rosters are in `outputs/leagues_rosters.csv`, and how often each player
  was drafted is in `outputs/leagues_player_counts.csv`.

**Decision.** A team starts 10 of its 13 players (5 is also tested). The
opponent's lineup is fixed at its 10 (or 5) players with the highest expected
weekly points. Two ways to choose our lineup:
- **Points pick:** the lineup with the highest expected weekly points
  (mean x availability x games, computed exactly, no simulation).
- **Win-probability pick:** the lineup with the highest simulated
  probability of beating the opponent.

**Main assumptions:** players and games are independent, scores are normal,
positions and daily lineup changes are ignored, and the opponent's lineup is
fixed. See Section 9.

## 3. Simulation algorithms

1. **Monte Carlo weekly simulation.** For each player we draw availability
   (Bernoulli) and a score (normal) for every scheduled game, for n = 200,000
   simulated weeks.
2. **Common random numbers.** All players in a league are simulated once.
   Every candidate lineup (286 for 10 starters, 1,287 for 5) is scored on the
   same simulated weeks. Differences between lineups are then measured on
   paired weeks, which cancels most of the noise. On real data this cut the variance of a lineup-versus-lineup difference about 3.8-fold compared with independent runs, in the one matchup we checked (T5 vs T4, 10 starters; `outputs/convergence_real_summary.csv`).
3. **Win probability with a CI.** P(win) = share of simulated weeks in which
   our total beats the opponent's (ties count as half), with a normal-
   approximation 95% CI.
4. **Held-out evaluation (avoiding the winner's curse).** Picking the best of
   hundreds of noisy estimates and reporting that same estimate overstates
   it. So we draw two independent sets of 200,000 weeks. The first set
   chooses the win-probability pick. The second set measures its gain over
   the points pick with a paired 95% CI. The gain is exactly 0 when the two
   picks agree.
5. **Many leagues.** One league's result depends heavily on its rosters, so
   the whole experiment is repeated over 50 independently drafted leagues.
   Each league has 30 decisions (each of the 15 pairs of teams, with each team
   taking a turn choosing). CIs for league-level results come from a bootstrap
   that resamples whole leagues, because decisions in the same league are not
   independent.

Reproducibility: one random generator with seed 42 per script, with an
independent child generator per league. Run instructions are in `README.md`.

## 4. Validation

- **Against theory (toy data).** For a two-team example with a known exact
  answer, theory gives P(X wins) = 0.356. Simulation gives 0.352, 95% CI
  (0.342, 0.361), n = 10,000. The theoretical value is inside the CI. Source:
  `python run_matchup.py`.
- **Convergence.** The CI half-width of the P(win) estimate shrinks like
  1/sqrt(n). On the toy example, from n = 100 to n = 1,000,000, the fitted
  log-log slope is -0.496 (theory: -0.5). At n = 1,000,000 the estimate is
  0.3567 against a theoretical 0.3560. Sources: `outputs/convergence.png`,
  `outputs/convergence.csv`, `outputs/convergence_summary.csv`
  (`python convergence_plot.py`). On real data the fitted slope is -0.508
  (`outputs/convergence_real_summary.csv`).
- **Real-data check.** For every player in the example league, the simulated
  mean and SD of the weekly total (n = 200,000) are compared with their exact
  values under the model (including the clip at 0). Here
  z = (simulated mean - exact mean) / (exact SD / sqrt(n)).
  - Players: |z| > 1.96 for 3 of 78 (3.8%; about 5% expected by chance),
    largest |z| = 2.39. Simulated SDs are within 0.37% of the exact SDs.
  - Each team's 10-man points-pick lineup: |z| between 0.06 and 1.26;
    simulated SDs within 0.1% of exact.
  - The clip at 0 adds at most 0.12 points to any player's expected weekly
    total (`Clip_Effect` column), so the points pick (which ignores clipping)
    is effectively exact.

  Sources: `outputs/validation_players.csv`, `outputs/validation_lineups.csv`
  (`python -m fantasy_experiment.validate_model`).
- **Winner's curse check.** In a synthetic test where all lineups are truly
  equal (true gain 0), the in-sample gain of the best-looking lineup was
  +0.0033 with a CI that excluded 0. The held-out gain was -0.0001, CI
  (-0.0032, +0.0030). This shows why we report held-out gains.
- **Robustness to seed and n (one league, 10 starters).** Across seeds 42, 1,
  2 and 3 at n = 200,000, the picks differed in 7 of 30 decisions for every
  seed, and the held-out gain was above 0 in all 7 for every seed. Source:
  `outputs/exp1_robustness_summary.csv`.
- **Reproducibility.** League 1 of Experiment 1 and the full 50-league
  SD x 1.5 sensitivity run were rerun from scratch with the same seeds and
  matched the saved outputs exactly (0 differing cells, including bootstrap
  CIs; `outputs/repro_check.csv`).
- **Automated tests.** 45 unit tests cover the model (including the exact
  weekly mean and SD), lineups, draft, matchup selection, summaries, and the
  final-report analyses (`fantasy_experiment/tests/test_final.py`).
- **Number audit.** Every number in the final-report drafts was checked by a
  script against the output CSV it cites (`final_report_drafts/verification_report.md`).

## 5. Experiment 1 results

Setup: 50 drafted leagues x 30 decisions = 1,500 decisions per lineup size,
n = 200,000 simulated weeks per run. Gains are in percentage points (pts) of
win probability. Brackets are 95% CIs from the league bootstrap. Source:
`outputs/exp1_leagues_summary.csv`.

| Starters | Lineups per decision | Decisions where the picks differ | Mean held-out gain per decision | Mean held-out gain when picks differ |
|---|---|---|---|---|
| 10 | 286 | 143 of 1,500 = 9.5% (7.2%, 11.9%) | +0.017 pts (+0.012, +0.022) | +0.18 pts (+0.14, +0.22) |
| 5 | 1,287 | 135 of 1,500 = 9.0% (6.7%, 11.6%) | +0.031 pts (+0.019, +0.044) | +0.34 pts (+0.25, +0.43) |

When the picks differed, the held-out gain's own CI was above 0 in 90 of 143
decisions (10 starters) and 91 of 135 (5 starters).

**Where the picks disagree.** Figure 1 groups decisions by how likely our team
is to win with the points pick. Source: `outputs/exp1_balance.csv`.

![Figure 1: share of decisions where the picks differ, and the gain when they differ, by matchup balance](../outputs/exp1_balance.png)

*Figure 1. Left: share of decisions where the win-probability pick differs
from the points pick. Right: held-out gain when they differ. 95% CIs from the
league bootstrap.*

- In even matchups (points-pick P(win) 0.4-0.6), the picks differ in only
  2.8% of decisions with 10 starters (0.9%, 5.4%) and 1.7% with 5 (0.3%, 3.6%).
- In lopsided matchups they differ far more often: 13.5% and 18.9% for P(win)
  below 0.2 and above 0.8 with 10 starters, and 18.6% and 10.4% with 5.
- This U-shape matches the intuition: variance matters little when a matchup
  is a coin flip, and most when one team is a clear underdog (wants more
  risk) or a clear favorite (wants less).

**Interpretation.** About 1 decision in 10 changes. When it does, the gain is
real but small: under half a percentage point of win probability on average.
Over a 20-week season, the mean gain per decision adds up to only about
0.003 expected wins with 10 starters (20 x 0.017 pts) and about 0.006 with 5
(20 x 0.031 pts). So the benefit is real but tiny for a typical manager. It
is concentrated in lopsided matchups (Figure 1), where a clear underdog or a
clear favourite gains most from thinking about variance rather than only the
average.

**A worked example.** The decision with the largest held-out gain at 10 starters (league 39, team T5 against T1; chosen by a rule fixed before plotting) shows what a disagreement looks like. T1, led by Nikola Jokić, has an expected weekly total of 1,382.9, so T5 is a clear underdog. The points pick (expected 1,266.5, SD 92.2) starts Donte DiVincenzo and benches Zion Williamson; the win-probability pick (expected 1,266.4, SD 99.4) does the opposite. The two players have the same expected weekly points (91.7: DiVincenzo averages 30.6 fantasy points with availability 1.00 and 3 games; Williamson averages 37.6 with availability 0.61 and 4 games), but Williamson's uncertain availability widens the lineup's spread, which helps an underdog: selection-run P(win) rises from 19.7% to 20.5% (`outputs/fig_example_lineups.csv`, `outputs/leagues_rosters.csv`, `outputs/ns_estimates_drafted.csv`). Figure C1 in Section 6 plots all 286 lineups of this decision.


## 6. How expected points and win probability are related (feedback 1)

After the in-class presentation we were asked whether expected points and win probability are strongly positively correlated, and whether that correlation can be characterized in this setting. This section does so.

### Method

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


#### 1. The correlation is extremely strong overall, and weaker where the decision is made

Source: `outputs/corr_summary.csv` (mean over decisions, league-bootstrap CI; P10 = 10th percentile over decisions).

| Lineups compared | Statistic | 10 starters: mean (95% CI) | 10 starters: P10 | 5 starters: mean (95% CI) | 5 starters: P10 |
|---|---|---|---|---|---|
| All candidates | Spearman | 0.997 (0.997, 0.997) | 0.993 | 0.991 (0.990, 0.991) | 0.980 |
| All candidates | Kendall | 0.966 (0.964, 0.967) | 0.931 | 0.927 (0.926, 0.928) | 0.878 |
| Top 20 by mu_L | Spearman | 0.967 (0.963, 0.972) | 0.917 | 0.944 (0.939, 0.949) | 0.859 |
| Top 20 by mu_L | Kendall | 0.899 (0.891, 0.907) | 0.779 | 0.857 (0.849, 0.865) | 0.695 |

- Across all candidate lineups, ranking by expected points and ranking by
  win probability are almost the same: Spearman 0.997 (10 starters) and
  0.991 (5 starters). The intuition behind the feedback is right.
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

#### 2. The correlation dips in lopsided matchups, mirroring where the picks disagree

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

#### 3. A two-number summary (mean and SD) almost completely determines P(win)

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
fit does not show that the residual matters near the top; part 5 below shows
that directly, on the two picks.

*Caveat.* The sign of the SD coefficient in these linear fits
agrees with theory in only 62% (10 starters) and 51% (5 starters) of
decisions (`Coef_Sigma_Sign_As_Theory`). The fit is over all lineups, and in
one decision the weak lineups (many bench players) can be underdogs while the
strong ones are favourites, so the SD effect changes sign inside one
regression. The mean and SD of a lineup are also correlated. The pooled fits
with decision fixed effects have the same problem. The direct test in
part 5 below, on the two picks themselves, is the clean check of the sign.

#### 4. Why SD helps underdogs and hurts favourites, and why disagreement is U-shaped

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

#### 5. When the picks differ: what is traded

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

### Interpretation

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

## 7. Non-stationarity (feedback 2)

The presentation feedback also pointed out that the model assumes the data are stationary, which may not hold.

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

### (a) Drift test: first half vs second half of the season so far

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

### (b) Recency-weighted estimators in Experiment 1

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

### (c) Backtest on Jan 19-25, 2026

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

#### P(win) vs real outcomes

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

#### Weekly totals vs real totals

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

#### What the backtest says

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
   main limitation noted in the draft report. Streaky absences, skewed scores and
   drift are the likely sources. Teammate correlation, as we modelled it,
   cannot explain it: it changes a lineup's SD by about 1%
   (`outputs/teammate_sd_effect.csv`). Per the derivation in Section 6, more variance pushes matchups toward even,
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

### Overall conclusion on non-stationarity

The stationarity assumption is not clearly violated for scoring means.
Player-level drift tests are weak, although the p-values lean small.
Availability is the least stable input, and individual injuries (Jokić)
clearly change it, although the correlation comparison mixes real change
with sampling noise. The choice of estimator changes which lineup is best
far more often than the choice of objective does. The
backtest shows the variance is understated under every estimator. It cannot
rank the estimators with confidence after one week, though EWMA did best and
last15 worst. In short, non-stationarity is the main threat to the
*level* of the forecasts (means and win probabilities). The comparison
between objectives (win probability vs expected points) stays qualitatively
the same under every estimator: a minority of decisions change and the gains
are small, largest at 5 starters with unstable availability.

## 8. Experiment 3: sensitivity to the player model

### Method

Experiment 1 was re-run with one input changed at a time and everything
else fixed: the same 50 drafted leagues and rosters, the same child
generators (seed 42), n = 200,000 replications per run, the week of Jan
12-18, 2026, and k = 10 and k = 5 starters. Each run has 50 leagues x 30
ordered pairs = 1,500 decisions per k. As in Experiment 1, picks are made on
a selection run and the gain is measured on an independent evaluation run
(held-out gain). CIs are 95% bootstrap CIs over leagues (10,000 resamples).

| Factor | Values | What changes |
|---|---|---|
| SD multiplier | 0.75, **1.0**, 1.25, 1.5 | every player's game-score SD is multiplied |
| Availability multiplier | **1.0**, 0.9, 0.8 | every player's availability is multiplied (capped at 1) |
| Teammate correlation rho | **0**, 0.1, 0.2 | one shared Normal shock per NBA team and game, so teammates' game scores have correlation rho |

Bold = Experiment 1 baseline (`outputs/exp1_leagues_summary.csv`). The
rosters do not change, because the draft always uses the unscaled full-season
estimates. Only the simulation inputs change.

Command: `bash run_final.sh` (runs `run_exp1_variant` for each tag), then
`python -m fantasy_experiment.run_sensitivity`.

### Results

Gains are in percentage points (pct. pts) of win probability.

**Table S1. 10 starters** (source: `outputs/sens_summary.csv`)

| Setting | Decisions that differ | Share differ (95% CI) | Held-out gain when differ, pct. pts (95% CI) |
|---|---|---|---|
| SD x 0.75 | 185 / 1,500 | 12.3% (9.9-14.8) | 0.20 (0.16-0.24) |
| **SD x 1.0 (baseline)** | 143 / 1,500 | 9.5% (7.2-11.9) | 0.18 (0.14-0.22) |
| SD x 1.25 | 121 / 1,500 | 8.1% (5.9-10.3) | 0.14 (0.10-0.17) |
| SD x 1.5 | 124 / 1,500 | 8.3% (6.1-10.5) | 0.10 (0.08-0.13) |
| Availability x 0.9 | 102 / 1,500 | 6.8% (4.7-9.0) | 0.10 (0.07-0.13) |
| Availability x 0.8 | 85 / 1,500 | 5.7% (3.8-7.8) | 0.05 (0.02-0.07) |
| rho = 0.1 | 148 / 1,500 | 9.9% (7.5-12.4) | 0.16 (0.13-0.20) |
| rho = 0.2 | 142 / 1,500 | 9.5% (7.2-11.9) | 0.18 (0.14-0.23) |

**Table S2. 5 starters** (source: `outputs/sens_summary.csv`)

| Setting | Decisions that differ | Share differ (95% CI) | Held-out gain when differ, pct. pts (95% CI) |
|---|---|---|---|
| SD x 0.75 | 158 / 1,500 | 10.5% (7.9-13.5) | 0.44 (0.34-0.55) |
| **SD x 1.0 (baseline)** | 135 / 1,500 | 9.0% (6.7-11.6) | 0.34 (0.25-0.43) |
| SD x 1.25 | 113 / 1,500 | 7.5% (5.3-9.9) | 0.28 (0.20-0.37) |
| SD x 1.5 | 101 / 1,500 | 6.7% (4.7-9.0) | 0.26 (0.19-0.34) |
| Availability x 0.9 | 82 / 1,500 | 5.5% (3.5-7.7) | 0.19 (0.14-0.26) |
| Availability x 0.8 | 57 / 1,500 | 3.8% (2.3-5.5) | 0.12 (0.07-0.17) |
| rho = 0.1 | 133 / 1,500 | 8.9% (6.5-11.4) | 0.34 (0.26-0.43) |
| rho = 0.2 | 139 / 1,500 | 9.3% (6.8-12.0) | 0.33 (0.26-0.41) |

![Figure S1](../outputs/sens_summary.png)

*Figure S1. Top row: share of decisions that differ; bottom row: held-out gain when they differ; one column per factor; 95% CI bars (`outputs/sens_summary.png`).*

**Table S3. How balanced the matchups are in each run** (source:
`outputs/sens_balance.csv`; balance = held-out P(win) of the points pick)

| Setting | Mean abs(P(win) - 0.5), k=10 | Share with P(win) in [0.4, 0.6], k=10 | Mean abs(P(win) - 0.5), k=5 | Share in [0.4, 0.6], k=5 |
|---|---|---|---|---|
| SD x 0.75 | 0.261 | 18.9% | 0.260 | 18.0% |
| **Baseline** | 0.244 | 21.1% | 0.240 | 19.7% |
| SD x 1.25 | 0.227 | 24.0% | 0.221 | 22.0% |
| SD x 1.5 | 0.211 | 26.7% | 0.203 | 24.1% |
| Availability x 0.9 | 0.204 | 27.1% | 0.195 | 24.8% |
| Availability x 0.8 | 0.174 | 32.3% | 0.163 | 30.9% |
| rho = 0.1 | 0.244 | 21.1% | 0.240 | 19.7% |
| rho = 0.2 | 0.244 | 21.1% | 0.240 | 20.0% |

### Interpretation

1. **The main conclusion holds in every setting** (`outputs/sens_summary.csv`). The two objectives pick
   the same lineup in about 88-96% of decisions. When they differ, the
   held-out gain is positive, with every CI above zero, and no point
   estimate exceeds half a percentage point of win probability (largest:
   0.44 at SD x 0.75, k=5).

2. **More noise means fewer disagreements and smaller gains, not more.**
   The draft report predicted the opposite ("We expect larger variance to
   make the rules disagree more often"), and that prediction was wrong.
   This seems backwards at first: if outcomes are more random, should variance
   not matter more? The normal approximation from the correlation analysis
   explains it. The rate at which SD is worth expected points is
   -(d/s)(sigma_L/s), where d = mu_L - mu_O and s is the SD of the score
   difference. A larger SD (or the extra Bernoulli variance from lower
   availability) increases s, which shrinks d/s and moves every matchup
   toward a coin flip. Table S3 (`outputs/sens_balance.csv`) confirms this. As the SD multiplier goes
   from 0.75 to 1.5, the mean distance of P(win) from 0.5 falls from 0.261 to
   0.211 (k=10), and the share of near-even matchups rises from 18.9% to
   26.7%. In near-even matchups, variance is worth almost nothing, so the
   two objectives agree. Lower SD does the reverse: matchups become more
   lopsided, so the underdog needs variance more and the favourite is
   hurt by it more.

3. **Availability is the most influential input** (`outputs/sens_summary.csv`,
   `outputs/sens_balance.csv`). Cutting every player's
   availability by 20% cuts the disagreement rate by 40-58% (9.5% to 5.7% at
   k=10; 9.0% to 3.8% at k=5). It cuts the gain when the picks differ by
   about two thirds (0.18 to 0.05; 0.34 to 0.12 pct. pts). Lower
   availability shrinks every team's expected total, and with it the
   difference between the teams, while it adds variance. Matchups therefore
   become even more balanced than under SD x 1.5 (Table S3). Together with
   the non-stationarity results (availability is the least stable input),
   this makes availability the input to estimate most carefully.

4. **Moderate teammate correlation (rho = 0.1, 0.2) changes almost
   nothing.** Every CI overlaps the baseline almost entirely, and the mean
   distance of P(win) from 0.5 is unchanged to three decimals (Table S3). In
   this model the shock only adds covariance between players on the same NBA
   team in the same game. We counted such pairs in every lineup used in the
   rho runs (Table S4).

   **Table S4. NBA-teammate pairs among starters** (source:
   `outputs/teammate_pairs.csv`; lineups = points pick, win-prob pick and
   opponent lineup of all 3,000 decisions per k in each rho run)

   | | Possible pairs | Mean teammate pairs | Share with 0 | Share with 1 | Share with 2 | Share with 3+ | Max |
   |---|---|---|---|---|---|---|---|
   | Points pick, 10 starters | 45 | 1.32 | 18.0% | 48.3% | 21.0% | 12.7% | 4 |
   | Points pick, 5 starters | 10 | 0.34 | 67.3% | 32.0% | 0.3% | 0.3% | 3 |
   | Our pick x opponent (cross), 10 starters | 100 | 2.62 | 5.7% | 18.9% | 22.5% | 52.8% | 8 |
   | Our pick x opponent (cross), 5 starters | 25 | 0.70 | 48.9% | 34.8% | 13.7% | 2.5% | 4 |
   | Full 13-man roster | 78 | 2.11 | 7.0% | 28.3% | 33.0% | 31.7% | 8 |

   So most 10-man lineups do contain teammates (82% have at least one
   pair). "Few teammates" is therefore not the explanation. The data point
   to two other reasons:
   - **The added covariance is small.** Using the shock covariance (exact
     for unclipped scores and checked against the simulator in a unit
     test), it raises a lineup's SD by +0.5% on average at rho = 0.1 and
     +1.0% at rho = 0.2 (10 starters). The largest increase in any lineup
     is +3.4% at 10 starters and +3.7% at 5 (`outputs/teammate_sd_effect.csv`).
   - **It cancels in the score difference.** Our lineup and the opponent's
     share 2.62 cross pairs on average (`outputs/teammate_pairs.csv`), about as many as their combined
     within-lineup pairs (1.32 + 1.32). Within pairs raise the variance of
     the difference and cross pairs lower it. The SD of the difference
     changes by 0.0% on average (mean absolute change 0.35% at rho = 0.1,
     0.70% at rho = 0.2; range -2.8% to +2.6% at rho = 0.2, 10 starters;
     `outputs/teammate_sd_effect.csv`).

   Changes of that size are much smaller than the SD x 0.75-1.5 range in
   Table S1, so the picks barely move. Two caveats: rho is a common shock
   with positive correlation only (real teammates can also compete for
   shots), and absences stay independent. Streaky absences, which the
   backtest's understated variance points to as a plausible cause, are not tested here.

5. **SD x 1.5 at k=10 is not monotone** (8.1% to 8.3% from 1.25 to 1.5;
   `outputs/sens_summary.csv`),
   but the change is far inside the CIs. Read the trend, not single steps.

### Caveats

- One setting at a time: no interactions (e.g. low availability with high
  SD).
- The multipliers scale every player equally. Real misestimation is
  player-specific, as the recency analysis shows.
- n = 200,000 in every run.
- 50 leagues share most players (97 distinct). The CIs reflect variation
  in team assignment, not in the player pool.

## 9. Limitations

The limitations are ordered by importance, with non-stationarity first.

### 9.1 Non-stationarity (primary limitation)

The model assumes each player's scoring distribution and availability are
the same in every week of the season. Its inputs are equally weighted
averages over every game before the cutoff. Three pieces of evidence show
this matters (details in Section 7):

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
(Section 7c).

### 9.2 Correlation and streaky absences (secondary)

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

### 9.3 Other limitations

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

## 10. Discussion

### 10.1 Design decisions

- **Two objectives on the same lineup set.** Both rules choose among the same
  candidate lineups (286 or 1,287). The points rule uses an exact formula, so
  it has no Monte Carlo noise. The win-probability rule uses simulation. Any
  difference between the two picks therefore comes from the objective, not
  from noise in the points rule.
- **Common random numbers (CRN).** Every lineup in a league is scored on the
  same simulated weeks. On real data this cuts the variance of a
  lineup-versus-lineup difference about 3.8-fold compared with independent
  runs, for the same n, in the one matchup we checked (T5 vs T4, 10
  starters; `outputs/convergence_real_summary.csv`).
- **Held-out evaluation.** Taking the best of hundreds of noisy estimates and
  reporting that same estimate overstates it (winner's curse). One run
  chooses the pick and an independent run measures its gain.
- **Many synthetic leagues, cluster bootstrap.** One league's result depends
  heavily on its rosters, so the experiment is repeated over 50 drafted
  leagues. CIs resample whole leagues, because decisions within a league
  share rosters and simulated weeks.
- **Changing one thing at a time.** Every follow-up run (recency estimators,
  backtest week, sensitivity, teammate correlation) keeps the Experiment 1
  rosters and random-number streams. The recency, sensitivity and teammate
  runs change only the player model, so any difference is caused by that
  change. The backtest also changes the week and its schedule.

### 10.2 Challenges

- **Runtime.** Each run scores up to 1,287 lineups per team against 5
  opponents, over 200,000 simulated weeks, in 50 leagues. On a laptop the
  original code was too slow to run every variant in the time available
  (run times were observed, not recorded in an output file). We wrote an
  exact vectorized evaluator (`fastpairs.py`). It builds each lineup's
  totals once, in the same order of addition, so the results are
  bit-identical, and it is several times faster. Equality with the
  original was checked on real leagues and in a unit test with many tied
  values.
- **Selection bias.** Early in-sample gains looked larger than they really
  were. The held-out design fixed this.
- **Results depend on rosters.** One league gave 7 of 30 disagreements
  (`outputs/exp1_pairs.csv`). The 50-league average is about 1 in 10
  (`outputs/exp1_leagues_summary.csv`). This
  is why we moved to many leagues.
- **Getting the data.** The stats.nba.com API times out, so the download
  retries.

### 10.3 What we learned

- Expected points and win probability rank lineups almost identically (rank
  correlation above 0.99 across all lineups). Near the top they disagree
  enough to change about 1 decision in 10 (`outputs/corr_summary.csv`,
  `outputs/exp1_leagues_summary.csv`).
- A normal approximation with just two numbers, the lineup's mean and SD,
  reproduces the simulated win probability to about 0.1 percentage points.
  The sign of dP/dsigma is -(mu_L - mu_O), and that explains when and why the
  picks disagree.
- The decision-relevant uncertainty is less about the objective than about
  the inputs. See the non-stationarity and sensitivity results for how much
  the estimator and the variance assumptions move the decisions.

### 10.4 Are the results reasonable?

Yes, on several checks. The simulator matches exact theory (toy z-checks,
exact weekly mean and SD on real data). CI half-widths shrink like
1/sqrt(n): the fitted slope is -0.496 on the toy example
(`outputs/convergence_summary.csv`) and -0.508 on real data
(`outputs/convergence_real_summary.csv`). In-sample and held-out gains behave as the winner's-curse argument
predicts: among differing decisions at 10 starters the in-sample gain
averages 0.19 pct. pts and the held-out gain 0.18
(`outputs/exp1_leagues_detail.csv`, Diff vs Holdout_Gain). The direction of every switch (underdogs add variance, favourites
remove it) matches the derivative in 98-99% of disagreements
(`outputs/corr_picks_differ.csv`). The size of the
gain (fractions of a percentage point) is also plausible: the
win-probability pick is always within the top 5 lineups by expected points,
and it gives up only 1-3 expected points out of a mean weekly total of
1,266 at 10 starters (`outputs/corr_picks_differ.csv`,
`outputs/exp1_leagues_detail.csv`).

### 10.5 Software used, and alternatives

- **Python with numpy, pandas and matplotlib.** Vectorized Monte Carlo is
  fast enough after the exact rewrite. `numpy.random.Generator.spawn` gives
  independent, reproducible child streams per league, and runs in a process
  pool give identical results to serial runs. We avoided scipy on purpose.
  The rank correlations, the t distribution (regularized incomplete beta)
  and the Benjamini-Hochberg correction are about 100 lines and unit-tested.
- **nba_api** for game logs. It is free and complete, but the endpoint is
  rate-limited and fragile. Alternatives (Basketball-Reference scraping,
  paid feeds) are either against terms of service or cost money.
- **Alternatives and trade-offs.**
  - *Simio or Arena* (discrete-event packages from the course) suit queueing
    and flow models with entities and resources. Our model has no queues or
    time dynamics, just repeated weekly draws, so a spreadsheet-style Monte
    Carlo in code is simpler and far faster to vary.
  - *Excel with @RISK* would handle one matchup but not 1,500 decisions x
    1,287 lineups (5 starters) x 200,000 weeks.
  - *R* would work equally well. We used Python for nba_api.
  - *A closed form.* The normal approximation is nearly exact here, so a
    pure formula would reproduce most results instantly. The simulation is
    still needed to validate it, and to handle what the formula cannot:
    skewed scores, correlated teammates, streaky absences.
  - *GPU or numba* would make larger n and more leagues cheaper. We did not
    need them.

### 10.6 How the project fits within IEOR

This is decision-making under uncertainty with a stochastic objective, i.e.
simulation optimization. We choose the best of a finite set of alternatives
by simulated performance. It uses the core simulation-course tools:
input modelling from data (distribution fitting, an availability model),
output analysis (CIs, convergence, cluster bootstrap), variance reduction
(common random numbers), and ranking and selection (picking the best of many
noisy alternatives and correcting for the selection bias with a held-out
run). The central finding, maximizing expected value vs maximizing the
probability of beating a target, is the same trade-off as in portfolio
selection (safety-first), project bidding and inventory service-level
targets. An underdog should take more risk and a favourite less, which is a
general result for "beat a threshold" objectives.

## 11. Next steps

1. **Experiment 2 (waiver add), deprioritized.** The design is in the draft
   report: top 20 free agents x 13 possible drops = 260 candidate rosters,
   each re-optimized with the same rule, held-out evaluation. We postponed it
   to answer the presentation feedback (correlation, non-stationarity) first.
   A waiver move changes the roster for many weeks, so we expect larger
   differences between the rules than for a single week's lineup.
2. **A better player model.** Use recency-weighted or Bayesian shrinkage
   estimates of mean and availability, injury news, and a model of streaky
   absences (e.g. a two-state Markov chain for healthy and injured). Add
   correlated teammates and skewed score distributions; the normal
   approximation can no longer be used once these are in.
3. **Daily lineups and positions**, which real leagues use. They make the
   decision a sequence of daily choices.
4. **9-category scoring** (the author's real league). Win probability then
   becomes the probability of winning a majority of 9 categories, where the
   difference from "expected value" should be much larger.
5. **More backtest weeks**, so that the calibration of predicted win
   probabilities can be assessed with a meaningful sample.

## 12. Conclusion

Expected points is a strong default for setting a weekly lineup. Across 1,500 decisions per lineup size, expected points and simulated win probability rank lineups almost identically, and the two rules choose the same lineup about nine times in ten. When they differ, the win-probability pick is a near neighbour of the points pick (always in the top 5 by expected points), it trades a point or two of expected total for a better spread (more for underdogs, less for favourites), and the held-out gain is a fraction of a percentage point of win probability. A two-number normal approximation explains when and why this happens.

The larger lesson comes from the stationarity analysis: the choice of player estimates moves the best lineup far more often than the choice of objective, availability is the least stable and most influential input, and the model's variance is too small. For a manager, the first question is which data to trust; the choice of objective is a tie-breaker that matters mainly when a matchup is lopsided.

## Appendix A. Example league (seed-42 draft)

Rosters in draft order. "Starters" are each team's 10 players with the highest
expected weekly points (the points pick), and "Bench" are the other 3. Source:
`outputs/league_example.csv`, which also gives each player's NBA team, mean,
SD, availability, games that week and draft pick. The full pick-by-pick
order is in `outputs/draft_order.csv`.

| Team | Starters (points pick) | Bench |
|---|---|---|
| T1 | Nikola Jokić, Deni Avdija, James Harden, Karl-Anthony Towns, Amen Thompson, Brandon Ingram, Ivica Zubac, Josh Hart, DeMar DeRozan, OG Anunoby | Paolo Banchero, Jalen Duren, Anthony Black |
| T2 | Luka Dončić, Alperen Sengun, Anthony Edwards, Devin Booker, Pascal Siakam, Trey Murphy III, Alex Sarr, Chet Holmgren, VJ Edgecombe, Immanuel Quickley | Desmond Bane, Dillon Brooks, Jerami Grant |
| T3 | Tyrese Maxey, Donovan Mitchell, Jamal Murray, Kevin Durant, Michael Porter Jr., De'Aaron Fox, Bam Adebayo, Dyson Daniels, Norman Powell, Nic Claxton | Jaren Jackson Jr., Jarrett Allen, CJ McCollum |
| T4 | Shai Gilgeous-Alexander, Jaylen Brown, Scottie Barnes, LaMelo Ball, Keyonte George, Cooper Flagg, Nikola Vučević, Payton Pritchard, P.J. Washington, Jabari Smith Jr. | Victor Wembanyama, Rudy Gobert, Santi Aldama |
| T5 | Cade Cunningham, Josh Giddey, Evan Mobley, Lauri Markkanen, Derrick White, Mikal Bridges, Russell Westbrook, Nickeil Alexander-Walker, Kon Knueppel, Naz Reid | Giannis Antetokounmpo, Zion Williamson, Ryan Rollins |
| T6 | Jalen Johnson, Kawhi Leonard, Jalen Brunson, Stephen Curry, Julius Randle, Miles Bridges, Jimmy Butler III, Onyeka Okongwu, Shaedon Sharpe, Donovan Clingan | Stephon Castle, Kyshawn George, Andrew Wiggins |

**Main matchup.** The rule fixed before simulation (the two teams with the
closest expected weekly totals) picks T2 vs T4: expected totals 1329.1 vs 1331.4.
T2 chooses its lineup and T4's lineup is fixed. Both selection rules pick
the same lineup, with held-out P(win) 0.497. Across all 30 ordered pairs in
this league, the picks differ in 7. Sources: `outputs/exp1_lineups.csv`,
`outputs/exp1_pairs.csv`.

## Appendix B. Code and how to run it

Repository: https://github.com/justinwahyudi/ieor-174-fantasy-sim (branch `main`). `README.md` gives setup (Python virtual environment, `pip install -r requirements.txt`) and every command. In brief:

- `python -m fantasy_experiment.download_data` downloads the 2025-26 game log; `python -m fantasy_experiment.draft --cutoff 2026-01-12` builds the example league.
- `python -m fantasy_experiment.run_exp1_leagues --week-start 2026-01-12 --week-end 2026-01-18` runs Experiment 1 over 50 leagues (10 and 5 starters).
- `bash run_final.sh` runs every final-report simulation in order (correlation analysis, recency estimators, backtest, sensitivity and teammate-correlation variants; several hours on a laptop), with logs in `logs/`.
- `python -m unittest discover -s fantasy_experiment/tests -t .` runs the 45 unit tests.

All outputs cited in this report are in `outputs/`; every figure and table names its source file.
