# Experiment 3: Sensitivity to the player model (draft)

## Method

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
| Teammate correlation rho (optional task 4) | **0**, 0.1, 0.2 | one shared Normal shock per NBA team and game, so teammates' game scores have correlation rho |

Bold = Experiment 1 baseline (`outputs/exp1_leagues_summary.csv`). The
rosters do not change, because the draft always uses the unscaled full-season
estimates. Only the simulation inputs change.

Command: `bash run_final.sh` (runs `run_exp1_variant` for each tag), then
`python -m fantasy_experiment.run_sensitivity`.

## Results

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

Figure: `outputs/sens_summary.png` (top row: share of decisions that
differ; bottom row: held-out gain when they differ; one column per factor;
95% CI bars).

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

## Interpretation

1. **The main conclusion holds in every setting** (`outputs/sens_summary.csv`). The two objectives pick
   the same lineup in about 88-96% of decisions. When they differ, the
   held-out gain is positive, with every CI above zero, and no point
   estimate exceeds half a percentage point of win probability (largest:
   0.44 at SD x 0.75, k=5).

2. **More noise means fewer disagreements and smaller gains, not more.**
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

## Caveats

- One setting at a time: no interactions (e.g. low availability with high
  SD).
- The multipliers scale every player equally. Real misestimation is
  player-specific, as the recency analysis shows.
- n = 200,000 in every run (the allowed reduction to 50,000 was not needed).
- 50 leagues share most players (97 distinct). The CIs reflect variation
  in team assignment, not in the player pool.
