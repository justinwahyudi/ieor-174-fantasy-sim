# Choosing a Fantasy Basketball Lineup: Expected Points or Win Probability?

**INDENG 174, Draft Report.** Justin Wahyudi, 11/30/26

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
  1/sqrt(n). On the toy example, from n = 100 to n = 1,000,000, the fitted
  log-log slope is -0.496 (theory: -0.5). At n = 1,000,000 the estimate is
  0.3567 against a theoretical 0.3560. Sources: `outputs/convergence.png`,
  `outputs/convergence.csv`, `outputs/convergence_summary.csv`
  (`python convergence_plot.py`).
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
- **Automated tests.** 23 unit tests cover the model (including the exact
  weekly mean and SD), lineups, draft, matchup selection and summaries.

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
- **Leagues share most of their players.** Only 97 different players appear
  across the 50 leagues, and 60 of them are in every league
  (`outputs/leagues_player_counts.csv`). The 50 leagues therefore show how
  results vary when the same players are split among teams differently. They
  say little about leagues with a different player pool (e.g. deeper rosters
  or more teams).
- **One week.** All results are for Jan 12-18, 2026.

The limitation that matters most is that **weekly variance is probably understated**. Real absences come in streaks, teammates' scores are correlated, and real scores are skewed, but the model treats every score as independent and normal. Win probability against a fixed opponent depends on the spread of our weekly total as well as its mean, so understating variance makes every lineup look more predictable than it is. That inflates win probabilities when we are favored and deflates them when we are the underdog. It also biases comparisons between lineups that differ mainly in risk, such as a steady lineup against one with several volatile or injury-prone players. The other limitations change which players we can choose (positions, daily lineups) or how general the results are (synthetic leagues, one week). This one distorts the main quantity we optimize for every lineup.

## 7. Remaining work (before the final report, Dec 16)

- **Experiment 2: waiver add.** Does choosing a free-agent pickup by win
  probability differ from choosing by expected points? Design: use the same 50 leagues and the same 30 ordered pairs per league as Experiment 1. The free-agent pool is every player not on a roster after the draft. To keep the search small, we consider only the top 20 free agents by expected weekly points. Each candidate move is one add plus one drop, which gives 20 × 13 = 260 candidate rosters. For each candidate roster, we re-choose the lineup with the same rule we are testing. The points rule takes the move with the highest expected total. The win-probability rule takes the
  move with the highest simulated P(win) against the fixed opponent. As in Experiment 1, moves are selected on one set of simulations and evaluated on fresh held-out simulations. We report how often the two rules pick a different move, and the held-out P(win) gain of the win-probability pick over the points pick.
- **Experiment 3: sensitivity analysis.** How do the results change with
  availability and score variance? We vary one setting at a time and keep the
  others at baseline:
  - **Score SD:** each player's SD multiplied by 0.75, 1.0 (baseline),
    1.25 and 1.5.
  - **Availability:** each player's availability multiplied by 1.0
    (baseline), 0.9 and 0.8.

  For each setting, we rerun Experiment 1 and report two numbers: the share
  of pairs where the two rules pick different lineups, and the mean held-out
  P(win) gain of the win-probability pick. We expect larger variance to make
  the rules disagree more often.
- **A second week.** Repeat Experiment 1 on Jan 19-25, 2026, the week right after the main week, and compare the model's predictions with what actually happened (backtest). Means, SDs and availability are re-estimated using only games played before Jan 19, so the backtest week is not used for estimation. We compare predicted P(win) with actual results, and predicted weekly totals with actual totals.
- **Convergence plots on real data** (the convergence check above uses the toy example).
- **Final report and 10-minute video,** due Dec 16, 2026.


---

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
