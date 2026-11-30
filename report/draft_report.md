# Choosing a Fantasy Basketball Lineup: Expected Points or Win Probability?

**INDENG 174, Draft Report.** [FILL IN: your name, date]

> Draft skeleton. Items marked **[FILL IN]** need your input or a number that
> has not been saved yet. All other numbers come from the committed outputs in
> `outputs/`, and the file each one comes from is cited.

---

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

[FILL IN: one or two sentences on why this matters to you, e.g. your own
league experience.]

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

**Decision.** A team starts 10 of its 13 players (5 is also tested). The
opponent's lineup is fixed at its 10 (or 5) players with the highest expected
weekly points. Two ways to choose our lineup:
- **Points pick:** the lineup with the highest expected weekly points
  (mean x availability x games, computed exactly, no simulation).
- **Win-probability pick:** the lineup with the highest simulated
  probability of beating the opponent.

**Main assumptions:** players and games are independent, scores are normal,
positions and daily lineup changes are ignored, and the opponent's lineup is
fixed. See Section 6.

## 3. Simulation algorithms

1. **Monte Carlo weekly simulation.** For each player we draw availability
   (Bernoulli) and a score (normal) for every scheduled game, for n = 200,000
   simulated weeks.
2. **Common random numbers.** All players in a league are simulated once.
   Every candidate lineup (286 for 10 starters, 1,287 for 5) is scored on the
   same simulated weeks. Differences between lineups are then measured on
   paired weeks, which cancels most of the noise.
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
  1/sqrt(n) (`outputs/convergence.png`). [FILL IN: fitted slope on the
  log-log plot, expected about -0.5.]
- **Real-data check.** The simulated mean weekly total of a lineup should
  match the exact formula (sum of mean x availability x games). [FILL IN:
  re-run this check on the current rosters and report the simulated mean, the
  formula value, and the z-score.]
- **Winner's curse check.** In a synthetic test where all lineups are truly
  equal (true gain 0), the in-sample gain of the best-looking lineup was
  +0.0033 with a CI that excluded 0. The held-out gain was -0.0001, CI
  (-0.0032, +0.0030). This shows why we report held-out gains.
- **Robustness to seed and n (one league, 10 starters).** Across seeds 42, 1,
  2 and 3 at n = 200,000, the picks differed in 7 of 30 decisions for every
  seed, and the held-out gain was above 0 in all 7 for every seed. Source:
  `outputs/exp1_robustness_summary.csv`.
- **Automated tests.** 22 unit tests cover the model, lineups, draft, matchup
  selection and summaries.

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
[FILL IN: your take on whether that is worth it for a fantasy manager, e.g.
over a season of about 20 weeks.]

## 6. Limitations

- **Positions and daily lineups are ignored.** Any 10 of 13 players can start,
  and the lineup is fixed for the whole week. Real leagues have position slots
  and allow daily changes.
- **Placeholder scoring.** The points formula is not a real league's, and
  category leagues are not modeled.
- **Availability is a proxy.** Games played / team games is not an injury
  forecast and is biased for players traded mid-season. Missed games are
  independent in the model, while real absences come in streaks, so weekly
  variance is probably understated.
- **Normal, independent scores.** Real scores are skewed, and teammates'
  scores are correlated.
- **Fixed opponent.** The opponent does not react to our choice.
- **Synthetic leagues.** Rosters come from a simulated draft, not real leagues.
  A given league can be reproduced only for a fixed pool of players.
- **One week.** All results are for Jan 12-18, 2026.

[FILL IN: which limitation you think matters most, and why.]

## 7. Remaining work (before the final report, Dec 16)

- **Experiment 2: waiver add.** Does choosing a free-agent pickup by win
  probability differ from choosing by expected points? [FILL IN: exact design
  once we agree on it.]
- **Experiment 3: sensitivity analysis.** How do the results change with
  availability and score variance (e.g. scaled SDs, lower availability)?
  [FILL IN: which settings to vary.]
- **A second week.** Repeat Experiment 1 on a week not used for estimation,
  and compare the model's predictions with what actually happened (backtest).
  [FILL IN: which week.]
- **Convergence plots on real data** and the real-data mean check from
  Section 4.
- **Final report and 10-minute video,** due Dec 16, 2026.

[FILL IN: anything from the presentation feedback (Nov 30 / Dec 2) you want
to address.]
