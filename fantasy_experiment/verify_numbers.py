"""Audit every number in final_report_drafts/*.md against the CSV cited next to it.

Run:  python -m fantasy_experiment.verify_numbers
Writes the audit table (one row per number) into final_report_drafts/verification_report.md
between its AUDIT markers, and outputs/verification_numbers.csv; prints a summary.

How a number is checked
1. Each draft is split into blocks: a paragraph, a list item or a table row.
2. The block's sources are the CSVs it cites itself. A table row uses the
   CSVs cited in the table's caption or "Source:" line. Otherwise the block
   uses the nearest earlier citation in the same section. (Citations: any
   `name.csv`, with outputs/ globs such as ns_backtest_*.csv and {a,b}
   alternatives expanded.)
3. Numbers are extracted after removing things that are not results:
   code spans and file names, dates, identifiers such as T5, k=10, last15 or
   Table S1, exponents (Phi^-1), and "95% CI" / "90% interval" labels.
4. A number shown with p decimals PASSES if some numeric cell v of a source
   CSV satisfies |x - d| <= 0.5 * 10^-p for x in {v, |v|, 100 v, 100 |v|}
   (percent and percentage-point displays, and signs written in words such
   as "gives up 1.30"). The row records the matching column.
5. Values that are computed from CSV cells, not read from one, are listed in
   DERIVED with their formula and recomputed (status PASS-DERIVED).
6. Otherwise, if the value is a design parameter or a theory constant (DESIGN
   set: k, n, seeds, multipliers, bin edges, coin-flip Brier 0.25, ...), the
   status is DESIGN. Anything else is FAIL, or NO-SOURCE when the block has
   no citation (the report then names any summary CSV that contains it).
Limitation: a match means the value occurs in the cited file, not that it
comes from the intended row. Large detail files make chance matches more
likely, so rows that only match in a file with more than 20,000 numeric
cells are flagged WEAK in the Note column.
"""
import glob
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DRAFTS = ROOT / "final_report_drafts"
OUT = ROOT / "outputs"
SKIP_DRAFTS = {"verification_report.md", "verification_numbers.md"}
BIG = 20_000

DESIGN = {0, 1, 2, 3, 4, 5, 6, 10, 13, 15, 20, 30, 42, 43, 50, 60, 97, 200_000, 50_000, 10_000, 1_000_000, 1_500,
          3_000, 286, 1_287, 0.75, 1.25, 1.5, 0.9, 0.8, 0.1, 0.2, 0.4, 0.6, 1.0, 0.5, 0.25, 0.001, 0.999, 0.05,
          95, 90, 100, 45, 78, 25, 12, 18, 19, 9, 11}

MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?"
STRIP = [
    r"`[^`]*`",                                   # code spans and file names
    r"\]\([^)]*\)",                               # link / image targets
    r"!\[[^\]]*\]",                               # image alt text
    r"\b[\w./-]+\.(?:csv|png|py|md|gz|sh)\b",     # bare file names
    MONTHS + r" \d{1,2}(?:\s*-\s*\d{1,2})?(?:,? \d{4})?",   # dates
    r"\b20\d\d(?:-\d\d)?\b",                       # years and seasons (2025-26)
    r"\b(?:k|n|rho|p|alpha)\s*(?:=|<|>|<=|>=)\s*[\d.,]+",   # parameters
    r"\b[A-Za-z_]+\d+[A-Za-z_0-9]*\b",            # identifiers: T5, S1, last15, ewma10, p10, C2
    r"\^-?\d+",                                   # exponents
    r"\b(?:95|90|99)(?:th)?%?\s+(?:CI|CIs|confidence|interval|intervals|percentile|bootstrap|prediction|coverage)",
    r"\b(?:Table|Figure|Slide|Task|Stage|Experiment|Section|task|stage|experiment|section)\s+\d+[a-z]?",
    r"^\s*#+\s*\d+[.)]?",                         # numbered headings
    r"^\s*\d+[.)]\s",                             # numbered list markers
    r"\bhalf-life\s+\d+",
    r"\blast\s+\d+\s+games",
    r"\bx ?\d+(?:\.\d+)?(?![\d,])",               # multipliers "x 1.5", "x0.8" (not "x 1,287")
    r"\b\d+\s*x\s*\d+",                           # "50 x 30"
]
NUM = re.compile(r"(?<![\w.])([+\-−]?)(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(%?)")
CITE = re.compile(r"([\w*{},\-]+\.csv)")


# Values recomputed from CSVs (draft file, displayed text) -> (csv, function, formula description).
def _col(csv, query, col):
    return lambda: float(pd.read_csv(OUT / csv).query(query)[col].iloc[0])


DERIVED = {}


def derived(file, text, csv, fn, formula):
    DERIVED[(file, text)] = (csv, fn, formula)


def _csv(name):
    return pd.read_csv(OUT / name)


derived("discussion.md", "7", "exp1_pairs.csv", lambda: _csv("exp1_pairs.csv")["Differ"].sum(),
        "count of Differ == True (7 of 30)")
for f in ("limitations_rewrite.md", "results_nonstationarity.md", "results_sensitivity.md", "slides_outline.md"):
    derived(f, "97", "leagues_player_counts.csv", lambda: len(_csv("leagues_player_counts.csv")),
            "distinct drafted players = rows of leagues_player_counts.csv")
_ex = lambda col: lambda: _csv("corr_decisions.csv").query(
    "League == 39 and Team_X == 'T5' and Team_Y == 'T1' and Starters == 10")[col].iloc[0]
derived("results_correlation.md", "99.4", "corr_decisions.csv", _ex("Sigma_Pwin_Pick"),
        "Sigma_Pwin_Pick, league 39, T5 vs T1, k=10")
derived("results_correlation.md", "92.2", "corr_decisions.csv", _ex("Sigma_Pts_Pick"),
        "Sigma_Pts_Pick, league 39, T5 vs T1, k=10")
derived("results_nonstationarity.md", "27", "ns_jokic_check.csv",
        lambda: 250 - _csv("ns_jokic_check.csv").query("Estimator == 'last15' and Subset == 'jokic_only' and "
                                                       "Starters == 5")["Decisions"].iloc[0],
        "250 decisions of Jokić's team - 223 with him in a pick")
_x10 = lambda: _csv("exp1_leagues_detail.csv").query("Starters == 10 and Differ")
derived("discussion.md", "0.19", "exp1_leagues_detail.csv", lambda: 100 * _x10()["Diff"].mean(),
        "100 x mean in-sample Diff, differing decisions, 10 starters")
derived("discussion.md", "0.18", "exp1_leagues_detail.csv", lambda: 100 * _x10()["Holdout_Gain"].mean(),
        "100 x mean Holdout_Gain, differing decisions, 10 starters")
_s0 = lambda k, m: _sens().query(f"Factor == 'Availability multiplier' and Starters == {k} and Value == {m}")[
    "Share_Differ"].iloc[0]
for f in ("results_sensitivity.md", "slides_outline.md"):
    derived(f, "40", "sens_summary.csv", lambda: 100 * (1 - _s0(10, 0.8) / _s0(10, 1.0)),
            "100 (1 - Share_Differ(avail 0.8) / Share_Differ(avail 1.0)), 10 starters")
    derived(f, "58%", "sens_summary.csv", lambda: 100 * (1 - _s0(5, 0.8) / _s0(5, 1.0)),
            "100 (1 - Share_Differ(avail 0.8) / Share_Differ(avail 1.0)), 5 starters")
derived("results_nonstationarity.md", "3.7", "(theory)", lambda: 11 * math.sqrt(2 / 18),
        "SE of a half-vs-half change = SD 11 x sqrt(2/18)")
derived("slides_outline.md", "88%", "ns_estimator_changes_pick.csv",
        lambda: 100 * _csv("ns_estimator_changes_pick.csv")["Share_Pts_Changed"].max(), "max Share_Pts_Changed")
derived("discussion.md", "260", "(arithmetic)", lambda: 20 * 13, "20 free agents x 13 drops")
for f in ("discussion.md", "results_correlation.md"):
    derived(f, "1,266", "exp1_leagues_detail.csv",
            lambda: _csv("exp1_leagues_detail.csv").query("Starters == 10")["Opp_Mean"].mean(),
            "mean of Opp_Mean, 10 starters")
derived("limitations_rewrite.md", "60", "leagues_player_counts.csv",
        lambda: (_csv("leagues_player_counts.csv")["Leagues"] == 50).sum(), "players with Leagues == 50")
derived("results_correlation.md", "2,359,500", "corr_normal_approx.csv",
        lambda: _csv("corr_normal_approx.csv")["Lineups"].sum(), "sum of Lineups over k")
derived("slides_outline.md", "2.36", "corr_normal_approx.csv",
        lambda: _csv("corr_normal_approx.csv")["Lineups"].sum() / 1e6, "sum of Lineups / 1e6 (millions)")
derived("results_correlation.md", "7%", "corr_summary.csv",
        lambda: 100 * (1 - _csv("corr_summary.csv").query("Starters == 5 and Statistic == 'Kendall_Top_sel'")
                       ["Mean"].iloc[0]) / 2, "100 (1 - Kendall_Top_sel mean, k=5) / 2 = discordant share")
derived("results_correlation.md", "0.0011", "(theory)", lambda: math.sqrt(0.25 / 200_000),
        "max MC standard error sqrt(0.25 / n), n = 200,000")
_sens = lambda: _csv("sens_summary.csv")
derived("results_sensitivity.md", "88", "sens_summary.csv", lambda: 100 * (1 - _sens()["Share_Differ"].max()),
        "100 (1 - max Share_Differ)")
derived("results_sensitivity.md", "96%", "sens_summary.csv", lambda: 100 * (1 - _sens()["Share_Differ"].min()),
        "100 (1 - min Share_Differ)")
derived("results_sensitivity.md", "20%", "sens_summary.csv",
        lambda: 100 * (1 - _sens().query("Factor == 'Availability multiplier'")["Value"].min()),
        "100 (1 - smallest availability multiplier)")
derived("results_sensitivity.md", "82%", "teammate_pairs.csv",
        lambda: 100 * (1 - _csv("teammate_pairs.csv").query("Role == 'points pick' and Starters == 10")
                       ["Share_0"].iloc[0]), "100 (1 - Share_0), points pick, 10 starters")
derived("HANDOFF.md", "82%", "teammate_pairs.csv",
        lambda: 100 * (1 - _csv("teammate_pairs.csv").query("Role == 'points pick' and Starters == 10")
                       ["Share_0"].iloc[0]), "100 (1 - Share_0), points pick, 10 starters")
derived("limitations_rewrite.md", "82%", "teammate_pairs.csv",
        lambda: 100 * (1 - _csv("teammate_pairs.csv").query("Role == 'points pick' and Starters == 10")
                       ["Share_0"].iloc[0]), "100 (1 - Share_0), points pick, 10 starters")
derived("results_nonstationarity.md", "15%", "ns_jokic_check.csv",
        lambda: 100 * _csv("ns_jokic_check.csv").query("Estimator == 'last15' and Subset == 'jokic_only' and "
                                                       "Starters == 5")["Decisions"].iloc[0] / 1500,
        "Jokić decisions / 1,500 (last15, k=5)")


# ---------------------------------------------------------------- parsing

def blocks_of(path):
    """Yield dicts: kind (para/item/row/heading), text, line, section index."""
    lines = path.read_text().splitlines()
    out, buf, kind, start, section = [], [], None, 0, 0

    def flush():
        nonlocal buf, kind
        if buf:
            out.append({"kind": kind, "text": "\n".join(buf), "line": start, "section": section})
        buf, kind = [], None

    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        if not s:
            flush()
            continue
        if s.startswith("#"):
            flush()
            section += 1
            out.append({"kind": "heading", "text": s, "line": i, "section": section})
            continue
        if s.startswith("|"):
            flush()
            if not re.match(r"^\|[\s\-|:]+\|$", s):
                out.append({"kind": "row", "text": s, "line": i, "section": section})
            continue
        if re.match(r"^(\s*)([-*]|\d+[.)])\s", ln):
            flush()
            kind, start, buf = "item", i, [ln]
            continue
        if not buf:
            kind, start = "para", i
        buf.append(ln)
    flush()
    return out


def expand(name):
    name = name.strip("`(),")
    m = re.search(r"\{([^}]*)\}", name)
    if m:
        res = []
        for alt in m.group(1).split(","):
            res += expand(name[:m.start()] + alt + name[m.end():])
        return res
    if "*" in name:
        return sorted(Path(p).name for p in glob.glob(str(OUT / name)))
    return [name]


def cites(text):
    res = []
    for c in CITE.findall(text):
        for f in expand(c.split("/")[-1]):
            if f not in res:
                res.append(f)
    return res


def resolve_sources(blocks):
    """Attach the list of source CSVs to every block."""
    for b in blocks:
        b["own"] = cites(b["text"])
    for i, b in enumerate(blocks):
        if b["own"]:
            b["src"], b["how"] = b["own"], "cited in block"
            continue
        if b["kind"] == "row":
            j = i
            while j >= 0 and blocks[j]["kind"] == "row":
                j -= 1
            k = i
            while k < len(blocks) and blocks[k]["kind"] == "row":
                k += 1
            cap = []
            below = blocks[k] if k < len(blocks) else None
            if below and below["own"] and below["text"].lstrip("*_ (").lower().startswith("source"):
                cap = below["own"]                            # "Source:" line under the table wins
            for jj in range(j, max(j - 3, -1), -1):          # else caption: up to 3 blocks above the table
                if cap or blocks[jj]["kind"] == "heading":
                    break
                if blocks[jj]["own"]:
                    cap = blocks[jj]["own"]
            if cap:
                b["src"], b["how"] = cap, "table caption/source"
                continue
        prev = [x for x in blocks[:i] if x["section"] == b["section"] and x["own"]]
        if prev:
            b["src"], b["how"] = prev[-1]["own"], "nearest earlier citation in section"
            continue
        nxt = blocks[i + 1] if i + 1 < len(blocks) else None
        if nxt and nxt["section"] == b["section"] and nxt["own"] and nxt["text"].lstrip("*_ ").lower().startswith(
                ("source", "(source", "sources")):
            b["src"], b["how"] = nxt["own"], "source line below"
            continue
        b["src"], b["how"] = [], "none"
    return blocks


def clean(text):
    for pat in STRIP:
        text = re.sub(pat, " ", text, flags=re.M)
    return text


def numbers(text):
    t = clean(" ".join(text.split("\n")))
    for m in NUM.finditer(t):
        sign, whole, frac, pct = m.groups()
        before = t[m.start() - 1] if m.start() > 0 else " "
        if sign in "-−" and sign and before.isdigit():
            sign = ""
        disp = f"{sign}{whole}{'.' + frac if frac else ''}{pct}"
        val = float(whole.replace(",", "") + ("." + frac if frac else ""))
        if sign in ("-", "−") and sign:
            val = -val
        yield disp, val, len(frac or ""), bool(pct)


# ---------------------------------------------------------------- matching

_cache = {}


def candidates(csv):
    if csv in _cache:
        return _cache[csv]
    path = OUT / csv
    if not path.exists():
        _cache[csv] = None
        return None
    df = pd.read_csv(path)
    vals, labels = [], []
    for c in df.columns:
        v = pd.to_numeric(df[c], errors="coerce").to_numpy(dtype=float)
        v = v[~np.isnan(v)]
        if not len(v):
            continue
        for tf, name in ((lambda x: x, ""), (np.abs, "abs "), (lambda x: 100 * x, "100x "),
                         (lambda x: 100 * np.abs(x), "100|x| ")):
            w = tf(v)
            vals.append(w)
            labels += [f"{name}{c}"] * len(w)
    allv = np.concatenate(vals) if vals else np.array([])
    order = np.argsort(allv)
    n_cells = int(sum(pd.to_numeric(df[c], errors="coerce").notna().sum() for c in df.columns))
    _cache[csv] = (allv[order], np.array(labels, dtype=object)[order], n_cells)
    return _cache[csv]


def match(val, dec, csvs):
    """First match, trying the smallest cited file first (fewer chance matches)."""
    tol = 0.5 * 10 ** (-dec) + 1e-9
    csvs = sorted(csvs, key=lambda c: (OUT / c).stat().st_size if (OUT / c).exists() else 0)
    for csv in csvs:
        c = candidates(csv)
        if c is None:
            continue
        arr, lab, n_cells = c
        lo, hi = np.searchsorted(arr, val - tol), np.searchsorted(arr, val + tol, side="right")
        if hi > lo:
            best = lo + int(np.argmin(np.abs(arr[lo:hi] - val)))
            return csv, float(arr[best]), str(lab[best]), n_cells > BIG
    return None


def summary_csvs():
    return sorted(p.name for p in OUT.glob("*.csv")
                  if p.stat().st_size < 400_000 and p.name != "verification_numbers.csv")


# ---------------------------------------------------------------- main

def audit():
    rows = []
    for path in sorted(DRAFTS.glob("*.md")):
        if path.name in SKIP_DRAFTS:
            continue
        blocks = resolve_sources(blocks_of(path))
        for b in blocks:
            if b["kind"] == "heading":
                continue
            claim = " ".join(b["text"].split())
            for disp, val, dec, pct in numbers(b["text"]):
                row = {"File": path.name, "Line": b["line"], "Number": disp, "Claim": claim[:160],
                       "Source": ", ".join(b["src"]), "Source_How": b["how"], "CSV_Value": "",
                       "Matched_Column": "", "Status": "", "Note": ""}
                key = (path.name, disp)
                missing = [s for s in b["src"] if not (OUT / s).exists()]
                m = match(val, dec, b["src"]) if b["src"] else None
                if key in DERIVED and not (m and not m[3]):
                    m = None                                  # prefer the explicit formula over a weak match
                if m:
                    csv, v, col, weak = m
                    row.update(CSV_Value=f"{v:.6g}", Matched_Column=f"{csv}: {col}", Status="PASS",
                               Note="WEAK (match in a large file)" if weak else "")
                elif key in DERIVED:
                    csv, fn, formula = DERIVED[key]
                    v = fn()
                    ok = abs(v - abs(val)) <= 0.5 * 10 ** (-dec) + 1e-9
                    row.update(CSV_Value=f"{v:.6g}", Matched_Column=f"{csv}: {formula}",
                               Status="PASS-DERIVED" if ok else "FAIL")
                elif abs(val) in DESIGN and not pct:
                    row.update(Status="DESIGN", Note="design parameter / constant, not a result")
                else:
                    if b["src"]:
                        row["Status"] = "FAIL"
                    else:
                        row["Status"] = "NO-SOURCE"
                    hint = match(val, dec, summary_csvs())
                    if hint:
                        row["Note"] = f"value found in {hint[0]} ({hint[2]} = {hint[1]:.6g})"
                if missing:
                    row["Note"] = (row["Note"] + "; " if row["Note"] else "") + "missing file: " + ", ".join(missing)
                rows.append(row)
    return pd.DataFrame(rows)


def table_md(df):
    """Summary by file and status, then one row per number (markdown lines)."""
    st = sorted(df.Status.unique())
    lines = ["| File | " + " | ".join(st) + " | Total |", "|---" * (len(st) + 2) + "|"]
    piv = df.pivot_table(index="File", columns="Status", values="Number", aggfunc="count", fill_value=0)
    for f, r in piv.iterrows():
        lines.append(f"| {f} | " + " | ".join(str(int(r.get(s, 0))) for s in st) + f" | {int(r.sum())} |")
    tot = df.Status.value_counts()
    lines.append("| **All** | " + " | ".join(str(int(tot.get(s, 0))) for s in st) + f" | {len(df)} |")
    lines += ["", "| File:line | Number | Claim (start of block) | Source CSV | CSV value | "
              "Matched column / formula | Status | Note |", "|---|---|---|---|---|---|---|---|"]
    for r in df.itertuples():
        claim = r.Claim.replace("|", "/")
        lines.append(f"| {r.File}:{r.Line} | {r.Number} | {claim} | {r.Source} | {r.CSV_Value} | "
                     f"{r.Matched_Column} | {r.Status} | {r.Note} |")
    return lines


def write_report(df, path):
    """Fill the audit table between <!-- BEGIN AUDIT --> and <!-- END AUDIT --> in the verification report."""
    text = path.read_text()
    begin, end = "<!-- BEGIN AUDIT -->", "<!-- END AUDIT -->"
    if begin not in text or end not in text:
        raise SystemExit(f"audit markers missing in {path}")
    head, rest = text.split(begin, 1)
    _, tail = rest.split(end, 1)
    path.write_text(head + begin + "\n" + "\n".join(table_md(df)) + "\n" + end + tail)


def main():
    df = audit()
    df.to_csv(OUT / "verification_numbers.csv", index=False)
    write_report(df, DRAFTS / "verification_report.md")
    print(df.pivot_table(index="File", columns="Status", values="Number", aggfunc="count", fill_value=0))
    bad = df[df.Status.isin(["FAIL", "NO-SOURCE"])]
    print(f"\n{len(df)} numbers; {len(bad)} FAIL/NO-SOURCE")
    with pd.option_context("display.width", 250, "display.max_colwidth", 90, "display.max_rows", 500):
        print(bad[["File", "Line", "Number", "Source", "Note", "Claim"]].to_string(index=False))


if __name__ == "__main__":
    main()
