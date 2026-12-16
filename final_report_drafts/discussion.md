# Discussion (draft)

*Short paragraphs to adapt for the final report's discussion section. Numbers
come from the files cited; see `results_*.md` for the tables.*

## Design decisions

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

## Challenges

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

## What we learned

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

## Are the results reasonable?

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

## Software used, and alternatives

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

## How the project fits within IEOR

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

## Next steps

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
