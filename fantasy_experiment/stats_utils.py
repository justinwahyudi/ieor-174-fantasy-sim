"""Small statistics helpers in numpy only (no scipy, per project convention).

- spearman, kendall_tau_b: rank correlations (ties handled).
- t_sf_two_sided, welch_t_test: Welch two-sample t-test with an exact t CDF
  (regularized incomplete beta by continued fraction).
- bh_adjust: Benjamini-Hochberg adjusted p-values.
- norm_cdf, norm_ppf: vectorized standard normal CDF and inverse CDF.
- ols_r2: R^2 of a least-squares fit with an intercept.
- cluster_bootstrap: percentile CI for a ratio of sums, resampling whole clusters.
"""
import math
from statistics import NormalDist

import numpy as np
import pandas as pd

_ND = NormalDist()
_erf = np.vectorize(math.erf, otypes=[float])
_ppf = np.vectorize(_ND.inv_cdf, otypes=[float])


def norm_cdf(z):
    return 0.5 * (1.0 + _erf(np.asarray(z, dtype=float) / math.sqrt(2.0)))


def norm_ppf(p):
    return _ppf(np.asarray(p, dtype=float))


def rankdata(x):
    """Average ranks (1-based), ties get the mean of their ranks."""
    return pd.Series(np.asarray(x, dtype=float)).rank(method="average").to_numpy()


def spearman(x, y):
    """Spearman rank correlation; NaN if either variable is constant."""
    rx, ry = rankdata(x), rankdata(y)
    if rx.std() == 0 or ry.std() == 0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def kendall_tau_b(x, y):
    """Kendall's tau-b (tie-corrected); O(n^2) memory, fine for n <= a few thousand."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    n = len(x)
    iu = np.triu_indices(n, k=1)
    dx = np.sign(x[:, None] - x[None, :])[iu]
    dy = np.sign(y[:, None] - y[None, :])[iu]
    s = float((dx * dy).sum())
    n0 = n * (n - 1) / 2
    n1 = n0 - float((dx == 0).sum())       # pairs not tied in x
    n2 = n0 - float((dy == 0).sum())
    if n1 == 0 or n2 == 0:
        return float("nan")
    return s / math.sqrt(n1 * n2)


def _betacf(a, b, x, max_iter=300, eps=1e-14):
    """Continued fraction for the incomplete beta (Numerical Recipes, Lentz)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betainc_reg(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_sf_two_sided(t, df):
    """P(|T| >= |t|) for Student's t with df degrees of freedom (df may be non-integer)."""
    t = abs(float(t))
    return betainc_reg(df / 2.0, 0.5, df / (df + t * t))


def welch_t_test(a, b):
    """Welch two-sample t-test. Returns (t, df, two-sided p, mean(b) - mean(a))."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    na, nb = len(a), len(b)
    va, vb = a.var(ddof=1) / na, b.var(ddof=1) / nb
    se2 = va + vb
    diff = float(b.mean() - a.mean())
    if se2 == 0:
        return float("nan"), float("nan"), float("nan"), diff
    t = diff / math.sqrt(se2)
    df = se2 ** 2 / (va ** 2 / (na - 1) + vb ** 2 / (nb - 1))
    return float(t), float(df), t_sf_two_sided(t, df), diff


def bh_adjust(p):
    """Benjamini-Hochberg adjusted p-values (same order as input)."""
    p = np.asarray(p, dtype=float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order] * n / np.arange(1, n + 1)
    adj = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(adj, 1.0)
    return out


def ols_r2(y, X):
    """R^2 of y on the columns of X plus an intercept; also returns coefficients."""
    y = np.asarray(y, dtype=float)
    A = np.column_stack([np.ones(len(y)), np.asarray(X, dtype=float)])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    resid = y - A @ coef
    sst = float(((y - y.mean()) ** 2).sum())
    sse = float((resid ** 2).sum())
    return (1.0 - sse / sst if sst > 0 else float("nan")), coef, sse


def cluster_bootstrap(df, cluster, num, den=None, rng=None, n_boot=10_000):
    """Point estimate and 95% percentile CI of sum(num) / sum(den), resampling clusters.

    df: rows (e.g. decisions); cluster: column naming the cluster (e.g. League);
    num: numerator column; den: denominator column (None = count rows, i.e. a mean).
    """
    d = df.assign(_one=1.0)
    den = den or "_one"
    g = d.groupby(cluster)[[num, den]].sum()
    N, D = g[num].to_numpy(dtype=float), g[den].to_numpy(dtype=float)
    point = N.sum() / D.sum() if D.sum() else float("nan")
    idx = rng.integers(0, len(g), size=(n_boot, len(g)))
    with np.errstate(invalid="ignore", divide="ignore"):
        b = N[idx].sum(1) / D[idx].sum(1)
    b = b[np.isfinite(b)]
    lo, hi = np.percentile(b, [2.5, 97.5]) if len(b) else (float("nan"), float("nan"))
    return float(point), float(lo), float(hi)
