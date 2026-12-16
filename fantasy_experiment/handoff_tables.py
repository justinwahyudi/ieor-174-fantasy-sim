"""Fill the tables in final_report_drafts/HANDOFF.md from the CSVs, so no table is typed by hand.

Run:  python -m fantasy_experiment.handoff_tables
Replaces the text between <!-- BEGIN name --> and <!-- END name --> markers
for name in HEADLINE, H1, H2, H3, H4.
"""
import re

import pandas as pd

from . import config

O = config.OUTPUT_DIR
DOC = O.parent / "final_report_drafts" / "HANDOFF.md"


def _r(name):
    return pd.read_csv(O / name)


def pc(v, d=1):
    return f"{100 * v:.{d}f}%"


def pp(v):
    return f"{100 * v:.2f}"


def ci_pc(lo, hi):
    return f"({100 * lo:.1f}-{100 * hi:.1f}%)"


def ci_pp(lo, hi):
    return f"({100 * lo:.2f}-{100 * hi:.2f})"


def row(*cells):
    return "| " + " | ".join(str(c) for c in cells) + " |"


def headline():
    e = _r("exp1_leagues_summary.csv").set_index("Starters")
    cs = _r("corr_summary.csv").set_index(["Starters", "Statistic"])
    cb = _r("corr_by_balance.csv").set_index(["Starters", "Bin"])
    na = _r("corr_normal_approx.csv").set_index("Starters")
    pdif = _r("corr_picks_differ.csv").query("Side == 'all'").set_index("Starters")
    dr = _r("ns_drift_summary.csv").set_index("Players").loc["drafted"]
    ch = _r("ns_estimator_changes_pick.csv").set_index(["Estimator", "Starters"])
    br = _r("ns_backtest_brier.csv").query("Pick == 'points pick'").set_index(["Estimator", "Starters"])
    bt = _r("ns_backtest_totals.csv")
    ss = _r("sens_summary.csv").set_index(["Factor", "Value", "Starters"])
    cv = _r("convergence_real_summary.csv").iloc[0]
    sd = lambda k: ss.loc[("SD multiplier", 1.5, k)]
    av = lambda k: ss.loc[("Availability multiplier", 0.8, k)]
    rho = lambda k: ss.loc[("Teammate correlation rho", 0.2, k)]
    base = lambda k: ss.loc[("SD multiplier", 1.0, k)]
    rows = [
        ("Picks differ (win prob. vs expected points), 10 starters",
         f"{pc(e.loc[10, 'Share_Differ'])} of decisions (95% CI {ci_pc(e.loc[10, 'Share_Differ_CI_low'], e.loc[10, 'Share_Differ_CI_high'])[1:-1]})",
         "exp1_leagues_summary.csv"),
        ("Picks differ, 5 starters",
         f"{pc(e.loc[5, 'Share_Differ'])} {ci_pc(e.loc[5, 'Share_Differ_CI_low'], e.loc[5, 'Share_Differ_CI_high'])}",
         "exp1_leagues_summary.csv"),
        ("Held-out gain when the picks differ, 10 starters",
         f"+{pp(e.loc[10, 'Gain_When_Differ'])} pct. pts {ci_pp(e.loc[10, 'Gain_When_Differ_CI_low'], e.loc[10, 'Gain_When_Differ_CI_high'])}",
         "exp1_leagues_summary.csv"),
        ("Held-out gain when the picks differ, 5 starters",
         f"+{pp(e.loc[5, 'Gain_When_Differ'])} pct. pts {ci_pp(e.loc[5, 'Gain_When_Differ_CI_low'], e.loc[5, 'Gain_When_Differ_CI_high'])}",
         "exp1_leagues_summary.csv"),
        ("Rank correlation (Spearman) of expected points and P(win), all lineups",
         f"{cs.loc[(10, 'Spearman_All'), 'Mean']:.3f} (10 starters), {cs.loc[(5, 'Spearman_All'), 'Mean']:.3f} (5)",
         "corr_summary.csv"),
        ("Kendall's tau among the top 20 lineups by expected points",
         f"{cs.loc[(10, 'Kendall_Top_sel'), 'Mean']:.3f} (10), {cs.loc[(5, 'Kendall_Top_sel'), 'Mean']:.3f} (5)",
         "corr_summary.csv"),
        ("Top-20 Kendall for clear underdogs (points-pick P(win) 0-0.2)",
         f"{cb.loc[(10, '0.0-0.2'), 'Kendall_Top_sel']:.3f} (10), {cb.loc[(5, '0.0-0.2'), 'Kendall_Top_sel']:.3f} (5)",
         "corr_by_balance.csv"),
        ("Normal approximation Phi((mu_L - mu_O)/sqrt(sigma_L^2 + sigma_O^2)): mean abs. error of P(win)",
         f"{na.loc[10, 'Mean_Abs_Err']:.4f} (10), {na.loc[5, 'Mean_Abs_Err']:.4f} (5)", "corr_normal_approx.csv"),
        ("Its best lineup = the simulated win-prob. pick",
         f"{na.loc[10, 'Decisions_Approx_Argmax_Equals_Pwin_Pick']:,} and "
         f"{na.loc[5, 'Decisions_Approx_Argmax_Equals_Pwin_Pick']:,} of {na.loc[10, 'Decisions']:,} decisions",
         "corr_normal_approx.csv"),
        ("Expected points given up by the win-prob. pick when picks differ",
         f"{pdif.loc[10, 'Mu_Given_Up']:.2f} (10), {pdif.loc[5, 'Mu_Given_Up']:.2f} (5) per week",
         "corr_picks_differ.csv"),
        ("Win-prob. pick moves SD in the direction theory predicts",
         f"{pc(pdif.loc[10, 'Sign_As_Theory'])} (10), {pc(pdif.loc[5, 'Sign_As_Theory'])} (5) of differing decisions",
         "corr_picks_differ.csv"),
        ("Drift test, first vs second half (97 drafted players)",
         f"{int(dr.N_p_lt_05)} players ({pc(dr.Share_p_lt_05)}) at p < 0.05; {int(dr.N_BH_lt_05)} after BH correction",
         "ns_drift_summary.csv"),
        ("Points pick changes when the estimator changes (10 starters)",
         f"{pc(ch.loc[('last15', 10), 'Share_Pts_Changed'])} (last 15 games), {pc(ch.loc[('ewma10', 10), 'Share_Pts_Changed'])} (EWMA)",
         "ns_estimator_changes_pick.csv"),
        ("Same, 5 starters",
         f"{pc(ch.loc[('last15', 5), 'Share_Pts_Changed'])} (last 15), {pc(ch.loc[('ewma10', 5), 'Share_Pts_Changed'])} (EWMA)",
         "ns_estimator_changes_pick.csv"),
        ("Backtest Jan 19-25, Brier score, 10 starters (coin flip 0.25)",
         f"{br.loc[('season', 10), 'Brier']:.3f} season, {br.loc[('last15', 10), 'Brier']:.3f} last 15, "
         f"{br.loc[('ewma10', 10), 'Brier']:.3f} EWMA", "ns_backtest_brier.csv"),
        ("Backtest 90% interval coverage of real lineup totals",
         f"{100 * bt.Coverage_90.min():.1f}-{100 * bt.Coverage_90.max():.1f}%", "ns_backtest_totals.csv"),
        ("SD x 1.5: picks differ, 10 starters",
         f"{pc(sd(10).Share_Differ)} (vs {pc(base(10).Share_Differ)} baseline)", "sens_summary.csv"),
        ("Availability x 0.8: picks differ", f"{pc(av(10).Share_Differ)} (10), {pc(av(5).Share_Differ)} (5)",
         "sens_summary.csv"),
        ("Teammate correlation rho = 0.2: picks differ, 10 starters",
         f"{pc(rho(10).Share_Differ)} (vs {pc(base(10).Share_Differ)} baseline)", "sens_summary.csv"),
        ("Convergence: slope of CI half-width vs n (log-log), real data", f"{cv.Slope_P:.3f} (theory -0.5)",
         "convergence_real_summary.csv"),
        ("Common random numbers: variance reduction for a lineup difference (one matchup, T5 vs T4)",
         f"{cv.Variance_Ratio_Median_n_ge_10000:.2f}x", "convergence_real_summary.csv"),
    ]
    out = [row("Finding", "Number", "Source CSV"), "|---|---|---|"]
    out += [row(a, b, f"`{c}`") for a, b, c in rows]
    return out


def h1():
    b = _r("exp1_balance.csv")
    lab = {"0.0-0.2": "0.0-0.2 (clear underdog)", "0.4-0.6": "0.4-0.6 (even)", "0.8-1.0": "0.8-1.0 (clear favourite)"}
    out = [row("Balance", "Picks differ, 10 starters (95% CI)", "Picks differ, 5 starters (95% CI)"), "|---|---|---|"]
    for bn in dict.fromkeys(b.Bin):
        r10, r5 = (b[(b.Bin == bn) & (b.Starters == k)].iloc[0] for k in (10, 5))
        out.append(row(lab.get(bn, bn), *(f"{pc(r.Share_Differ)} {ci_pc(r.Share_Differ_CI_low, r.Share_Differ_CI_high)}"
                                          for r in (r10, r5))))
    return out


def h2():
    r, c = _r("ns_recency_exp1.csv"), _r("ns_estimator_changes_pick.csv")
    nm = {"season": "Full season (baseline)", "last15": "Last 15 games", "ewma10": "EWMA, half-life 10 games"}
    out = [row("Estimator of player inputs", "Starters", "Picks differ (win prob. vs points)",
               "Gain when they differ, pct. pts (95% CI)", "Points pick changes vs season estimator"),
           "|---|---|---|---|---|"]
    for k in (10, 5):
        for e in ("season", "last15", "ewma10"):
            x = r[(r.Estimator == e) & (r.Starters == k)].iloc[0]
            chg = "n/a" if e == "season" else pc(c[(c.Estimator == e) & (c.Starters == k)].Share_Pts_Changed.iloc[0])
            out.append(row(nm[e], k, pc(x.Share_Differ),
                           f"+{pp(x.Gain_When_Differ)} {ci_pp(x.Gain_When_Differ_CI_low, x.Gain_When_Differ_CI_high)}",
                           chg))
    return out


def h3():
    br = _r("ns_backtest_brier.csv").query("Pick == 'points pick'")
    t, p = _r("ns_backtest_totals.csv"), _r("ns_backtest_players.csv")
    nm = {"season": "Full season", "last15": "Last 15 games", "ewma10": "EWMA"}
    out = [row("Estimator", "Brier, 10 starters", "Brier, 5 starters", "Lineup bias (pred. - actual), 10 starters",
               "90% coverage, lineups, 10 / 5 starters", "Player 90% coverage", "SD of player z-scores (target 1.0)"),
           "|---|---|---|---|---|---|---|"]
    for e in ("season", "last15", "ewma10"):
        b = lambda k: br[(br.Estimator == e) & (br.Starters == k)].Brier.iloc[0]
        tt = lambda k: t[(t.Estimator == e) & (t.Starters == k)].iloc[0]
        pr = p[p.Estimator == e].iloc[0]
        out.append(row(nm[e], f"{b(10):.3f}", f"{b(5):.3f}", f"{tt(10).Bias_Pred_Minus_Actual:+.1f}",
                       f"{pc(tt(10).Coverage_90)} / {pc(tt(5).Coverage_90)}", pc(pr.Coverage_90), f"{pr.SD_of_Z:.2f}"))
    return out


def h4():
    s = _r("sens_summary.csv")
    out = [row("Setting", "Picks differ, 10 starters", "Gain when differ, 10 (pct. pts)", "Picks differ, 5 starters",
               "Gain when differ, 5 (pct. pts)"), "|---|---|---|---|---|"]
    names = [("SD multiplier", 1.0, "Baseline"), ("SD multiplier", 0.75, "SD x 0.75"), ("SD multiplier", 1.25, "SD x 1.25"),
             ("SD multiplier", 1.5, "SD x 1.5"), ("Availability multiplier", 0.9, "Availability x 0.9"),
             ("Availability multiplier", 0.8, "Availability x 0.8"), ("Teammate correlation rho", 0.1, "Teammate rho = 0.1"),
             ("Teammate correlation rho", 0.2, "Teammate rho = 0.2")]
    for f, v, lab in names:
        g = lambda k: s[(s.Factor == f) & (s.Value == v) & (s.Starters == k)].iloc[0]
        out.append(row(lab, pc(g(10).Share_Differ), pp(g(10).Gain_When_Differ), pc(g(5).Share_Differ),
                       pp(g(5).Gain_When_Differ)))
    return out


def main():
    text = DOC.read_text()
    for name, fn in (("HEADLINE", headline), ("H1", h1), ("H2", h2), ("H3", h3), ("H4", h4)):
        pat = re.compile(rf"(<!-- BEGIN {name} -->\n).*?(\n<!-- END {name} -->)", re.S)
        if not pat.search(text):
            raise SystemExit(f"marker {name} missing in {DOC}")
        text = pat.sub(lambda m: m.group(1) + "\n".join(fn()) + m.group(2), text)
    DOC.write_text(text)
    print(f"Filled tables in {DOC.relative_to(O.parent)}")


if __name__ == "__main__":
    main()
