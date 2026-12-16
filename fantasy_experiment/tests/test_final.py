"""Tests for the final-stretch additions (correlation, estimators, variants, stats helpers).
Run from the repo root:  python -m unittest discover -s fantasy_experiment/tests -t .
"""
import math
import unittest
from itertools import combinations

import numpy as np
import pandas as pd

from fantasy_experiment.model import simulate_weekly_totals, weekly_theory


class TestStatsUtils(unittest.TestCase):
    def test_rank_correlations(self):
        from fantasy_experiment.stats_utils import kendall_tau_b, spearman
        x = np.arange(10.0)
        self.assertAlmostEqual(spearman(x, x ** 3), 1.0)
        self.assertAlmostEqual(kendall_tau_b(x, -x), -1.0)
        rng = np.random.default_rng(0)
        a, b = rng.normal(size=40), rng.normal(size=40)
        b[:5] = b[5]                                  # ties
        # brute-force tau-b
        c = d = tx = ty = 0
        for i, j in combinations(range(40), 2):
            sx, sy = np.sign(a[i] - a[j]), np.sign(b[i] - b[j])
            c += sx * sy > 0
            d += sx * sy < 0
            tx += sx == 0
            ty += sy == 0
        n0 = 40 * 39 / 2
        self.assertAlmostEqual(kendall_tau_b(a, b), (c - d) / math.sqrt((n0 - tx) * (n0 - ty)))
        self.assertTrue(math.isnan(spearman(a, np.ones(40))))

    def test_t_distribution_and_welch(self):
        from fantasy_experiment.stats_utils import t_sf_two_sided, welch_t_test
        self.assertAlmostEqual(t_sf_two_sided(2.0, 10), 0.0733880, places=6)   # tables
        self.assertAlmostEqual(t_sf_two_sided(1.0, 1), 0.5, places=10)         # Cauchy
        self.assertAlmostEqual(t_sf_two_sided(1.959964, 1e7), 0.05, places=5)  # -> normal
        t, df, p, diff = welch_t_test([1, 2, 3, 4], [2, 4, 6, 8, 10])
        self.assertAlmostEqual(diff, 3.5)
        va, vb = np.var([1, 2, 3, 4], ddof=1) / 4, np.var([2, 4, 6, 8, 10], ddof=1) / 5
        self.assertAlmostEqual(t, 3.5 / math.sqrt(va + vb))
        self.assertAlmostEqual(df, (va + vb) ** 2 / (va ** 2 / 3 + vb ** 2 / 4))
        self.assertAlmostEqual(p, t_sf_two_sided(t, df))

    def test_welch_false_positive_rate(self):
        from fantasy_experiment.stats_utils import welch_t_test
        rng = np.random.default_rng(1)
        ps = [welch_t_test(rng.normal(0, 1, 15), rng.normal(0, 3, 20))[2] for _ in range(2000)]
        self.assertAlmostEqual(np.mean(np.array(ps) < 0.05), 0.05, delta=0.015)

    def test_bh(self):
        from fantasy_experiment.stats_utils import bh_adjust
        p = np.array([0.01, 0.04, 0.03, 0.20])
        np.testing.assert_allclose(bh_adjust(p), [0.04, 0.16 / 3, 0.16 / 3, 0.20])   # by hand

    def test_cluster_bootstrap_point_is_pooled_ratio(self):
        from fantasy_experiment.stats_utils import cluster_bootstrap
        df = pd.DataFrame({"L": [1, 1, 2, 3, 3, 3], "x": [1.0, 0, 1, 0, 0, 1]})
        m, lo, hi = cluster_bootstrap(df, "L", "x", rng=np.random.default_rng(0), n_boot=500)
        self.assertAlmostEqual(m, 0.5)
        self.assertLessEqual(lo, m)
        self.assertGreaterEqual(hi, m)


def drift_log():
    """One team, 40 games; 'Riser' scores 20 then 40; 'Flat' scores 30 always; 'Hurt' misses the last 10."""
    rows = []
    for g in range(40):
        date = pd.Timestamp("2025-11-01") + pd.Timedelta(days=g)
        for name, pts in (("Riser", 20.0 if g < 20 else 40.0), ("Flat", 30.0), ("Hurt", 30.0)):
            if name == "Hurt" and g >= 30:
                continue
            rows.append({"PLAYER_NAME": name, "TEAM_ID": 1, "GAME_ID": g, "GAME_DATE": date,
                         "MIN": 30, "FANTASY_PTS": pts + (g % 3 - 1)})   # small wiggle, mean unchanged
    return pd.DataFrame(rows)


class TestEstimators(unittest.TestCase):
    def test_recency_estimators(self):
        from fantasy_experiment.estimators import recency_estimates
        gl = drift_log()
        last = recency_estimates(gl, "2026-01-01", "last", window=15).set_index("Player")
        self.assertAlmostEqual(last.loc["Riser", "Mean_PPG"], 40.0, delta=0.1)
        self.assertAlmostEqual(last.loc["Hurt", "Avail"], 5 / 15)           # played 5 of last 15
        self.assertEqual(last.loc["Riser", "GP"], 40)                        # season GP kept
        ew = recency_estimates(gl, "2026-01-01", "ewma", half_life=10).set_index("Player")
        self.assertTrue(30 < ew.loc["Riser", "Mean_PPG"] < 40)
        w = 0.5 ** (np.arange(40)[::-1] / 10)
        self.assertAlmostEqual(ew.loc["Hurt", "Avail"], w[:30].sum() / w.sum())
        self.assertAlmostEqual(ew.loc["Flat", "Avail"], 1.0)

    def test_drift_test_flags_riser_only(self):
        from fantasy_experiment.estimators import drift_test
        d = drift_test(drift_log(), "2026-01-01").set_index("Player")
        self.assertTrue(d.loc["Riser", "Sig_BH"])
        self.assertAlmostEqual(d.loc["Riser", "Diff"], 20.0, delta=0.2)
        self.assertFalse(d.loc["Flat", "Sig"])


class TestCorrelation(unittest.TestCase):
    def test_lineup_moments_exact(self):
        from fantasy_experiment.correlation import lineup_moments
        players = pd.DataFrame({"Player": list("abcd"), "Mean_PPG": [30, 20, 25, 40.0],
                                "Std_PPG": [5, 8, 3, 10.0], "Avail": [1, .8, .9, .7], "Games": [3, 4, 2, 3]})
        th = weekly_theory(players)
        m = lineup_moments(th, list("abcd"), 2)
        self.assertEqual(len(m), 6)
        row = m[m["Lineup"] == "a, d"].iloc[0]
        self.assertAlmostEqual(row["Mu"], th.loc["a", "Theory_Mean"] + th.loc["d", "Theory_Mean"])
        self.assertAlmostEqual(row["Sigma"], math.hypot(th.loc["a", "Theory_SD"], th.loc["d", "Theory_SD"]))

    def test_sigma_derivative_sign(self):
        """dP/dSigma has the sign of -(Mu - Opp_Mu) under the normal approximation."""
        from fantasy_experiment.correlation import normal_approx
        for d in (-30.0, 30.0):
            lo = pd.DataFrame({"Mu": [100 + d], "Opp_Mu": [100.0], "Sigma": [40.0], "Opp_Sigma": [40.0]})
            hi = lo.assign(Sigma=41.0)
            dp = float(normal_approx(hi)[0] - normal_approx(lo)[0])
            self.assertEqual(np.sign(dp), -np.sign(d))

    def test_corr_league_matches_run_league(self):
        from fantasy_experiment.correlation import all_decision_stats, corr_league
        from fantasy_experiment.multileague import run_league
        est = fake_est()
        lin = corr_league(est, np.random.default_rng(3), (10,), 3000)
        det = run_league(est, np.random.default_rng(3), (10,), 3000)
        self.assertEqual(len(lin), 30 * math.comb(13, 10))
        n_pick_rows = (lin[lin.Is_Pts_Pick | lin.Is_Pwin_Pick]
                       .groupby(["Team_X", "Team_Y"]).size())
        differ = det.set_index(["Team_X", "Team_Y"])["Differ"]
        self.assertTrue(((n_pick_rows.loc[differ.index] == 2) == differ).all())
        dec, lin = all_decision_stats(lin.assign(League=1))
        self.assertEqual(len(dec), 30)
        self.assertTrue((dec["Spearman_All"] > 0.5).all())
        self.assertLess(dec["Approx_MaxAbsErr"].max(), 0.1)        # n = 3000 => MC noise ~0.01


def fake_est(n=100):
    rng = np.random.default_rng(5)
    return pd.DataFrame({"Player": [f"P{i:03d}" for i in range(n)],
                         "Mean_PPG": np.linspace(55, 20, n), "Std_PPG": 10.0,
                         "GP": 30, "Avail": rng.uniform(0.7, 1.0, n),
                         "Games": rng.integers(2, 5, n)})


class TestParallelAndVariants(unittest.TestCase):
    def test_parallel_equals_serial(self):
        from fantasy_experiment.multileague import run_leagues
        est = fake_est()
        a = run_leagues(est, np.random.default_rng(1), 2, (10,), 400)
        b = run_leagues(est, np.random.default_rng(1), 2, (10,), 400, workers=2)
        pd.testing.assert_frame_equal(a, b)

    def test_variant_defaults_equal_experiment1_and_actuals(self):
        from fantasy_experiment.multileague import run_league
        from fantasy_experiment.variants import scale_inputs, variant_league
        est = fake_est()
        base = run_league(est, np.random.default_rng(4), (5,), 500)
        actual = {p: 100.0 for p in est["Player"]}
        v = variant_league(est, est, np.random.default_rng(4), (5,), 500, actual=actual)
        pd.testing.assert_frame_equal(base, v[base.columns])
        self.assertTrue((v["Actual_Pts"] == 500.0).all())          # 5 starters x 100
        self.assertTrue((v["Actual_Win_Pts"] == 0.5).all())        # every real total ties
        self.assertTrue((v["Pred_Q05_Pts"] <= v["Pred_Mean_Pts"]).all())
        s = scale_inputs(est, 1.5, 2.0)
        self.assertTrue((s["Avail"] <= 1.0).all())
        np.testing.assert_allclose(s["Std_PPG"], 15.0)


if __name__ == "__main__":
    unittest.main()


class TestTeamShock(unittest.TestCase):
    def test_teammate_correlation_and_variance(self):
        from fantasy_experiment.model import simulate_weekly_totals_shock
        players = pd.DataFrame({"Player": ["a", "b", "c"], "TEAM_ID": [1, 1, 2],
                                "Mean_PPG": [40.0, 30.0, 35.0], "Std_PPG": [10.0, 8.0, 9.0],
                                "Avail": [1.0, 1.0, 1.0], "Games": [3, 3, 4]})
        n, rho = 200_000, 0.2
        t = simulate_weekly_totals_shock(players, n, np.random.default_rng(0), rho, clip_at_zero=False)
        # weekly totals: Cov(a, b) = games * rho * sd_a * sd_b; c is independent
        self.assertAlmostEqual(np.corrcoef(t["a"], t["b"])[0, 1], rho, delta=0.01)
        self.assertAlmostEqual(np.corrcoef(t["a"], t["c"])[0, 1], 0.0, delta=0.01)
        var_ab = np.var(t["a"] + t["b"])
        theory = 3 * (100 + 64 + 2 * rho * 80)
        self.assertAlmostEqual(var_ab / theory, 1.0, delta=0.02)
        self.assertAlmostEqual(t["a"].mean(), 120.0, delta=0.2)

    def test_rejects_teammates_with_different_games(self):
        from fantasy_experiment.model import simulate_weekly_totals_shock
        players = pd.DataFrame({"Player": ["a", "b"], "TEAM_ID": [1, 1], "Mean_PPG": [1.0, 1.0],
                                "Std_PPG": [1.0, 1.0], "Avail": [1.0, 1.0], "Games": [3, 2]})
        with self.assertRaises(ValueError):
            simulate_weekly_totals_shock(players, 10, np.random.default_rng(0), 0.1)


class TestFastPairs(unittest.TestCase):
    def test_fast_equals_run_all_pairs_with_ties(self):
        from fantasy_experiment.draft import snake_draft
        from fantasy_experiment.fastpairs import fast_all_pairs
        from fantasy_experiment.run_exp1_pairs import run_all_pairs
        est = fake_est()
        est.loc[::7, "Std_PPG"] = 0.0          # deterministic players -> tied totals and tied P(win)
        rng = np.random.default_rng(9)
        rosters = snake_draft(est, rng)[["Team", "Player"]]
        players = est[est["Player"].isin(rosters["Player"])].reset_index(drop=True)
        tot = simulate_weekly_totals(players, 3000, rng)
        tot = {p: np.round(v) for p, v in tot.items()}          # many exact ties
        ev = simulate_weekly_totals(players, 3000, rng)
        for k in (10, 5):
            pd.testing.assert_frame_equal(fast_all_pairs(players, rosters, tot, k, ev),
                                          run_all_pairs(players, rosters, tot, k, ev))


class TestSensitivityBalance(unittest.TestCase):
    def test_balance_table(self):
        import pandas as pd
        from fantasy_experiment.run_sensitivity import balance_table
        d = pd.DataFrame({"Starters": [10, 10, 10, 10], "Holdout_P_win_pts_pick": [0.5, 0.45, 0.9, 0.1]})
        b = balance_table([("SD multiplier", 1.0, d)])
        r = b.iloc[0]
        self.assertEqual(r["Decisions"], 4)
        self.assertAlmostEqual(r["Mean_Abs_Pwin_Minus_Half"], (0 + 0.05 + 0.4 + 0.4) / 4)
        self.assertAlmostEqual(r["Share_Pwin_40_60"], 0.5)
        self.assertAlmostEqual(r["Share_Pwin_Below_20_Or_Above_80"], 0.5)


class TestTeammatePairs(unittest.TestCase):
    def test_counts(self):
        from fantasy_experiment.teammate_pairs import cross_pairs, within_pairs
        team = {"a": 1, "b": 1, "c": 1, "d": 2, "e": 2, "f": 3}
        self.assertEqual(within_pairs(["a", "b", "c", "d", "e", "f"], team), 3 + 1)
        self.assertEqual(within_pairs(["a", "d", "f"], team), 0)
        self.assertEqual(cross_pairs(["a", "b", "d"], ["c", "e", "f"], team), 2 + 1)

    def test_cov_formula_matches_simulation(self):
        import pandas as pd
        from fantasy_experiment.model import simulate_weekly_totals_shock
        from fantasy_experiment.teammate_pairs import _cov, player_var
        players = pd.DataFrame({"Player": ["x", "y", "z"], "TEAM_ID": [1, 1, 2], "Games": [4, 4, 4],
                                "Avail": [0.8, 0.6, 0.9], "Mean_PPG": [40.0, 30.0, 35.0],
                                "Std_PPG": [10.0, 8.0, 9.0]})
        rng = np.random.default_rng(42)
        t = simulate_weekly_totals_shock(players, 400_000, rng, rho=0.3, clip_at_zero=False)
        e = players.set_index("Player").to_dict("index")
        self.assertAlmostEqual(np.cov(t["x"], t["y"])[0, 1] / _cov("x", "y", e, 0.3), 1.0, delta=0.05)
        self.assertEqual(_cov("x", "z", e, 0.3), 0.0)
        self.assertAlmostEqual(t["x"].var() / player_var(e["x"]), 1.0, delta=0.02)


class TestJokicCheck(unittest.TestCase):
    def test_subsets(self):
        import pandas as pd
        from fantasy_experiment.jokic_check import in_either_pick, subset_summary
        d = pd.DataFrame({"Best_Pts": ["A, B", "A, C", "B, C", "C, D"],
                          "Best_Pwin": ["A, B", "B, C", "B, C", "A, D"],
                          "Starters": [2, 2, 2, 2], "League": [1, 1, 2, 2],
                          "Differ": [False, True, False, True], "Holdout_Gain": [0.0, 0.02, 0.0, 0.01],
                          "Holdout_Significant": [False, True, False, False]})
        self.assertEqual(in_either_pick(d, "A").tolist(), [True, True, False, True])
        r = subset_summary(d, np.array([1, 2]), 2, n_boot=200)
        self.assertEqual((r["Decisions"], r["Differ"]), (4, 2))
        self.assertAlmostEqual(r["Gain_When_Differ"], 0.015)
        r = subset_summary(d[~in_either_pick(d, "A")], np.array([1, 2]), 2, n_boot=200)   # league 1 empty
        self.assertEqual((r["Decisions"], r["Differ"]), (1, 0))
        self.assertTrue(np.isnan(r["Gain_When_Differ"]))


class TestVerification(unittest.TestCase):
    def test_number_extraction(self):
        from fantasy_experiment.verify_numbers import numbers
        got = [d for d, *_ in numbers("Picks differ in 9.5% (k = 10, `x_10.csv`) on Jan 12-18, 2026; "
                                      "gain +0.18 (0.14-0.22), T5 wins, last15 SD x 1.5, 1,287 lineups")]
        self.assertEqual(got, ["9.5%", "+0.18", "0.14", "0.22", "1,287"])

    def test_match_tolerance(self):
        import pandas as pd
        from fantasy_experiment import verify_numbers as vn
        vn._cache["__t.csv"] = None
        arr = np.array(sorted([0.0953, 9.53, 0.0953, 9.53]))
        vn._cache["__t.csv"] = (arr, np.array(["a", "100x a", "abs a", "100|x| a"], dtype=object), 1)
        orig = vn.OUT
        try:
            self.assertIsNotNone(vn.match(9.5, 1, ["__t.csv"]))      # 9.53 -> 9.5
            self.assertIsNone(vn.match(9.6, 1, ["__t.csv"]))
            self.assertIsNotNone(vn.match(0.095, 3, ["__t.csv"]))
        finally:
            vn.OUT = orig
            del vn._cache["__t.csv"]

    def test_repro_compare(self):
        import pandas as pd
        from fantasy_experiment.repro_check import compare
        a = pd.DataFrame({"x": [1.0, 2.0], "y": ["p", "q"], "Tag": ["t1", "t1"]})
        b = a.copy()
        b["Tag"] = "t2"
        self.assertTrue(compare(a, b, "same", drop=("Tag",))["Exact_Match"])
        b.loc[1, "x"] = 2.0000001
        r = compare(a, b, "diff", drop=("Tag",))
        self.assertFalse(r["Exact_Match"])
        self.assertEqual(r["Mismatched_Cells"], 1)
