"""Phase II Track B instruments: statistics, meta-analysis, causal inference,
time series, global sensitivity and experiment design.

Stdlib-first (math/statistics/random). numpy/scipy are detected at runtime and
used only where they are strictly more exact (noncentral-t power); every result
states its backend and approximations are labelled as approximations, never
silently substituted. Identification / modelling assumptions are returned in
the output of causal and time-series tools, not buried in documentation.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
import random
import statistics
from collections import defaultdict, deque

from .compute import compile_expr
from . import numerics as _numlib
from . import meta_analysis as _meta
from .errors import ValidationError, ExecutionError
from .registry import EngineSpec

_SSTATS = "unloaded"


def _scipy_stats():
    """Lazy optional backend: importing scipy.stats eagerly cost
    ~0.3 s on every cold start (measured). Loaded on first use only."""
    global _SSTATS
    if _SSTATS == "unloaded":
        try:
            from scipy import stats
            _SSTATS = stats
        except Exception:  # pragma: no cover
            _SSTATS = None
    return _SSTATS

_NORM = statistics.NormalDist()
_MAX_N = 200_000


# ---------------------------------------------------------------- validation
def _num(v, name):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(float(v)):
        raise ValidationError(f"{name} must be a finite number")
    return float(v)


def _arr(v, name, min_len=1):
    if not isinstance(v, list) or len(v) < min_len:
        raise ValidationError(f"{name} must be an array of length >= {min_len}")
    if len(v) > _MAX_N:
        raise ValidationError(f"{name} too large (>{_MAX_N})")
    return [_num(x, f"{name}[{i}]") for i, x in enumerate(v)]


def _matrix(v, name, n_rows=None):
    if not isinstance(v, list) or not v:
        raise ValidationError(f"{name} must be a non-empty array of rows")
    rows = []
    width = None
    for i, row in enumerate(v):
        if isinstance(row, (int, float)) and not isinstance(row, bool):
            row = [row]
        r = _arr(row, f"{name}[{i}]")
        if width is None:
            width = len(r)
        elif len(r) != width:
            raise ValidationError(f"{name} rows must all have the same width")
        rows.append(r)
    if n_rows is not None and len(rows) != n_rows:
        raise ValidationError(f"{name} must have {n_rows} rows, got {len(rows)}")
    return rows


def _alpha(params, default=0.05):
    a = _num(params.get("alpha", default), "alpha")
    if not 0 < a < 1:
        raise ValidationError("alpha must be in (0, 1)")
    return a


def _seed(params):
    return int(params.get("seed", 42))


def _mean(xs):
    return statistics.fmean(xs)


def _var(xs, ddof=1):
    n = len(xs)
    if n - ddof <= 0:
        raise ValidationError("not enough observations for variance")
    m = _mean(xs)
    return sum((x - m) ** 2 for x in xs) / (n - ddof)


def _quantile(sorted_xs, q):
    if not sorted_xs:
        raise ValidationError("quantile of empty data")
    if len(sorted_xs) == 1:
        return sorted_xs[0]
    pos = q * (len(sorted_xs) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_xs) - 1)
    return sorted_xs[lo] + (sorted_xs[hi] - sorted_xs[lo]) * (pos - lo)


def _clean(obj):
    """Replace non-finite floats with None so output stays JSON-serialisable."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    return obj


# ---------------------------------------------------------------- distributions
def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < 1e-300:
        d = 1e-300
    d = 1.0 / d
    h = d
    for m in range(1, 301):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1.0 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1.0 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-14:
            break
    return h


def _betainc(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1 - x) / b


def _t_cdf(t, df):
    x = df / (df + t * t)
    ib = _betainc(df / 2, 0.5, x)
    return 1 - 0.5 * ib if t >= 0 else 0.5 * ib


def _t_sf(t, df):
    return _numlib.t_sf(t, df)


def _log_t_sf(t, df):
    return _numlib.log_t_sf(t, df)


def _log_two_sided_p_from_t(t, df):
    return _numlib.log_two_sided_p_from_t(t, df)


def _t_ppf(p, df):
    if not 0 < p < 1:
        raise ValidationError("p must be in (0,1)")
    lo, hi = -1.0, 1.0
    while _t_cdf(lo, df) > p:
        lo *= 2
    while _t_cdf(hi, df) < p:
        hi *= 2
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _gammainc_reg(a, x):
    """Regularised lower incomplete gamma P(a,x) (series / continued frac)."""
    if x < 0 or a <= 0:
        raise ValidationError("bad gamma arguments")
    if x == 0:
        return 0.0
    gln = math.lgamma(a)
    if x < a + 1:
        ap, total, delta = a, 1.0 / a, 1.0 / a
        for _ in range(1000):
            ap += 1
            delta *= x / ap
            total += delta
            if abs(delta) < abs(total) * 1e-15:
                break
        return total * math.exp(-x + a * math.log(x) - gln)
    tiny = 1e-300
    b, c, d = x + 1 - a, 1 / tiny, 1.0 / max(x + 1 - a, tiny)
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return 1.0 - math.exp(-x + a * math.log(x) - gln) * h


def _chi2_sf(x, df):
    if x <= 0:
        return 1.0
    return _numlib.chi2_sf(x, df)


def _log_chi2_sf(x, df):
    if x <= 0:
        return 0.0
    return _numlib.log_chi2_sf(x, df)


def _z_ppf(p):
    return _NORM.inv_cdf(p)


def _two_sided_p_from_z(z):
    # Survival function in log space; 2*(1-cdf(|z|)) cancels to 0.0 for
    # |z| >~ 8.3 (see sia.numerics / NUMERICAL_STABILITY_REPORT.md).
    return _numlib.two_sided_p_from_z(z)


def _log_two_sided_p_from_z(z):
    return _numlib.log_two_sided_p_from_z(z)


def _nct_cdf(t, df, ncp):
    """Noncentral-t CDF. scipy when available; otherwise numerical integration
    of E[Phi(t*sqrt(V/df)-ncp)] over V~chi2(df) by adaptive Simpson — the same
    definition, evaluated to ~1e-9, not a normal approximation."""
    _sstats = _scipy_stats()
    if _sstats is not None:
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            val = float(_sstats.nct.cdf(t, df, ncp))
        if math.isfinite(val):
            return val
        # fall through to numerical integration of the definition
    log_norm = -(df / 2) * math.log(2) - math.lgamma(df / 2)

    def integrand(v):
        if v <= 0:
            return 0.0
        log_pdf = log_norm + (df / 2 - 1) * math.log(v) - v / 2
        return math.exp(log_pdf) * _NORM.cdf(t * math.sqrt(v / df) - ncp)

    hi = df + 14 * math.sqrt(2 * df) + 40

    def simpson(fa, fm, fb, a, b):
        return (b - a) / 6 * (fa + 4 * fm + fb)

    def adapt(a, b, fa, fm, fb, whole, eps, depth):
        m = 0.5 * (a + b)
        lm, rm = 0.5 * (a + m), 0.5 * (m + b)
        flm, frm = integrand(lm), integrand(rm)
        left = simpson(fa, flm, fm, a, m)
        right = simpson(fm, frm, fb, m, b)
        if depth <= 0 or abs(left + right - whole) < 15 * eps:
            return left + right + (left + right - whole) / 15
        return (adapt(a, m, fa, flm, fm, left, eps / 2, depth - 1)
                + adapt(m, b, fm, frm, fb, right, eps / 2, depth - 1))

    a, b = 0.0, hi
    fa, fm, fb = integrand(a), integrand(0.5 * (a + b)), integrand(b)
    return adapt(a, b, fa, fm, fb, simpson(fa, fm, fb, a, b), 1e-10, 18)


# ---------------------------------------------------------------- linear algebra
def _transpose(M):
    return [list(r) for r in zip(*M)]


def _matmul(A, B):
    Bt = _transpose(B)
    return [[sum(a * b for a, b in zip(row, col)) for col in Bt] for row in A]


def _matvec(A, x):
    return [sum(a * b for a, b in zip(row, x)) for row in A]


def _inverse(M):
    n = len(M)
    aug = [list(M[i]) + [1.0 if j == i else 0.0 for j in range(n)]
           for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(aug[r][c]))
        if abs(aug[p][c]) < 1e-13:
            raise ExecutionError("singular design matrix (collinearity?)",
                                 code="singular")
        aug[c], aug[p] = aug[p], aug[c]
        piv = aug[c][c]
        aug[c] = [v / piv for v in aug[c]]
        for r in range(n):
            if r != c and aug[r][c] != 0:
                f = aug[r][c]
                aug[r] = [v - f * w for v, w in zip(aug[r], aug[c])]
    return [row[n:] for row in aug]


def _ols(X, y, intercept=True, weights=None, ridge=0.0):
    """OLS/WLS/ridge via Householder QR on the (weighted, column-scaled)
    design. Returns dict with beta/se/t/p/residuals.

    QR replaces the normal equations: forming X'X squares the condition
    number, so a covariate with a large mean offset (x ~ 1e9 + i) or a
    tiny scale (x ~ 1e-9 * i) was reported singular although the design
    is perfectly identified. Column scaling makes the singularity test
    scale-free; ridge enters as augmented rows sqrt(ridge_j) * e_j,
    which is exactly the old (X'WX + diag(ridge_j)) system.
    """
    if ridge < 0:
        raise ValidationError("ridge must be >= 0")
    n = len(y)
    D = [[1.0] + list(r) if intercept else list(r) for r in X]
    p = len(D[0])
    if n <= p:
        raise ValidationError(f"need n > p observations (n={n}, p={p})")
    w = weights or [1.0] * n
    if any(wi < 0 for wi in w):
        raise ValidationError("weights must be >= 0")
    ridge_j = [ridge * 1e-9 if (intercept and j == 0) else ridge
               for j in range(p)]
    A = [[math.sqrt(w[i]) * D[i][j] for j in range(p)] for i in range(n)]
    b = [math.sqrt(w[i]) * y[i] for i in range(n)]
    for j in range(p):
        if ridge_j[j] > 0:
            A.append([math.sqrt(ridge_j[j]) if k == j else 0.0
                      for k in range(p)])
            b.append(0.0)
    m = len(A)
    scale = [math.sqrt(sum(A[i][j] ** 2 for i in range(m)))
             for j in range(p)]
    if any(sc == 0 for sc in scale):
        raise ExecutionError("singular design matrix (collinearity?)",
                             code="singular")
    A = [[A[i][j] / scale[j] for j in range(p)] for i in range(m)]
    # Householder QR: A -> R (upper trapezoid), b -> Q^T b in place.
    for j in range(p):
        normx = math.sqrt(sum(A[i][j] ** 2 for i in range(j, m)))
        if normx <= 1e-12:
            raise ExecutionError("singular design matrix (collinearity?)",
                                 code="singular")
        alpha = -math.copysign(normx, A[j][j]) if A[j][j] else -normx
        v = [0.0] * j + [A[j][j] - alpha] + [A[i][j] for i in range(j + 1, m)]
        vnorm = math.sqrt(sum(t * t for t in v))
        if vnorm == 0:
            continue
        v = [t / vnorm for t in v]
        for k in range(j, p):
            dot = sum(v[i] * A[i][k] for i in range(j, m))
            for i in range(j, m):
                A[i][k] -= 2 * v[i] * dot
        dot = sum(v[i] * b[i] for i in range(j, m))
        for i in range(j, m):
            b[i] -= 2 * v[i] * dot
        A[j][j] = alpha
        for i in range(j + 1, m):
            A[i][j] = 0.0
    R = [row[:] for row in A[:p]]
    if any(abs(R[j][j]) <= 1e-12 for j in range(p)):
        raise ExecutionError("singular design matrix (collinearity?)",
                             code="singular")
    # Back-substitution for beta (scaled), and R^-1 for (X'WX)^-1.
    beta_s = [0.0] * p
    for j in range(p - 1, -1, -1):
        beta_s[j] = (b[j] - sum(R[j][k] * beta_s[k]
                                for k in range(j + 1, p))) / R[j][j]
    beta = [beta_s[j] / scale[j] for j in range(p)]
    Rinv = [[0.0] * p for _ in range(p)]
    for col in range(p):
        for j in range(col, -1, -1):
            rhs = (1.0 if j == col else 0.0) - sum(
                R[j][k] * Rinv[k][col] for k in range(j + 1, p))
            Rinv[j][col] = rhs / R[j][j]
    inv = [[sum(Rinv[i][k] * Rinv[j][k] for k in range(p))
            / (scale[i] * scale[j]) for j in range(p)] for i in range(p)]
    fitted = _matvec(D, beta)
    resid = [y[i] - fitted[i] for i in range(n)]
    dof = n - p
    sigma2 = sum(w[i] * resid[i] ** 2 for i in range(n)) / dof
    cov = [[sigma2 * inv[i][j] for j in range(p)] for i in range(p)]
    se = [math.sqrt(max(cov[j][j], 0.0)) for j in range(p)]
    tvals = [beta[j] / se[j] if se[j] > 0 else 0.0 for j in range(p)]
    pvals = [_numlib.two_sided_p_from_t(t, dof) for t in tvals]
    log_pvals = [_log_two_sided_p_from_t(t, dof) for t in tvals]
    ybar = sum(w[i] * y[i] for i in range(n)) / sum(w)
    ss_tot = sum(w[i] * (y[i] - ybar) ** 2 for i in range(n))
    ss_res = sum(w[i] * resid[i] ** 2 for i in range(n))
    return {"beta": beta, "se": se, "t": tvals, "p": pvals, "log_p": log_pvals, "cov": cov,
            "xtx_inv": inv, "fitted": fitted, "residuals": resid,
            "sigma2": sigma2, "dof": dof, "n": n, "p_dim": p,
            "r2": 1 - ss_res / ss_tot if ss_tot > 0 else None,
            "design": D}


def _robust_cov(fit, clusters=None):
    """HC1 (or cluster-robust CR1) covariance for an _ols fit."""
    D, resid, inv = fit["design"], fit["residuals"], fit["xtx_inv"]
    n, p = fit["n"], fit["p_dim"]
    if clusters is None:
        meat = [[sum(resid[i] ** 2 * D[i][a] * D[i][b] for i in range(n))
                 for b in range(p)] for a in range(p)]
        scale = n / max(n - p, 1)
    else:
        groups = defaultdict(list)
        for i, g in enumerate(clusters):
            groups[g].append(i)
        meat = [[0.0] * p for _ in range(p)]
        for idx in groups.values():
            s = [sum(resid[i] * D[i][a] for i in idx) for a in range(p)]
            for a in range(p):
                for b in range(p):
                    meat[a][b] += s[a] * s[b]
        g = len(groups)
        scale = (g / max(g - 1, 1)) * ((n - 1) / max(n - p, 1))
    cov = _matmul(_matmul(inv, meat), inv)
    return [[scale * cov[i][j] for j in range(p)] for i in range(p)]


def _coef_table(fit, names, cov=None, alpha=0.05, use_t=True, df=None):
    cov = cov or fit["cov"]
    df = fit["dof"] if df is None else df
    crit = _t_ppf(1 - alpha / 2, df) if use_t else _z_ppf(1 - alpha / 2)
    rows = []
    for j, name in enumerate(names):
        se = math.sqrt(max(cov[j][j], 0.0))
        if se > 0:
            stat = fit["beta"][j] / se
            p = _numlib.two_sided_p_from_t(stat, df) if use_t \
                else _two_sided_p_from_z(stat)
            log_p = _log_two_sided_p_from_t(stat, df) if use_t \
                else _log_two_sided_p_from_z(stat)
        else:  # perfect fit: nonzero estimate is infinitely significant
            stat = math.inf if fit["beta"][j] != 0 else 0.0
            p = 0.0 if fit["beta"][j] != 0 else 1.0
            # Degenerate perfect fit: the limiting p is 0 / log p -inf,
            # labelled as such rather than a measured tail probability.
            log_p = -math.inf if fit["beta"][j] != 0 else 0.0
        rows.append({"term": name, "estimate": fit["beta"][j], "se": se,
                     "statistic": stat, "p_value": p, "log_p_value": log_p,
                     "ci": [fit["beta"][j] - crit * se,
                            fit["beta"][j] + crit * se]})
    return rows


def _logistic(X, y, ridge=1e-6, max_iter=100):
    """Logistic regression by IRLS on standardised covariates."""
    n = len(y)
    k = len(X[0]) if X and X[0] else 0
    means = [_mean([X[i][j] for i in range(n)]) for j in range(k)]
    sds = []
    for j in range(k):
        sd = math.sqrt(_var([X[i][j] for i in range(n)])) if n > 1 else 1.0
        sds.append(sd if sd > 0 else 1.0)
    Z = [[(X[i][j] - means[j]) / sds[j] for j in range(k)] for i in range(n)]
    D = [[1.0] + r for r in Z]
    p = k + 1
    beta = [0.0] * p
    converged = False
    for _ in range(max_iter):
        eta = _matvec(D, beta)
        mu = [1 / (1 + math.exp(-max(min(e, 35), -35))) for e in eta]
        W = [max(m * (1 - m), 1e-10) for m in mu]
        grad = [sum(D[i][j] * (y[i] - mu[i]) for i in range(n))
                - ridge * beta[j] for j in range(p)]
        H = [[sum(W[i] * D[i][a] * D[i][b] for i in range(n))
              + (ridge if a == b else 0.0) for b in range(p)]
             for a in range(p)]
        step = _matvec(_inverse(H), grad)
        beta = [b + s for b, s in zip(beta, step)]
        if max(abs(s) for s in step) < 1e-10:
            converged = True
            break
    eta = _matvec(D, beta)
    mu = [1 / (1 + math.exp(-max(min(e, 35), -35))) for e in eta]
    W = [max(m * (1 - m), 1e-10) for m in mu]
    H = [[sum(W[i] * D[i][a] * D[i][b] for i in range(n))
          + (ridge if a == b else 0.0) for b in range(p)] for a in range(p)]
    try:
        cov = _inverse(H)
        se = [math.sqrt(max(cov[j][j], 0.0)) for j in range(p)]
    except ExecutionError:
        se = [None] * p
    return {"beta_std": beta, "se_std": se, "prob": mu, "converged": converged,
            "means": means, "sds": sds,
            "note": "coefficients are on standardised covariates"}


def _predict_logistic(model, X):
    out = []
    for row in X:
        eta = model["beta_std"][0] + sum(
            model["beta_std"][j + 1] * (row[j] - model["means"][j])
            / model["sds"][j] for j in range(len(row)))
        out.append(1 / (1 + math.exp(-max(min(eta, 35), -35))))
    return out


# ---------------------------------------------------------------- statistics
def _power_t(d, n1, n2, alpha, alternative, design):
    if design == "two_sample":
        df = n1 + n2 - 2
        ncp = d / math.sqrt(1 / n1 + 1 / n2)
    else:  # one_sample / paired: n1 observations of differences
        df = n1 - 1
        ncp = d * math.sqrt(n1)
    if df < 1:
        raise ValidationError("sample size too small (df < 1)")
    if alternative == "two_sided":
        crit = _t_ppf(1 - alpha / 2, df)
        power = 1 - _nct_cdf(crit, df, ncp) + _nct_cdf(-crit, df, ncp)
        zcrit = _z_ppf(1 - alpha / 2)
    elif alternative in ("greater", "less"):
        crit = _t_ppf(1 - alpha, df)
        sgn = 1 if alternative == "greater" else -1
        power = 1 - _nct_cdf(crit, df, sgn * ncp)
        zcrit = _z_ppf(1 - alpha)
    else:
        raise ValidationError("alternative must be two_sided|greater|less")
    # normal approximation, reported alongside so its error is visible
    if alternative == "two_sided":
        power_norm = (1 - _NORM.cdf(zcrit - abs(ncp))
                      + _NORM.cdf(-zcrit - abs(ncp)))
    else:
        # signed: an effect opposite the alternative has power < alpha,
        # not the mirrored high power abs(ncp) would report
        power_norm = 1 - _NORM.cdf(zcrit - sgn * ncp)
    return power, power_norm, df, ncp, crit


def _effect_d(params):
    if params.get("effect_size") is not None:
        return _num(params["effect_size"], "effect_size")
    if params.get("mean_difference") is not None and params.get("sd"):
        sd = _num(params["sd"], "sd")
        if sd <= 0:
            raise ValidationError("sd must be > 0")
        return _num(params["mean_difference"], "mean_difference") / sd
    raise ValidationError("provide effect_size (Cohen d) or mean_difference + sd")


def power_analysis(params, ctx):
    d = _effect_d(params)
    design = params.get("design", "two_sample")
    if design not in ("two_sample", "one_sample", "paired"):
        raise ValidationError("design must be two_sample|one_sample|paired")
    n1 = int(params.get("n_per_group", params.get("n1", 0)) or 0)
    n2 = int(params.get("n2", n1) or 0)
    if n1 < 2 or (design == "two_sample" and n2 < 2):
        raise ValidationError("provide n_per_group (>=2) or n1/n2")
    alpha = _alpha(params)
    alt = params.get("alternative", "two_sided")
    power, power_norm, df, ncp, crit = _power_t(d, n1, n2, alpha, alt, design)
    return _clean({
        "power": power, "power_normal_approx": power_norm,
        "method": "noncentral-t (scipy)" if _scipy_stats() else
                  "noncentral-t by numerical integration of its definition",
        "effect_size_d": d, "design": design, "n1": n1,
        "n2": n2 if design == "two_sample" else None,
        "alpha": alpha, "alternative": alt, "df": df,
        "noncentrality": ncp, "critical_value": crit,
        "assumptions": ["normally distributed outcome (or large n)",
                        "equal variances (Student t); Welch df not used",
                        "independent observations"],
        "backend": "scipy" if _scipy_stats() else "stdlib"})


def sample_size(params, ctx):
    d = abs(_effect_d(params))
    if d == 0:
        raise ValidationError("effect size must be non-zero")
    design = params.get("design", "two_sample")
    if design not in ("two_sample", "one_sample", "paired"):
        raise ValidationError("design must be two_sample|one_sample|paired")
    alpha = _alpha(params)
    target = _num(params.get("power", 0.8), "power")
    if not 0 < target < 1:
        raise ValidationError("power must be in (0,1)")
    alt = params.get("alternative", "two_sided")
    ratio = _num(params.get("allocation_ratio", 1.0), "allocation_ratio")
    if ratio <= 0:
        raise ValidationError("allocation_ratio must be > 0")
    attrition = _num(params.get("attrition_rate", 0.0), "attrition_rate")
    if not 0 <= attrition < 1:
        raise ValidationError("attrition_rate must be in [0,1)")

    def pw(n1):
        n2 = max(2, math.ceil(ratio * n1))
        return _power_t(d, n1, n2, alpha, alt, design)[0]

    lo, hi = 2, 4
    while pw(hi) < target:
        lo, hi = hi, hi * 2
        if hi > 10_000_000:
            raise ExecutionError("required n exceeds 10^7; effect too small",
                                 code="n_too_large")
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if pw(mid) >= target:
            hi = mid
        else:
            lo = mid
    n1 = hi
    n2 = max(2, math.ceil(ratio * n1)) if design == "two_sample" else None
    achieved = pw(n1)
    inflate = lambda n: math.ceil(n / (1 - attrition)) if n else None
    return _clean({
        "n_per_group": n1 if design == "two_sample" and ratio == 1 else None,
        "n1": n1, "n2": n2,
        "total_n": n1 + (n2 or 0),
        "n1_with_attrition": inflate(n1),
        "n2_with_attrition": inflate(n2),
        "achieved_power": achieved, "target_power": target,
        "effect_size_d": d, "design": design, "alpha": alpha,
        "alternative": alt, "allocation_ratio": ratio,
        "method": "smallest integer n reaching target power under the "
                  "noncentral-t distribution (not the normal approximation)",
        "assumptions": ["normal outcome, equal variances, independence",
                        "attrition inflation assumes missingness unrelated "
                        "to outcome (MCAR); it does not fix bias"]})


def effect_sizes(params, ctx):
    alpha = _alpha(params)
    z = _z_ppf(1 - alpha / 2)
    out = {"alpha": alpha}
    if params.get("table") is not None:
        t = params["table"]
        if not (isinstance(t, list) and len(t) == 2
                and all(isinstance(r, list) and len(r) == 2 for r in t)):
            raise ValidationError("table must be [[a,b],[c,d]]")
        (a, b), (c, dd) = [[_num(v, "table cell") for v in r] for r in t]
        if min(a, b, c, dd) < 0:
            raise ValidationError("table cells must be >= 0")
        if any(v != int(v) for v in (a, b, c, dd)):
            raise ValidationError("table cells must be integer counts")
        if a + b == 0 or c + dd == 0:
            raise ValidationError(
                "each table row (arm) must contain at least one "
                "observation; risks are undefined for an empty arm "
                "(the 0.5 zero-cell correction must not invent one)")
        corrected = min(a, b, c, dd) == 0
        if corrected:
            a, b, c, dd = a + .5, b + .5, c + .5, dd + .5
        or_ = (a * dd) / (b * c)
        se_or = math.sqrt(1 / a + 1 / b + 1 / c + 1 / dd)
        rr = (a / (a + b)) / (c / (c + dd))
        se_rr = math.sqrt(1 / a - 1 / (a + b) + 1 / c - 1 / (c + dd))
        p1, p2 = a / (a + b), c / (c + dd)
        rd = p1 - p2
        se_rd = math.sqrt(p1 * (1 - p1) / (a + b) + p2 * (1 - p2) / (c + dd))
        out.update({
            "odds_ratio": or_,
            "odds_ratio_ci": [or_ * math.exp(-z * se_or),
                              or_ * math.exp(z * se_or)],
            "risk_ratio": rr,
            "risk_ratio_ci": [rr * math.exp(-z * se_rr),
                              rr * math.exp(z * se_rr)],
            "risk_difference": rd,
            "risk_difference_ci": [rd - z * se_rd, rd + z * se_rd],
            "risks": [p1, p2], "zero_cell_correction_0.5": corrected,
            "method": "Woolf log-method CIs for OR/RR, Wald CI for RD",
            "assumptions": ["independent binomial counts",
                            "OR approximates RR only when outcome is rare"]})
        return _clean(out)
    if params.get("a") is not None and params.get("b") is not None:
        ga, gb = _arr(params["a"], "a", 2), _arr(params["b"], "b", 2)
        m1, m2 = _mean(ga), _mean(gb)
        s1, s2 = math.sqrt(_var(ga)), math.sqrt(_var(gb))
        n1, n2 = len(ga), len(gb)
    else:
        try:
            m1, m2 = _num(params["mean1"], "mean1"), _num(params["mean2"], "mean2")
            s1, s2 = _num(params["sd1"], "sd1"), _num(params["sd2"], "sd2")
            n1, n2 = int(params["n1"]), int(params["n2"])
        except KeyError:
            raise ValidationError("provide a/b arrays, summary "
                                  "mean1/sd1/n1/mean2/sd2/n2, or table")
        if s1 <= 0 or s2 <= 0 or n1 < 2 or n2 < 2:
            raise ValidationError("sds > 0 and ns >= 2 required")
    df = n1 + n2 - 2
    sp = math.sqrt(((n1 - 1) * s1 ** 2 + (n2 - 1) * s2 ** 2) / df)
    if sp == 0:
        raise ExecutionError(
            "pooled SD is zero (both groups constant); Cohen d/Hedges g "
            "are undefined (infinite if means differ), not zero",
            code="zero_variance")
    d = (m1 - m2) / sp
    J = 1 - 3 / (4 * df - 1)  # Hedges small-sample correction (approx)
    g = J * d
    se_d = math.sqrt((n1 + n2) / (n1 * n2) + d ** 2 / (2 * df))
    out.update({
        "cohen_d": d, "cohen_d_ci": [d - z * se_d, d + z * se_d],
        "hedges_g": g, "hedges_g_ci": [g - z * J * se_d, g + z * J * se_d],
        "correction_factor_J": J, "pooled_sd": sp,
        "mean_difference": m1 - m2, "means": [m1, m2], "sds": [s1, s2],
        "ns": [n1, n2], "df": df,
        "method": "Hedges-Olkin large-sample SE for d; J = 1-3/(4df-1)",
        "assumptions": ["approximately normal groups", "equal variances "
                        "for the pooled SD"]})
    return _clean(out)


def multiple_comparison(params, ctx):
    p = _arr(params.get("p_values"), "p_values")
    if any(not 0 <= v <= 1 for v in p):
        raise ValidationError("p_values must lie in [0,1]")
    alpha = _alpha(params)
    m = len(p)
    order = sorted(range(m), key=lambda i: p[i])
    bonf = [min(1.0, v * m) for v in p]
    holm_sorted, running = [0.0] * m, 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        holm_sorted[i] = min(1.0, running)
    bh_sorted, running = [0.0] * m, 1.0
    for rank in range(m - 1, -1, -1):
        i = order[rank]
        running = min(running, p[i] * m / (rank + 1))
        bh_sorted[i] = min(1.0, running)
    labels = params.get("labels") or [f"test_{i+1}" for i in range(m)]
    if len(labels) != m:
        raise ValidationError("labels must match p_values length")
    rows = [{"label": labels[i], "p_value": p[i],
             "bonferroni_adj_p": bonf[i], "holm_adj_p": holm_sorted[i],
             "bh_adj_p": bh_sorted[i],
             "reject_bonferroni": bonf[i] <= alpha,
             "reject_holm": holm_sorted[i] <= alpha,
             "reject_bh_fdr": bh_sorted[i] <= alpha} for i in range(m)]
    return {"alpha": alpha, "m": m, "results": rows,
            "rejections": {k: sum(r[k] for r in rows) for k in
                           ("reject_bonferroni", "reject_holm", "reject_bh_fdr")},
            "assumptions": ["Bonferroni/Holm control FWER under any dependence",
                            "BH controls FDR under independence or positive "
                            "regression dependence (PRDS)"]}


def _statistic(xs, name):
    if name == "mean":
        return _mean(xs)
    if name == "median":
        return statistics.median(xs)
    if name == "std":
        return math.sqrt(_var(xs)) if len(xs) > 1 else 0.0
    raise ValidationError("statistic must be mean|median|std")


def permutation_test(params, ctx):
    a, b = _arr(params.get("a"), "a"), _arr(params.get("b"), "b")
    stat = params.get("statistic", "mean")
    if stat not in ("mean", "median"):
        raise ValidationError("statistic must be mean|median")
    alt = params.get("alternative", "two_sided")
    pooled = a + b
    n1, n = len(a), len(pooled)
    obs = _statistic(a, stat) - _statistic(b, stat)

    def extreme(diff):
        if alt == "two_sided":
            return abs(diff) >= abs(obs) - 1e-15
        if alt == "greater":
            return diff >= obs - 1e-15
        if alt == "less":
            return diff <= obs + 1e-15
        raise ValidationError("alternative must be two_sided|greater|less")

    total_comb = math.comb(n, n1)
    max_exact = int(params.get("max_exact", 20000))
    if total_comb <= max_exact:
        hits = total = 0
        idx = set(range(n))
        for combo in itertools.combinations(range(n), n1):
            rest = [pooled[i] for i in idx - set(combo)]
            diff = _statistic([pooled[i] for i in combo], stat) \
                - _statistic(rest, stat)
            hits += extreme(diff)
            total += 1
        return _clean({"observed_difference": obs, "p_value": hits / total,
                       "method": "exact permutation (all label assignments)",
                       "permutations": total, "statistic": stat,
                       "alternative": alt, "mc_se": 0.0,
                       "assumptions": ["exchangeability under the null "
                                       "(random assignment or identical "
                                       "distributions)"]})
    reps = int(params.get("permutations", 10000))
    if not 100 <= reps <= 200000:
        raise ValidationError("permutations must be in [100, 200000]")
    rng = random.Random(_seed(params))
    hits = 0
    work = pooled[:]
    for _ in range(reps):
        rng.shuffle(work)
        diff = _statistic(work[:n1], stat) - _statistic(work[n1:], stat)
        hits += extreme(diff)
    p = (hits + 1) / (reps + 1)  # +1 correction: never report p=0 from MC
    return _clean({"observed_difference": obs, "p_value": p,
                   "method": "Monte Carlo permutation (+1 correction)",
                   "permutations": reps, "statistic": stat,
                   "alternative": alt, "seed": _seed(params),
                   "mc_se": math.sqrt(p * (1 - p) / reps),
                   "assumptions": ["exchangeability under the null"]})


def bootstrap_ci(params, ctx):
    data = _arr(params.get("data"), "data", 3)
    stat = params.get("statistic", "mean")
    reps = int(params.get("replicates", 10000))
    if not 200 <= reps <= 100000:
        raise ValidationError("replicates must be in [200, 100000]")
    alpha = _alpha(params)
    rng = random.Random(_seed(params))
    n = len(data)
    theta = _statistic(data, stat)
    boots = sorted(_statistic([data[rng.randrange(n)] for _ in range(n)], stat)
                   for _ in range(reps))
    pct = [_quantile(boots, alpha / 2), _quantile(boots, 1 - alpha / 2)]
    # BCa
    prop_below = sum(1 for v in boots if v < theta) / reps
    bca = None
    if 0 < prop_below < 1:
        z0 = _z_ppf(prop_below)
        jack = [_statistic(data[:i] + data[i + 1:], stat) for i in range(n)]
        jm = _mean(jack)
        num = sum((jm - j) ** 3 for j in jack)
        den = 6 * (sum((jm - j) ** 2 for j in jack)) ** 1.5
        acc = num / den if den else 0.0
        levels = []
        for q in (alpha / 2, 1 - alpha / 2):
            zq = _z_ppf(q)
            denom = 1 - acc * (z0 + zq)
            adj = _NORM.cdf(z0 + (z0 + zq) / denom) if denom else q
            levels.append(min(max(adj, 0.0), 1.0))
        bca = [_quantile(boots, levels[0]), _quantile(boots, levels[1])]
    return _clean({"estimate": theta, "statistic": stat, "n": n,
                   "percentile_ci": pct, "bca_ci": bca,
                   "bootstrap_se": math.sqrt(_var(boots)),
                   "replicates": reps, "seed": _seed(params), "alpha": alpha,
                   "assumptions": ["i.i.d. sample; bootstrap resamples the "
                                   "empirical distribution",
                                   "BCa needs a smooth statistic; unstable "
                                   "for tiny n or heavy ties"]})


def calibration(params, ctx):
    y = _arr(params.get("y_true"), "y_true")
    p = _arr(params.get("y_prob"), "y_prob")
    if len(y) != len(p):
        raise ValidationError("y_true and y_prob must have equal length")
    if any(v not in (0.0, 1.0) for v in y):
        raise ValidationError("y_true must be binary 0/1")
    if any(not 0 <= v <= 1 for v in p):
        raise ValidationError("y_prob must lie in [0,1]")
    n_bins = int(params.get("bins", 10))
    if not 2 <= n_bins <= 50:
        raise ValidationError("bins must be in [2,50]")
    n = len(y)
    brier = _mean([(pi - yi) ** 2 for pi, yi in zip(p, y)])
    eps = 1e-15
    logloss = -_mean([yi * math.log(max(pi, eps))
                      + (1 - yi) * math.log(max(1 - pi, eps))
                      for pi, yi in zip(p, y)])
    bins = []
    ece = mce = 0.0
    for k in range(n_bins):
        lo, hi = k / n_bins, (k + 1) / n_bins
        idx = [i for i in range(n)
               if lo <= p[i] < hi or (k == n_bins - 1 and p[i] == 1.0)]
        if not idx:
            bins.append({"bin": [lo, hi], "count": 0,
                         "mean_predicted": None, "observed_rate": None})
            continue
        mp = _mean([p[i] for i in idx])
        orate = _mean([y[i] for i in idx])
        ece += len(idx) / n * abs(mp - orate)
        mce = max(mce, abs(mp - orate))
        bins.append({"bin": [lo, hi], "count": len(idx),
                     "mean_predicted": mp, "observed_rate": orate})
    # AUC (Mann-Whitney with tie correction)
    pos = [p[i] for i in range(n) if y[i] == 1]
    neg = [p[i] for i in range(n) if y[i] == 0]
    auc = None
    if pos and neg:
        wins = sum(1.0 if a > b else 0.5 if a == b else 0.0
                   for a in pos for b in neg)
        auc = wins / (len(pos) * len(neg))
    slope = intercept = None
    if pos and neg:
        logits = [[math.log(min(max(pi, 1e-6), 1 - 1e-6)
                             / (1 - min(max(pi, 1e-6), 1 - 1e-6)))]
                  for pi in p]
        try:
            fit = _logistic(logits, y)
            # un-standardise: eta = b0 + b1*(x-mean)/sd
            slope = fit["beta_std"][1] / fit["sds"][0]
            intercept = fit["beta_std"][0] - slope * fit["means"][0]
        except ExecutionError:
            pass
    return _clean({"n": n, "brier_score": brier, "log_loss": logloss + 0.0,
                   "ece": ece, "mce": mce, "reliability_bins": bins,
                   "auc": auc, "calibration_intercept": intercept,
                   "calibration_slope": slope,
                   "prevalence": _mean(y),
                   "assumptions": ["ECE depends on binning; bins reported",
                                   "ideal calibration: intercept 0, slope 1",
                                   "AUC measures ranking, not calibration"]})


def _fit_predict(model, Xtr, ytr, Xte, ridge):
    if model == "mean":
        return [_mean(ytr)] * len(Xte)
    if model in ("linear", "ridge"):
        fit = _ols(Xtr, ytr, ridge=ridge if model == "ridge" else 0.0)
        return [fit["beta"][0] + sum(fit["beta"][j + 1] * row[j]
                                     for j in range(len(row)))
                for row in Xte]
    raise ValidationError("model must be mean|linear|ridge")


def cross_validation(params, ctx):
    y = _arr(params.get("y"), "y", 4)
    X = _matrix(params.get("X"), "X", n_rows=len(y)) \
        if params.get("X") is not None else [[0.0]] * len(y)
    model = params.get("model", "linear")
    mode = params.get("mode", "kfold")
    ridge = _num(params.get("ridge_lambda", 1.0), "ridge_lambda")
    if ridge < 0:
        raise ValidationError("ridge_lambda must be >= 0")
    n = len(y)
    idx = list(range(n))
    if params.get("shuffle", True):
        random.Random(_seed(params)).shuffle(idx)
    folds = []
    if mode == "kfold":
        k = int(params.get("folds", 5))
        if not 2 <= k <= n:
            raise ValidationError("folds must be in [2, n]")
        folds = [idx[i::k] for i in range(k)]
    elif mode == "holdout":
        frac = _num(params.get("test_fraction", 0.25), "test_fraction")
        if not 0 < frac < 1:
            raise ValidationError("test_fraction must be in (0,1)")
        cut = max(1, int(round(n * frac)))
        folds = [idx[:cut]]
    else:
        raise ValidationError("mode must be kfold|holdout")
    fold_rows, all_err, all_y, all_pred = [], [], [], []
    for f, test_idx in enumerate(folds):
        test_set = set(test_idx)
        train_idx = [i for i in range(n) if i not in test_set]
        preds = _fit_predict(model, [X[i] for i in train_idx],
                             [y[i] for i in train_idx],
                             [X[i] for i in test_idx], ridge)
        errs = [y[i] - pr for i, pr in zip(test_idx, preds)]
        all_err += errs
        all_y += [y[i] for i in test_idx]
        all_pred += preds
        fold_rows.append({
            "fold": f, "test_n": len(test_idx),
            "rmse": math.sqrt(_mean([e ** 2 for e in errs])),
            "mae": _mean([abs(e) for e in errs])})
    ss_res = sum(e ** 2 for e in all_err)
    ss_tot = sum((v - _mean(all_y)) ** 2 for v in all_y)
    return _clean({
        "model": model, "mode": mode, "folds": fold_rows,
        "pooled_rmse": math.sqrt(ss_res / len(all_err)),
        "pooled_mae": _mean([abs(e) for e in all_err]),
        "pooled_r2": 1 - ss_res / ss_tot if ss_tot else None,
        "mean_fold_rmse": _mean([r["rmse"] for r in fold_rows]),
        "sd_fold_rmse": math.sqrt(_var([r["rmse"] for r in fold_rows]))
        if len(fold_rows) > 1 else 0.0,
        "seed": _seed(params),
        "assumptions": ["rows exchangeable; for time-ordered data use "
                        "sia.timeseries.cross_validation instead",
                        "any preprocessing must be fit inside folds; this "
                        "tool fits only the stated model"]})


def posterior_predictive_check(params, ctx):
    stat = params.get("statistic", "mean")
    if params.get("observed") is not None:
        obs_data = _arr(params["observed"], "observed", 2)
        obs = _statistic(obs_data, stat)
    elif params.get("observed_statistic") is not None:
        obs = _num(params["observed_statistic"], "observed_statistic")
    else:
        raise ValidationError("provide observed data or observed_statistic")
    if params.get("replicated_statistics") is not None:
        reps = _arr(params["replicated_statistics"],
                    "replicated_statistics", 10)
    elif params.get("replicated_datasets") is not None:
        reps = [_statistic(_arr(ds, "replicated dataset", 2), stat)
                for ds in params["replicated_datasets"]]
        if len(reps) < 10:
            raise ValidationError("need >= 10 replicated datasets")
    else:
        raise ValidationError("provide replicated_statistics or "
                              "replicated_datasets")
    p_upper = _mean([1.0 if r >= obs else 0.0 for r in reps])
    srt = sorted(reps)
    return _clean({
        "observed_statistic": obs, "statistic": stat,
        "n_replicates": len(reps),
        "replicated_mean": _mean(reps),
        "replicated_sd": math.sqrt(_var(reps)),
        "replicated_ci_95": [_quantile(srt, 0.025), _quantile(srt, 0.975)],
        "ppp_upper": p_upper,
        "ppp_two_sided": 2 * min(p_upper, 1 - p_upper),
        "mc_se": math.sqrt(p_upper * (1 - p_upper) / len(reps)),
        "assumptions": ["replicates drawn from the posterior predictive "
                        "distribution of the fitted model",
                        "posterior predictive p-values are conservative "
                        "(data used twice); extreme values flag misfit, "
                        "values near 0.5 do not prove fit"]})


# ---------------------------------------------------------------- meta-analysis
def _meta_inputs(params, min_k=2):
    yi = _arr(params.get("effects"), "effects", min_k)
    if params.get("variances") is not None:
        vi = _arr(params["variances"], "variances", min_k)
    elif params.get("standard_errors") is not None:
        vi = [s ** 2 for s in _arr(params["standard_errors"],
                                    "standard_errors", min_k)]
    else:
        raise ValidationError("provide variances or standard_errors")
    if len(yi) != len(vi):
        raise ValidationError("effects and variances length mismatch")
    if any(v <= 0 for v in vi):
        raise ValidationError("variances must be > 0")
    labels = params.get("labels") or [f"study_{i+1}" for i in range(len(yi))]
    if len(labels) != len(yi):
        raise ValidationError("labels must match effects length")
    return yi, vi, [str(x) for x in labels]



def _meta_method(params):
    m = str(params.get("method", params.get("tau2_estimator", "REML"))).upper()
    if m not in _meta.METHODS:
        raise ValidationError(f"method must be one of {_meta.METHODS}")
    return m


def _estimator_block(yi, vi, method, alpha, test="z"):
    f = _meta.fit(yi, vi, method=method)
    row = _meta.coef_rows(f, ["pooled"], alpha=alpha, test=test)[0]
    hk = _meta.coef_rows(f, ["pooled"], alpha=alpha, test="knha")[0] \
        if f["k"] > f["p"] else None
    sw = sum(f["weights"])
    return {
        "method": method, "estimate": f["beta"][0], "se": f["se"][0],
        "ci": _meta.coef_rows(f, ["pooled"], alpha=alpha)[0]["ci"],
        "z": f["beta"][0] / f["se"][0] if f["se"][0] else None,
        "p_value": _two_sided_p_from_z(f["beta"][0] / f["se"][0]),
        "log_p_value": _log_two_sided_p_from_z(f["beta"][0] / f["se"][0]),
        "tau2": f["tau2"], "tau": f["tau"], "tau2_se": f["tau2_se"],
        "I2_pct": f["I2_pct"], "H2": f["H2"],
        "weights_pct": [100 * wi / sw for wi in f["weights"]],
        "hartung_knapp": ({"se": hk["se"], "ci": hk["ci"],
                           "ci_adhoc": hk["ci_adhoc"], "q": f["hk_q"],
                           "df": hk["df"], "p_value": hk["p_value"],
                           "log_p_value": hk["log_p_value"]}
                          if hk else None),
        "selected_test_row": row,
        "prediction_interval": _meta.prediction_interval(f, alpha),
        "loglik_ml": f["loglik_ml"], "loglik_reml": f["loglik_reml"]}


def _pool(yi, vi, alpha=0.05, method="REML", test="z"):
    """Pool with every tau2 estimator reported side by side.

    Backwards-compatible keys (fixed_effect, random_effects_dl,
    heterogeneity.tau2_dl/I2_pct, prediction_interval) are preserved;
    `random_effects` is the selected estimator (default REML, the
    metafor default; previously DL-only)."""
    k = len(yi)
    blocks = {m: _estimator_block(yi, vi, m, alpha, test)
              for m in _meta.METHODS}
    fe, dl, sel = blocks["FE"], blocks["DL"], blocks[method]
    f_dl = _meta.fit(yi, vi, method="DL")
    Q, df = f_dl["Q"], k - 1
    i2_q = max(0.0, (Q - df) / Q) * 100 if Q > 0 else 0.0
    pred = sel["prediction_interval"].get(
        "pi_higgins_thompson_spiegelhalter_t_k_minus_2")
    return {
        "k": k, "method": method, "test": test,
        "fixed_effect": {**{kk: fe[kk] for kk in
                            ("estimate", "se", "ci", "z", "p_value",
                             "log_p_value", "weights_pct")}},
        "random_effects": sel,
        "random_effects_dl": dl,
        "estimators": blocks,
        "heterogeneity": {
            "Q": Q, "df": df, "Q_p_value": _chi2_sf(Q, df),
            "Q_log_p_value": _log_chi2_sf(Q, df),
            "I2_pct": i2_q,
            "I2_pct_selected_estimator": sel["I2_pct"],
            "H2": Q / df if df else None,
            "H2_selected_estimator": sel["H2"],
            "tau2": sel["tau2"], "tau": sel["tau"],
            "tau2_dl": dl["tau2"],
            "tau2_by_estimator": {m: blocks[m]["tau2"] for m in blocks},
            "typical_sampling_variance":
                _meta.fit(yi, vi, method=method)["typical_sampling_variance"]},
        "prediction_interval": pred,
        "prediction_intervals": sel["prediction_interval"],
        "alpha": alpha}


_META_ASSUMPTIONS = [
    "study effects independent, sampling variances treated as known",
    "fixed-effect: one common true effect; random-effects: true effects "
    "normally distributed around the pooled mean",
    "tau2 estimator choice matters with few studies; FE/DL/PM/ML/REML "
    "are all reported, REML is the default (metafor default), and "
    "Hartung-Knapp intervals are reported alongside Wald intervals",
    "pooling does not fix publication bias or within-study bias"]


def meta_pool(params, ctx):
    yi, vi, labels = _meta_inputs(params)
    test = str(params.get("test", "z")).lower()
    if test not in ("z", "knha"):
        raise ValidationError("test must be 'z' or 'knha'")
    out = _pool(yi, vi, _alpha(params), _meta_method(params), test)
    if params.get("clusters") is not None:
        clusters = params["clusters"]
        if not isinstance(clusters, list) or len(clusters) != len(yi):
            raise ValidationError("clusters must match effects length")
        mm = _meta_method(params)
        out["multilevel_three_level"] = _meta.multilevel(
            yi, vi, clusters,
            method=mm if mm in ("REML", "ML") else "REML")
    out["studies"] = [{"label": labels[i], "effect": yi[i],
                       "se": math.sqrt(vi[i])} for i in range(len(yi))]
    out["assumptions"] = _META_ASSUMPTIONS
    return _clean(out)


def _svg_escape(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def meta_forest_plot(params, ctx):
    yi, vi, labels = _meta_inputs(params)
    alpha = _alpha(params)
    pooled = _pool(yi, vi, alpha)
    z = _z_ppf(1 - alpha / 2)
    ses = [math.sqrt(v) for v in vi]
    los = [y - z * s for y, s in zip(yi, ses)]
    his = [y + z * s for y, s in zip(yi, ses)]
    model = params.get("model", "random")
    est = pooled["random_effects_dl" if model == "random"
                 else "fixed_effect"]
    lo = min(min(los), est["ci"][0], 0.0)
    hi = max(max(his), est["ci"][1], 0.0)
    pad = 0.08 * (hi - lo or 1)
    lo, hi = lo - pad, hi + pad
    W, row_h, left, right = 760, 26, 190, 150
    H = 70 + row_h * (len(yi) + 2)
    plot_w = W - left - right
    X = lambda v: left + (v - lo) / (hi - lo) * plot_w
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" '
             f'height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" fill="white"/>',
             f'<text x="{left}" y="22" font-family="sans-serif" '
             f'font-size="14">{_svg_escape(params.get("title", "Forest plot"))}</text>']
    if lo < 0 < hi:
        parts.append(f'<line x1="{X(0):.1f}" y1="34" x2="{X(0):.1f}" '
                     f'y2="{H-34}" stroke="#999" stroke-dasharray="4 3"/>')
    weights = est["weights_pct"]
    for i in range(len(yi)):
        y = 52 + i * row_h
        size = 4 + 10 * math.sqrt(weights[i] / 100)
        parts.append(f'<text x="8" y="{y+4}" font-family="sans-serif" '
                     f'font-size="12">{_svg_escape(labels[i])}</text>')
        parts.append(f'<line x1="{X(los[i]):.1f}" y1="{y}" x2="{X(his[i]):.1f}" '
                     f'y2="{y}" stroke="#3465a4" stroke-width="2"/>')
        parts.append(f'<rect x="{X(yi[i])-size/2:.1f}" y="{y-size/2:.1f}" '
                     f'width="{size:.1f}" height="{size:.1f}" fill="#3465a4"/>')
        parts.append(f'<text x="{W-right+10}" y="{y+4}" font-family="monospace" '
                     f'font-size="11">{yi[i]:.3f} [{los[i]:.3f}, {his[i]:.3f}]</text>')
    y = 52 + len(yi) * row_h + 6
    cx, clo, chi = X(est["estimate"]), X(est["ci"][0]), X(est["ci"][1])
    parts.append(f'<polygon points="{clo:.1f},{y} {cx:.1f},{y-8} {chi:.1f},{y} '
                 f'{cx:.1f},{y+8}" fill="#c00"/>')
    parts.append(f'<text x="8" y="{y+4}" font-family="sans-serif" '
                 f'font-size="12">Pooled ({model})</text>')
    parts.append(f'<text x="{W-right+10}" y="{y+4}" font-family="monospace" '
                 f'font-size="11">{est["estimate"]:.3f} '
                 f'[{est["ci"][0]:.3f}, {est["ci"][1]:.3f}]</text>')
    for tick in range(5):
        v = lo + tick * (hi - lo) / 4
        parts.append(f'<text x="{X(v):.1f}" y="{H-10}" text-anchor="middle" '
                     f'font-family="sans-serif" font-size="10">{v:.2f}</text>')
    parts.append("</svg>")
    return _clean({"svg": "".join(parts), "pooled": pooled, "model": model,
                   "studies": [{"label": labels[i], "effect": yi[i],
                                "ci": [los[i], his[i]],
                                "weight_pct": weights[i]}
                               for i in range(len(yi))],
                   "assumptions": _META_ASSUMPTIONS})


def meta_funnel_plot(params, ctx):
    yi, vi, labels = _meta_inputs(params, min_k=3)
    alpha = _alpha(params)
    pooled = _pool(yi, vi, alpha)
    mu = pooled["fixed_effect"]["estimate"]
    ses = [math.sqrt(v) for v in vi]
    # Egger: regress yi/sei on 1/sei, test intercept
    snd = [y / s for y, s in zip(yi, ses)]
    prec = [[1 / s] for s in ses]
    fit = _ols(prec, snd)
    egger = {"intercept": fit["beta"][0], "se": fit["se"][0],
             "t": fit["t"][0], "p_value": fit["p"][0],
             "log_p_value": fit["log_p"][0], "df": fit["dof"],
             "slope": fit["beta"][1]}
    W, H, left, top, plot_w, plot_h = 640, 480, 70, 40, 500, 380
    se_max = max(ses) * 1.15
    z = _z_ppf(1 - alpha / 2)
    lo = min(min(yi), mu - z * se_max)
    hi = max(max(yi), mu + z * se_max)
    pad = 0.06 * (hi - lo or 1)
    lo, hi = lo - pad, hi + pad
    X = lambda v: left + (v - lo) / (hi - lo) * plot_w
    Y = lambda s: top + s / se_max * plot_h
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" '
             f'height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" fill="white"/>',
             f'<text x="{left}" y="22" font-family="sans-serif" '
             f'font-size="14">{_svg_escape(params.get("title", "Funnel plot"))}</text>',
             f'<line x1="{X(mu):.1f}" y1="{top}" x2="{X(mu):.1f}" '
             f'y2="{top+plot_h}" stroke="#c00"/>',
             f'<line x1="{X(mu):.1f}" y1="{top}" x2="{X(mu-z*se_max):.1f}" '
             f'y2="{top+plot_h}" stroke="#999" stroke-dasharray="4 3"/>',
             f'<line x1="{X(mu):.1f}" y1="{top}" x2="{X(mu+z*se_max):.1f}" '
             f'y2="{top+plot_h}" stroke="#999" stroke-dasharray="4 3"/>']
    for i in range(len(yi)):
        parts.append(f'<circle cx="{X(yi[i]):.1f}" cy="{Y(ses[i]):.1f}" r="4" '
                     f'fill="#3465a4" fill-opacity="0.75">'
                     f'<title>{_svg_escape(labels[i])}</title></circle>')
    parts.append(f'<text x="{left+plot_w/2}" y="{H-12}" text-anchor="middle" '
                 f'font-family="sans-serif" font-size="11">effect</text>')
    parts.append(f'<text x="16" y="{top+plot_h/2}" font-family="sans-serif" '
                 f'font-size="11" transform="rotate(-90 16 {top+plot_h/2})" '
                 f'text-anchor="middle">standard error</text></svg>')
    return _clean({"svg": "".join(parts), "egger_test": egger,
                   "publication_bias": _meta.publication_bias(
                       yi, vi, _meta_method(params)),
                   "pooled_fixed_effect": mu, "k": len(yi),
                   "assumptions": ["Egger test has low power with <10 studies "
                                   "and inflated type-I error with large "
                                   "heterogeneity or binary outcomes",
                                   "asymmetry != proof of publication bias"]})


def meta_subgroup(params, ctx):
    yi, vi, labels = _meta_inputs(params)
    groups = params.get("groups")
    if not isinstance(groups, list) or len(groups) != len(yi):
        raise ValidationError("groups must be an array matching effects")
    alpha = _alpha(params)
    by = defaultdict(list)
    for i, g in enumerate(groups):
        by[str(g)].append(i)
    if len(by) < 2:
        raise ValidationError("need at least two subgroups")
    overall = _pool(yi, vi, alpha)
    sub, q_within = {}, 0.0
    for g, idx in by.items():
        if len(idx) == 1:
            i = idx[0]
            sub[g] = {"k": 1, "estimate": yi[i], "se": math.sqrt(vi[i]),
                      "note": "single study; no pooling"}
        else:
            r = _pool([yi[i] for i in idx], [vi[i] for i in idx], alpha)
            sub[g] = r
            q_within += r["heterogeneity"]["Q"]
    q_between = overall["heterogeneity"]["Q"] - q_within
    df_b = len(by) - 1
    return _clean({"subgroups": sub, "overall": overall,
                   "Q_between": q_between, "df_between": df_b,
                   "Q_between_p_value": _chi2_sf(max(q_between, 0), df_b),
                   "Q_between_log_p_value": _log_chi2_sf(max(q_between, 0), df_b),
                   "Q_within": q_within,
                   "assumptions": _META_ASSUMPTIONS + [
                       "subgroup test is observational across studies; "
                       "confounding between subgroup and other study "
                       "features is not controlled",
                       "pre-specify subgroups; data-dredged splits "
                       "invalidate the p-value"]})


def meta_regression(params, ctx):
    yi, vi, labels = _meta_inputs(params, min_k=4)
    if params.get("moderators") is not None:
        X = _matrix(params["moderators"], "moderators", n_rows=len(yi))
        names = params.get("moderator_names") or \
            [f"x{j+1}" for j in range(len(X[0]))]
    elif params.get("moderator") is not None:
        X = [[v] for v in _arr(params["moderator"], "moderator", 4)]
        if len(X) != len(yi):
            raise ValidationError("moderator length mismatch")
        names = [params.get("moderator_name", "moderator")]
    else:
        raise ValidationError("provide moderator or moderators")
    if len(names) != len(X[0]):
        raise ValidationError("moderator_names length mismatch")
    alpha = _alpha(params)
    method = _meta_method(params)
    test = str(params.get("test", "z")).lower()
    if test not in ("z", "knha"):
        raise ValidationError("test must be 'z' or 'knha'")
    D = [[1.0] + list(r) for r in X]
    f = _meta.fit(yi, vi, D, method)
    table = _meta.coef_rows(f, ["intercept"] + list(names), alpha, test)
    null = _meta.fit(yi, vi, method=method)
    # QM: omnibus test of moderators (Wald, model covariance; F under knha)
    p_dim = f["p"]
    if p_dim > 1:
        b = f["beta"][1:]
        cov_sub = [[f["cov"][a][b_] for b_ in range(1, p_dim)]
                   for a in range(1, p_dim)]
        inv_sub = _inverse(cov_sub)
        qm = sum(b[a] * inv_sub[a][b_] * b[b_]
                 for a in range(p_dim - 1) for b_ in range(p_dim - 1))
        if test == "knha":
            f_stat = qm / ((p_dim - 1) * f["hk_q"]) if f["hk_q"] > 0 else None
            qm_out = {"QM": qm, "df": p_dim - 1, "F": f_stat,
                      "df_residual": len(yi) - p_dim,
                      "p_value": _numlib.f_sf(f_stat, p_dim - 1,
                                              len(yi) - p_dim)
                      if f_stat is not None else None,
                      "log_p_value": _numlib.log_f_sf(
                          f_stat, p_dim - 1, len(yi) - p_dim)
                      if f_stat is not None else None}
        else:
            qm_out = {"QM": qm, "df": p_dim - 1,
                      "p_value": _chi2_sf(qm, p_dim - 1),
                      "log_p_value": _log_chi2_sf(qm, p_dim - 1)}
    else:
        qm_out = None
    out = {
        "coefficients": table, "method": method, "test": test,
        "tau2_residual": f["tau2"], "tau2_se": f["tau2_se"],
        "tau2_null": null["tau2"],
        "R2_analog_pct": 100 * max(0.0, 1 - f["tau2"] / null["tau2"])
        if null["tau2"] > 0 else None,
        "Q_residual": f["Q"], "df_residual": f["Q_df"],
        "Q_residual_p_value": _chi2_sf(f["Q"], f["Q_df"]),
        "Q_residual_log_p_value": _log_chi2_sf(f["Q"], f["Q_df"]),
        "I2_residual_pct": f["I2_pct"], "H2_residual": f["H2"],
        "QM_test_of_moderators": qm_out,
        "k": len(yi),
        "assumptions": _META_ASSUMPTIONS + [
            "moderator measured without error; ecological (across-study) "
            "association need not reflect within-study effects",
            "rule of thumb: >=10 studies per moderator"]}
    if params.get("predict_at") is not None:
        pa = _arr(params["predict_at"], "predict_at")
        if len(pa) != len(names):
            raise ValidationError("predict_at must match moderator count")
        out["prediction_at"] = _meta.prediction_interval(
            f, alpha, x_new=[1.0] + pa)
    return _clean(out)


def meta_leave_one_out(params, ctx):
    yi, vi, labels = _meta_inputs(params, min_k=3)
    alpha = _alpha(params)
    method = _meta_method(params)
    full = _pool(yi, vi, alpha, method)
    rows = []
    for i in range(len(yi)):
        idx = [j for j in range(len(yi)) if j != i]
        r = _pool([yi[j] for j in idx], [vi[j] for j in idx], alpha, method)
        rows.append({
            "omitted": labels[i],
            "random_effects_estimate": r["random_effects"]["estimate"],
            "random_effects_ci": r["random_effects"]["ci"],
            "tau2": r["random_effects"]["tau2"],
            "I2_pct": r["random_effects"]["I2_pct"],
            "delta_vs_full": r["random_effects"]["estimate"]
            - full["random_effects"]["estimate"]})
    most = max(rows, key=lambda r: abs(r["delta_vs_full"]))
    return _clean({"full": full, "leave_one_out": rows, "method": method,
                   "most_influential": most["omitted"],
                   "influence_diagnostics": _meta.influence(
                       yi, vi, labels, method=method),
                   "assumptions": _META_ASSUMPTIONS})


# ---------------------------------------------------------------- causal
def _parse_dag(params):
    edges = params.get("edges")
    if not isinstance(edges, list) or not edges:
        raise ValidationError("edges must be a non-empty array of [from,to]")
    pairs = []
    nodes = set(str(n) for n in params.get("nodes", []))
    for e in edges:
        if not (isinstance(e, list) and len(e) == 2):
            raise ValidationError("each edge must be [from, to]")
        u, v = str(e[0]), str(e[1])
        if u == v:
            raise ValidationError(f"self-loop on {u}")
        pairs.append((u, v))
        nodes |= {u, v}
    children = defaultdict(set)
    parents = defaultdict(set)
    for u, v in pairs:
        children[u].add(v)
        parents[v].add(u)
    # cycle check (Kahn)
    indeg = {n: len(parents[n]) for n in nodes}
    queue = deque([n for n in nodes if indeg[n] == 0])
    seen = 0
    while queue:
        n = queue.popleft()
        seen += 1
        for c in children[n]:
            indeg[c] -= 1
            if indeg[c] == 0:
                queue.append(c)
    if seen != len(nodes):
        raise ValidationError("edges contain a directed cycle; not a DAG")
    return nodes, pairs, children, parents


def _ancestors(nodes_set, parents):
    out, stack = set(nodes_set), list(nodes_set)
    while stack:
        n = stack.pop()
        for p in parents[n]:
            if p not in out:
                out.add(p)
                stack.append(p)
    return out


def _descendants(node, children):
    out, stack = set(), list(children[node])
    while stack:
        n = stack.pop()
        if n not in out:
            out.add(n)
            stack.extend(children[n])
    return out


def dag_d_separation(params, ctx):
    nodes, pairs, children, parents = _parse_dag(params)
    x, y = str(params.get("x", "")), str(params.get("y", ""))
    if x not in nodes or y not in nodes or x == y:
        raise ValidationError("x and y must be distinct nodes in the DAG")
    z = [str(v) for v in params.get("conditioning_set", [])]
    if any(v not in nodes for v in z) or x in z or y in z:
        raise ValidationError("conditioning_set must be DAG nodes other than x,y")
    # ancestral moralisation: restrict to ancestors of {x,y} u Z, moralise
    # (marry parents, undirect edges), delete Z, test connectivity.
    keep = _ancestors({x, y} | set(z), parents)
    adj = defaultdict(set)
    for u, v in pairs:
        if u in keep and v in keep:
            adj[u].add(v)
            adj[v].add(u)
    for n in keep:
        ps = [p for p in parents[n] if p in keep]
        for a, b in itertools.combinations(ps, 2):
            adj[a].add(b)
            adj[b].add(a)
    for v in z:
        adj.pop(v, None)
        for n in adj:
            adj[n].discard(v)
    reached, stack = {x}, [x]
    while stack:
        n = stack.pop()
        for m in adj[n]:
            if m not in reached:
                reached.add(m)
                stack.append(m)
    separated = y not in reached
    return {"x": x, "y": y, "conditioning_set": z,
            "d_separated": separated,
            "interpretation": (f"{x} _|_ {y} | {z} in every distribution "
                               "Markov to this DAG" if separated else
                               f"an open path exists; {x} and {y} may be "
                               f"dependent given {z}"),
            "method": "ancestral moralisation (Lauritzen)",
            "assumptions": ["the DAG correctly encodes causal structure",
                            "d-separation implies independence; d-connection "
                            "does not guarantee dependence (faithfulness "
                            "needed for the converse)"]}


def _all_simple_paths(treat, outcome, pairs, cap=20000):
    adj = defaultdict(list)
    for u, v in pairs:
        adj[u].append((v, "forward"))   # traversing u->v
        adj[v].append((u, "backward"))  # traversing v<-u
    paths = []

    def dfs(node, path_nodes, path_dirs):
        if len(paths) > cap:
            return
        if node == outcome and len(path_nodes) > 1:
            paths.append((list(path_nodes), list(path_dirs)))
            return
        for nxt, direction in adj[node]:
            if nxt not in path_nodes:
                path_nodes.append(nxt)
                path_dirs.append(direction)
                dfs(nxt, path_nodes, path_dirs)
                path_nodes.pop()
                path_dirs.pop()

    dfs(treat, [treat], [])
    if len(paths) > cap:
        raise ExecutionError("too many paths to enumerate; DAG too dense",
                             code="too_many_paths")
    return paths


def _path_blocked(path_nodes, path_dirs, z_set, children):
    # interior node i: collider iff edges point into it from both sides:
    # dir into node i is 'forward' from left, 'backward' toward right.
    for i in range(1, len(path_nodes) - 1):
        node = path_nodes[i]
        collider = path_dirs[i - 1] == "forward" and path_dirs[i] == "backward"
        if collider:
            if node not in z_set and not (_descendants(node, children)
                                          & z_set):
                return True
        elif node in z_set:
            return True
    return False


def causal_adjustment_set(params, ctx):
    nodes, pairs, children, parents = _parse_dag(params)
    treat = str(params.get("treatment", ""))
    outcome = str(params.get("outcome", ""))
    if treat not in nodes or outcome not in nodes or treat == outcome:
        raise ValidationError("treatment/outcome must be distinct DAG nodes")
    paths = _all_simple_paths(treat, outcome, pairs)
    backdoor = [(ns, ds) for ns, ds in paths if ds and ds[0] == "backward"]
    desc_t = _descendants(treat, children)

    def valid(z):
        z_set = set(z)
        if z_set & desc_t or treat in z_set or outcome in z_set:
            return False
        return all(_path_blocked(ns, ds, z_set, children)
                   for ns, ds in backdoor)

    out = {"treatment": treat, "outcome": outcome,
           "backdoor_paths": [" - ".join(ns) for ns, _ in backdoor],
           "n_backdoor_paths": len(backdoor),
           "descendants_of_treatment": sorted(desc_t),
           "criterion": "backdoor (Pearl): no descendant of treatment in Z "
                        "and Z blocks every path into treatment",
           "assumptions": ["DAG is causally sufficient (no unmeasured "
                           "confounding beyond the graph)",
                           "backdoor is sufficient, not necessary; sets "
                           "failing it may still identify via the general "
                           "adjustment/front-door criteria (not checked)"]}
    if params.get("adjustment_set") is not None:
        z = [str(v) for v in params["adjustment_set"]]
        if any(v not in nodes for v in z):
            raise ValidationError("adjustment_set contains unknown nodes")
        z_set = set(z)
        open_paths = [" - ".join(ns) for ns, ds in backdoor
                      if not _path_blocked(ns, ds, z_set, children)]
        out.update({"adjustment_set": z, "valid": valid(z),
                    "open_backdoor_paths": open_paths,
                    "contains_treatment_descendant": sorted(z_set & desc_t)})
    if params.get("suggest", True):
        candidates = sorted(nodes - {treat, outcome} - desc_t)
        suggestions = []
        if len(candidates) <= 16:
            for size in range(0, len(candidates) + 1):
                for combo in itertools.combinations(candidates, size):
                    if valid(combo):
                        suggestions.append(list(combo))
                        if len(suggestions) >= 5:
                            break
                if suggestions:
                    break
            out["minimal_suggested_sets"] = suggestions
            out["suggestion_note"] = ("smallest backdoor-valid sets; choose "
                                      "on measurement quality, not size alone")
        else:
            out["minimal_suggested_sets"] = None
            out["suggestion_note"] = "too many candidate nodes to search"
    return out


def _causal_inputs(params, need_outcome=True):
    X = _matrix(params.get("covariates"), "covariates")
    t = _arr(params.get("treatment"), "treatment", 4)
    if len(X) != len(t):
        raise ValidationError("covariates/treatment length mismatch")
    if any(v not in (0.0, 1.0) for v in t):
        raise ValidationError("treatment must be binary 0/1")
    if sum(t) == 0 or sum(t) == len(t):
        raise ValidationError("both treatment arms must be present")
    y = None
    if need_outcome:
        y = _arr(params.get("outcome"), "outcome", 4)
        if len(y) != len(t):
            raise ValidationError("outcome length mismatch")
    names = params.get("covariate_names") or \
        [f"x{j+1}" for j in range(len(X[0]))]
    if len(names) != len(X[0]):
        raise ValidationError("covariate_names length mismatch")
    return X, t, y, list(names)


def _smd(X, t, weights=None):
    out = []
    for j in range(len(X[0])):
        vals = []
        for arm in (1.0, 0.0):
            idx = [i for i in range(len(t)) if t[i] == arm]
            if weights:
                w = [weights[i] for i in idx]
                m = sum(weights[i] * X[i][j] for i in idx) / sum(w)
                var = sum(weights[i] * (X[i][j] - m) ** 2 for i in idx) / sum(w)
            else:
                col = [X[i][j] for i in idx]
                m, var = _mean(col), _var(col) if len(col) > 1 else 0.0
            vals.append((m, var))
        pooled_sd = math.sqrt((vals[0][1] + vals[1][1]) / 2)
        diff = abs(vals[0][0] - vals[1][0])
        # Zero within-arm variance with different means is maximal
        # imbalance (SMD infinite), never perfect balance (0).
        out.append(diff / pooled_sd if pooled_sd > 0
                   else (0.0 if diff == 0 else math.inf))
    return out


_CAUSAL_ASSUMPTIONS = [
    "unconfoundedness: treatment independent of potential outcomes given "
    "the measured covariates (untestable from data)",
    "positivity/overlap: 0 < P(T=1|X) < 1 for all covariate patterns",
    "SUTVA: no interference between units, one version of treatment",
    "covariates are pre-treatment (adjusting for post-treatment variables "
    "or colliders biases the estimate)"]


def causal_propensity(params, ctx):
    X, t, y, names = _causal_inputs(params)
    alpha = _alpha(params)
    model = _logistic(X, t)
    ps = [min(max(v, 1e-6), 1 - 1e-6) for v in model["prob"]]
    logit = [math.log(v / (1 - v)) for v in ps]
    treated = [i for i in range(len(t)) if t[i] == 1]
    control = [i for i in range(len(t)) if t[i] == 0]
    caliper_sd = _num(params.get("caliper_sd", 0.2), "caliper_sd")
    if caliper_sd < 0:
        raise ValidationError("caliper_sd must be >= 0")
    caliper = caliper_sd * math.sqrt(_var(logit))
    # greedy 1:1 nearest-neighbour matching on logit PS, no replacement
    available = set(control)
    pairs = []
    for i in treated:
        if not available:
            break
        j = min(available, key=lambda c: abs(logit[c] - logit[i]))
        if abs(logit[j] - logit[i]) <= caliper:
            pairs.append((i, j))
            available.discard(j)
    matching = None
    if pairs:
        diffs = [y[i] - y[j] for i, j in pairs]
        att = _mean(diffs)
        se = math.sqrt(_var(diffs) / len(diffs)) if len(diffs) > 1 else None
        z = _z_ppf(1 - alpha / 2)
        matching = {"estimand": "ATT (matched treated)",
                    "estimate": att, "se_paired": se,
                    "ci": [att - z * se, att + z * se] if se else None,
                    "matched_pairs": len(pairs),
                    "unmatched_treated": len(treated) - len(pairs),
                    "caliper_logit": caliper,
                    "se_note": "paired-difference SE; ignores PS estimation "
                               "and matching discrepancy (Abadie-Imbens "
                               "would be larger)"}
    # IPW (Hajek / stabilised) with optional trimming
    trim = _num(params.get("trim_quantile", 0.0), "trim_quantile")
    if not 0 <= trim < 0.5:
        raise ValidationError("trim_quantile must be in [0, 0.5)")
    keep = list(range(len(t)))
    if trim > 0:
        srt = sorted(ps)
        lo_q, hi_q = _quantile(srt, trim), _quantile(srt, 1 - trim)
        keep = [i for i in keep if lo_q <= ps[i] <= hi_q]
    if not any(t[i] == 1 for i in keep) or not any(t[i] == 0 for i in keep):
        raise ValidationError(
            "trim_quantile removed an entire treatment arm; IPW is "
            "undefined on the trimmed population")
    w = {i: (1 / ps[i] if t[i] == 1 else 1 / (1 - ps[i])) for i in keep}
    mu1 = sum(w[i] * y[i] for i in keep if t[i] == 1) \
        / sum(w[i] for i in keep if t[i] == 1)
    mu0 = sum(w[i] * y[i] for i in keep if t[i] == 0) \
        / sum(w[i] for i in keep if t[i] == 0)
    # influence-function SE for Hajek IPW (PS treated as known: conservative-ish)
    p_treat = _mean(t)
    psi = []
    for i in keep:
        if t[i] == 1:
            psi.append((y[i] - mu1) / ps[i] / p_treat * p_treat)
        else:
            psi.append(-(y[i] - mu0) / (1 - ps[i]) / (1 - p_treat)
                       * (1 - p_treat))
    # simpler: sandwich via weighted residuals scaled by arm weight sums
    n = len(keep)
    var_mu1 = sum((w[i] * (y[i] - mu1)) ** 2 for i in keep if t[i] == 1) \
        / sum(w[i] for i in keep if t[i] == 1) ** 2
    var_mu0 = sum((w[i] * (y[i] - mu0)) ** 2 for i in keep if t[i] == 0) \
        / sum(w[i] for i in keep if t[i] == 0) ** 2
    se_ipw = math.sqrt(var_mu1 + var_mu0)
    z = _z_ppf(1 - alpha / 2)
    w_full = [w.get(i, 0.0) for i in range(len(t))]
    smd_before = _smd(X, t)
    smd_after = _smd([X[i] for i in keep], [t[i] for i in keep],
                     [w[i] for i in keep])
    return _clean({
        "propensity_model": {"converged": model["converged"],
                             "coefficients_standardised":
                                 dict(zip(["intercept"] + names,
                                          model["beta_std"])),
                             "ps_range_treated": [min(ps[i] for i in treated),
                                                  max(ps[i] for i in treated)],
                             "ps_range_control": [min(ps[i] for i in control),
                                                  max(ps[i] for i in control)],
                             "extreme_ps_count":
                                 sum(1 for v in ps if v < 0.01 or v > 0.99),
                             "separation_warning": (
                                 "propensity model shows (quasi-)complete "
                                 "separation / positivity violation: "
                                 "extreme scores or huge coefficients; "
                                 "IPW/matching estimates are unreliable"
                                 if (max(abs(b) for b in model["beta_std"]) > 10
                                     or any(v < 1e-4 or v > 1 - 1e-4
                                            for v in ps)) else None)},
        "matching": matching,
        "ipw": {"estimand": "ATE" if trim == 0 else
                "ATE on trimmed population (estimand changed)",
                "estimate": mu1 - mu0, "se": se_ipw,
                "ci": [mu1 - mu0 - z * se_ipw, mu1 - mu0 + z * se_ipw],
                "mu1": mu1, "mu0": mu0, "trimmed_units": len(t) - n,
                "max_weight": max(w.values())},
        "balance_smd": [{"covariate": names[j], "before": smd_before[j],
                         "after_ipw": smd_after[j]}
                        for j in range(len(names))],
        "balance_warning": (
            "an SMD is infinite (reported as null): a covariate is "
            "constant within each arm but differs between arms, i.e. "
            "maximal imbalance / no overlap on that covariate"
            if any(not math.isfinite(v)
                   for v in smd_before + smd_after) else None),
        "assumptions": _CAUSAL_ASSUMPTIONS})


def causal_aipw(params, ctx):
    X, t, y, names = _causal_inputs(params)
    alpha = _alpha(params)
    n = len(y)
    folds = int(params.get("folds", 5))
    if not 2 <= folds <= 20 or folds > n:
        raise ValidationError("folds must be in [2, min(20,n)]")
    idx = list(range(n))
    random.Random(_seed(params)).shuffle(idx)
    fold_of = {idx[i]: i % folds for i in range(n)}
    psi = [0.0] * n
    mu1_all, mu0_all, ps_all = [0.0] * n, [0.0] * n, [0.0] * n
    for f in range(folds):
        train = [i for i in range(n) if fold_of[i] != f]
        test = [i for i in range(n) if fold_of[i] == f]
        ps_model = _logistic([X[i] for i in train], [t[i] for i in train])
        ps_test = _predict_logistic(ps_model, [X[i] for i in test])
        fits = {}
        for arm in (1.0, 0.0):
            rows = [i for i in train if t[i] == arm]
            if len(rows) <= len(X[0]) + 1:
                raise ValidationError("too few units in an arm for outcome "
                                      "regression")
            fits[arm] = _ols([X[i] for i in rows], [y[i] for i in rows],
                             ridge=1e-8)
        for k, i in enumerate(test):
            ps = min(max(ps_test[k], 1e-6), 1 - 1e-6)
            mu = {}
            for arm in (1.0, 0.0):
                b = fits[arm]["beta"]
                mu[arm] = b[0] + sum(b[j + 1] * X[i][j]
                                     for j in range(len(X[i])))
            ps_all[i], mu1_all[i], mu0_all[i] = ps, mu[1.0], mu[0.0]
            psi[i] = (mu[1.0] - mu[0.0]
                      + t[i] * (y[i] - mu[1.0]) / ps
                      - (1 - t[i]) * (y[i] - mu[0.0]) / (1 - ps))
    ate = _mean(psi)
    se = math.sqrt(_var(psi) / n)
    z = _z_ppf(1 - alpha / 2)
    ipw = _mean([t[i] * y[i] / ps_all[i]
                 - (1 - t[i]) * y[i] / (1 - ps_all[i]) for i in range(n)])
    oreg = _mean([mu1_all[i] - mu0_all[i] for i in range(n)])
    return _clean({
        "estimand": "ATE", "estimate": ate, "se": se,
        "ci": [ate - z * se, ate + z * se],
        "z": ate / se if se else None,
        "p_value": _two_sided_p_from_z(ate / se) if se else None,
        "log_p_value": _log_two_sided_p_from_z(ate / se) if se else None,
        "component_estimates": {"ipw_only": ipw,
                                "outcome_regression_only": oreg,
                                "aipw_doubly_robust": ate},
        "folds": folds, "seed": _seed(params), "n": n,
        "method": "cross-fitted AIPW; logistic PS + linear outcome models; "
                  "influence-function SE",
        "assumptions": _CAUSAL_ASSUMPTIONS + [
            "doubly robust: consistent if EITHER the propensity model OR "
            "the outcome model is correct, not if both are wrong",
            "linear/logistic nuisance models; flexible ML nuisances with "
            "cross-fitting would relax this"]})


def causal_iv(params, ctx):
    y = _arr(params.get("outcome"), "outcome", 6)
    d = _arr(params.get("treatment"), "treatment", 6)
    z_inst = _arr(params.get("instrument"), "instrument", 6)
    n = len(y)
    if len(d) != n or len(z_inst) != n:
        raise ValidationError("outcome/treatment/instrument length mismatch")
    X = _matrix(params["covariates"], "covariates", n_rows=n) \
        if params.get("covariates") is not None else [[] for _ in range(n)]
    names = params.get("covariate_names") or \
        [f"x{j+1}" for j in range(len(X[0]))]
    if len(names) != len(X[0]):
        raise ValidationError("covariate_names length mismatch")
    alpha = _alpha(params)
    # first stage: d ~ z + X ; reduced form y ~ z + X
    ZX = [[z_inst[i]] + X[i] for i in range(n)]
    first = _ols(ZX, d)
    reduced = _ols(ZX, y)
    pi, se_pi = first["beta"][1], first["se"][1]
    # A perfect first stage leaves only floating-point residue in the
    # residuals; its size varies by Python version (exactly zero on
    # 3.12, ~1e-16 relative on 3.10/3.11), so detect it with a relative
    # tolerance rather than se_pi == 0.
    d_scale = max(1.0, max(abs(v) for v in d))
    perfect_first = pi != 0 and max(
        abs(r) for r in first["residuals"]) <= 1e-10 * d_scale
    if perfect_first:
        se_pi = 0.0
        first_F = math.inf  # perfect first stage (serialised as null)
    elif se_pi:
        first_F = (pi / se_pi) ** 2
    else:
        first_F = 0.0  # instrument does not move treatment at all
    # 2SLS: X_hat = [d_hat, X], regress y on it; correct SEs use original d
    d_hat = first["fitted"]
    Dhat = [[d_hat[i]] + X[i] for i in range(n)]
    stage2 = _ols(Dhat, y)
    beta = stage2["beta"]
    Dorig = [[1.0, d[i]] + X[i] for i in range(n)]
    resid = [y[i] - sum(Dorig[i][j] * beta[j] for j in range(len(beta)))
             for i in range(n)]
    # HC1 sandwich: (Dhat'Dhat)^-1 Dhat' diag(e^2) Dhat (Dhat'Dhat)^-1
    Dhat_full = [[1.0] + r for r in Dhat]
    p_dim = len(beta)
    meat = [[sum(resid[i] ** 2 * Dhat_full[i][a] * Dhat_full[i][b]
                 for i in range(n)) for b in range(p_dim)]
            for a in range(p_dim)]
    bread = stage2["xtx_inv"]
    cov = _matmul(_matmul(bread, meat), bread)
    scale = n / max(n - p_dim, 1)
    cov = [[scale * cov[i][j] for j in range(p_dim)] for i in range(p_dim)]
    table = _coef_table({**stage2, "cov": cov},
                        ["intercept", "treatment_LATE"] + list(names),
                        cov=cov, alpha=alpha)
    wald = None
    if set(z_inst) <= {0.0, 1.0} and not X[0]:
        itt_y = _mean([y[i] for i in range(n) if z_inst[i] == 1]) \
            - _mean([y[i] for i in range(n) if z_inst[i] == 0])
        itt_d = _mean([d[i] for i in range(n) if z_inst[i] == 1]) \
            - _mean([d[i] for i in range(n) if z_inst[i] == 0])
        wald = {"itt_outcome": itt_y, "itt_treatment": itt_d,
                "wald_ratio": itt_y / itt_d if itt_d else None}
    return _clean({
        "estimand": "LATE (compliers) under monotonicity; ATE only under "
                    "constant effects",
        "estimate": beta[1], "se_robust_hc1": table[1]["se"],
        "ci": table[1]["ci"], "p_value": table[1]["p_value"],
        "coefficients": table,
        "first_stage": {"coefficient": pi, "se": se_pi, "F": first_F,
                        "partial_r2_note": "F<10: weak instrument; 2SLS "
                                           "biased toward OLS, CIs unreliable"
                        if first_F < 10 else
                        "F>=10 by the conventional rule of thumb"
                        + (" (perfect first stage: F infinite, reported "
                           "as null)" if math.isinf(first_F) else "")},
        "reduced_form_coefficient": reduced["beta"][1],
        "wald": wald, "n": n,
        "assumptions": ["relevance: instrument shifts treatment (first "
                        "stage F reported)",
                        "exclusion: instrument affects outcome ONLY through "
                        "treatment (untestable)",
                        "independence: instrument as-good-as-random given "
                        "covariates",
                        "monotonicity: no defiers (needed for LATE)"]})


def causal_did(params, ctx):
    alpha = _alpha(params)
    if params.get("records") is not None:
        recs = params["records"]
        if not isinstance(recs, list) or len(recs) < 8:
            raise ValidationError("records must be a list of >=8 observations")
        y, treat, post, units = [], [], [], []
        for r in recs:
            try:
                y.append(_num(r["outcome"], "outcome"))
                treat.append(_num(r["group"], "group"))
                post.append(_num(r["period"], "period"))
            except (KeyError, TypeError):
                raise ValidationError("each record needs outcome/group/period")
            units.append(str(r.get("unit", "")))
        if any(units) and not all(units):
            raise ValidationError(
                "unit must be given for every record or none")
        clusters = units if any(units) else None
    else:
        y = _arr(params.get("outcome"), "outcome", 8)
        treat = _arr(params.get("group"), "group", 8)
        post = _arr(params.get("period"), "period", 8)
        clusters = [str(u) for u in params["unit"]] \
            if params.get("unit") is not None else None
        if not (len(y) == len(treat) == len(post)):
            raise ValidationError("outcome/group/period length mismatch")
        if clusters is not None and len(clusters) != len(y):
            raise ValidationError("unit length must match outcome length")
    if any(v not in (0.0, 1.0) for v in treat + post):
        raise ValidationError("group and period must be binary 0/1")
    cells = {}
    for g in (0.0, 1.0):
        for p_ in (0.0, 1.0):
            vals = [y[i] for i in range(len(y))
                    if treat[i] == g and post[i] == p_]
            if not vals:
                raise ValidationError("all four group x period cells required")
            cells[(g, p_)] = {"mean": _mean(vals), "n": len(vals)}
    did_2x2 = ((cells[(1, 1)]["mean"] - cells[(1, 0)]["mean"])
               - (cells[(0, 1)]["mean"] - cells[(0, 0)]["mean"]))
    X = [[treat[i], post[i], treat[i] * post[i]] for i in range(len(y))]
    fit = _ols(X, y)
    cov = _robust_cov(fit, clusters)
    # Cluster-robust inference uses G-1 df (G clusters), not n-p:
    # with few clusters n-p critical values are far too small.
    cluster_df = None
    if clusters:
        g = len(set(clusters))
        if g < 2:
            raise ValidationError(
                "cluster-robust SEs need at least 2 clusters (units)")
        cluster_df = g - 1
    table = _coef_table(fit, ["intercept", "group", "post", "did_ATT"],
                        cov=cov, alpha=alpha, df=cluster_df)
    return _clean({
        "estimand": "ATT under parallel trends",
        "estimate": fit["beta"][3], "estimate_2x2_means": did_2x2,
        "se": table[3]["se"], "ci": table[3]["ci"],
        "p_value": table[3]["p_value"],
        "se_type": "cluster-robust by unit" if clusters else "HC1 robust",
        "inference_df": cluster_df if clusters else fit["dof"],
        "n_clusters": len(set(clusters)) if clusters else None,
        "cells": {f"group{int(g)}_period{int(p)}": v
                  for (g, p), v in cells.items()},
        "coefficients": table, "n": len(y),
        "assumptions": ["parallel trends: treated group would have followed "
                        "the control group's outcome trend absent treatment "
                        "(untestable with 2 periods; inspect pre-trends "
                        "when more periods exist)",
                        "no anticipation of treatment in the pre period",
                        "stable composition / no differential attrition",
                        "SUTVA: control group unaffected by treatment"]})


def causal_sensitivity(params, ctx):
    out = {"assumptions": [
        "E-value: minimum strength (risk-ratio scale) an unmeasured "
        "confounder would need with BOTH treatment and outcome, beyond "
        "measured covariates, to explain away the estimate",
        "Rosenbaum bounds assume matched pairs and a hidden bias that "
        "changes treatment-assignment odds by at most Gamma within pairs"]}
    rr = params.get("risk_ratio")
    if rr is None and params.get("odds_ratio") is not None:
        or_ = _num(params["odds_ratio"], "odds_ratio")
        if or_ <= 0:
            raise ValidationError("odds_ratio must be > 0")
        p0 = _num(params.get("baseline_risk", 0.0), "baseline_risk")
        if not 0 <= p0 < 1:
            raise ValidationError("baseline_risk must lie in [0, 1)")
        rr = or_ / (1 - p0 + p0 * or_) if p0 else math.sqrt(or_)
        out["rr_approx_from_or"] = rr
        out["rr_note"] = ("converted with baseline risk" if p0 else
                          "sqrt(OR) approximation for common outcomes")
    if rr is not None:
        rr = _num(rr, "risk_ratio")
        if rr <= 0:
            raise ValidationError("risk_ratio must be > 0")
        r = rr if rr >= 1 else 1 / rr
        out["e_value"] = r + math.sqrt(r * (r - 1))
        out["risk_ratio"] = rr
        if params.get("ci_limit") is not None:
            lim = _num(params["ci_limit"], "ci_limit")
            if lim <= 0:
                raise ValidationError("ci_limit must be > 0")
            # CI limit closest to the null
            rl = lim if rr >= 1 else 1 / lim
            out["e_value_ci_limit"] = (rl + math.sqrt(rl * (rl - 1))
                                       if rl > 1 else 1.0)
    if params.get("pair_differences") is not None:
        diffs = [d for d in _arr(params["pair_differences"],
                                 "pair_differences", 3) if d != 0]
        if len(diffs) < 3:
            raise ValidationError("need >=3 non-zero pair differences")
        gammas = params.get("gammas") or [1.0, 1.25, 1.5, 2.0, 3.0]
        # sign-score Rosenbaum bound in the direction of the observed effect
        k_pos = sum(1 for d in diffs if d > 0)
        k = max(k_pos, len(diffs) - k_pos)
        rows = []
        for gamma in gammas:
            gamma = _num(gamma, "gamma")
            if gamma < 1:
                raise ValidationError("gamma must be >= 1")
            p_plus = gamma / (1 + gamma)
            # P(Bin(n, p_plus) >= k) = I_{p_plus}(k, n-k+1); the direct
            # comb() sum overflows to OverflowError for n in the
            # thousands, the incomplete-beta form does not.
            n = len(diffs)
            p_upper = _betainc(k, n - k + 1, p_plus) if k > 0 else 1.0
            rows.append({"gamma": gamma, "p_value_upper_bound": p_upper})
        out["rosenbaum_sign_score"] = {
            "pairs": len(diffs), "pairs_in_effect_direction": k,
            "bounds": rows,
            "note": "sign-score version; Wilcoxon signed-rank bounds are "
                    "more powerful but not implemented"}
    if "e_value" not in out and "rosenbaum_sign_score" not in out:
        raise ValidationError("provide risk_ratio/odds_ratio and/or "
                              "pair_differences")
    return _clean(out)


# ---------------------------------------------------------------- time series
def _series(params, min_len=8):
    return _arr(params.get("series"), "series", min_len)


def ts_decompose(params, ctx):
    y = _series(params, 4)
    period = int(params.get("period", 0) or 0)
    if period < 2:
        raise ValidationError("period must be >= 2")
    if len(y) < 2 * period:
        raise ValidationError("need at least 2 full periods")
    model = params.get("model", "additive")
    if model not in ("additive", "multiplicative"):
        raise ValidationError("model must be additive|multiplicative")
    if model == "multiplicative" and any(v <= 0 for v in y):
        raise ValidationError("multiplicative decomposition needs y > 0")
    n = len(y)
    # centred moving average (2 x period MA for even period)
    trend = [None] * n
    half = period // 2
    for i in range(n):
        if period % 2 == 1:
            lo, hi = i - half, i + half
            if lo < 0 or hi >= n:
                continue
            trend[i] = _mean(y[lo:hi + 1])
        else:
            lo, hi = i - half, i + half
            if lo < 0 or hi >= n:
                continue
            trend[i] = (0.5 * y[lo] + sum(y[lo + 1:hi]) + 0.5 * y[hi]) / period
    detrended = [None] * n
    for i in range(n):
        if trend[i] is not None:
            detrended[i] = y[i] - trend[i] if model == "additive" \
                else y[i] / trend[i]
    seasonal_idx = []
    for s in range(period):
        vals = [detrended[i] for i in range(n)
                if i % period == s and detrended[i] is not None]
        seasonal_idx.append(_mean(vals) if vals else
                            (0.0 if model == "additive" else 1.0))
    if model == "additive":
        adj = _mean(seasonal_idx)
        seasonal_idx = [v - adj for v in seasonal_idx]
    else:
        adj = _mean(seasonal_idx)
        seasonal_idx = [v / adj for v in seasonal_idx]
    seasonal = [seasonal_idx[i % period] for i in range(n)]
    remainder = [None] * n
    for i in range(n):
        if trend[i] is not None:
            remainder[i] = y[i] - trend[i] - seasonal[i] \
                if model == "additive" else y[i] / (trend[i] * seasonal[i])
    # strength measures (Wang-Smith-Hyndman), on points with trend defined
    idx = [i for i in range(n) if trend[i] is not None]
    if model == "additive":
        deseason = [y[i] - seasonal[i] for i in idx]
        detrend_r = [trend[i] + remainder[i] for i in idx]
        rem = [remainder[i] for i in idx]
        seas_rem = [seasonal[i] + remainder[i] for i in idx]
    else:
        deseason = [y[i] / seasonal[i] for i in idx]
        detrend_r = [trend[i] * remainder[i] for i in idx]
        rem = [remainder[i] - 1 for i in idx]
        seas_rem = [seasonal[i] * remainder[i] - 1 for i in idx]
    def strength(num_series):
        v_num, v_rem = _var(num_series), _var(rem)
        return max(0.0, 1 - v_rem / v_num) if v_num > 0 else 0.0
    return _clean({
        "model": model, "period": period, "n": n,
        "trend": trend, "seasonal_indices": seasonal_idx,
        "seasonal": seasonal, "remainder": remainder,
        "trend_strength": strength(deseason),
        "seasonal_strength": strength(seas_rem),
        "method": "classical decomposition, centred moving-average trend",
        "assumptions": ["fixed seasonal pattern across years (STL would "
                        "allow evolving seasonality)",
                        "trend undefined at the ends (reported as null)",
                        "remainder assumed irregular; check its ACF"]})


def _acf(y, max_lag):
    n = len(y)
    m = _mean(y)
    denom = sum((v - m) ** 2 for v in y)
    if denom == 0:
        raise ValidationError("series is constant; ACF undefined")
    return [sum((y[t] - m) * (y[t - k] - m) for t in range(k, n)) / denom
            for k in range(max_lag + 1)]


def ts_autocorrelation(params, ctx):
    y = _series(params, 10)
    n = len(y)
    max_lag = int(params.get("max_lag", min(20, n // 3)))
    if not 1 <= max_lag < n:
        raise ValidationError("max_lag must be in [1, n)")
    acf = _acf(y, max_lag)
    # PACF via Durbin-Levinson
    pacf = [1.0]
    phi = []
    for k in range(1, max_lag + 1):
        if k == 1:
            phi = [acf[1]]
        else:
            num = acf[k] - sum(phi[j] * acf[k - 1 - j] for j in range(k - 1))
            den = 1 - sum(phi[j] * acf[j + 1] for j in range(k - 1))
            phi_kk = num / den if den else 0.0
            phi = [phi[j] - phi_kk * phi[k - 2 - j] for j in range(k - 1)] \
                + [phi_kk]
        pacf.append(phi[-1])
    # Ljung-Box
    Q = n * (n + 2) * sum(acf[k] ** 2 / (n - k)
                          for k in range(1, max_lag + 1))
    band = _z_ppf(0.975) / math.sqrt(n)
    return _clean({
        "n": n, "max_lag": max_lag,
        "acf": acf[1:], "pacf": pacf[1:],
        "white_noise_band_95": band,
        "significant_acf_lags": [k for k in range(1, max_lag + 1)
                                 if abs(acf[k]) > band],
        "significant_pacf_lags": [k for k in range(1, max_lag + 1)
                                  if abs(pacf[k]) > band],
        "ljung_box": {"Q": Q, "df": max_lag,
                      "p_value": _chi2_sf(Q, max_lag),
                          "log_p_value": _log_chi2_sf(Q, max_lag)},
        "assumptions": ["ACF uses the biased (divide-by-n) estimator, "
                        "standard for correlograms",
                        "white-noise band is pointwise, not simultaneous",
                        "Ljung-Box df not adjusted for fitted ARMA params"]})


_ADF_CRIT = {  # MacKinnon asymptotic critical values
    "none": {0.01: -2.58, 0.05: -1.95, 0.10: -1.62},
    "constant": {0.01: -3.43, 0.05: -2.86, 0.10: -2.57},
    "trend": {0.01: -3.96, 0.05: -3.41, 0.10: -3.12}}
_KPSS_CRIT = {
    "level": {0.10: 0.347, 0.05: 0.463, 0.025: 0.574, 0.01: 0.739},
    "trend": {0.10: 0.119, 0.05: 0.146, 0.025: 0.176, 0.01: 0.216}}


def ts_stationarity(params, ctx):
    y = _series(params, 20)
    if _var(y) == 0:
        raise ValidationError(
            "series is constant; unit-root/stationarity tests are "
            "undefined (zero variance), not evidence of stationarity")
    test = params.get("test", "adf")
    n = len(y)
    if test == "adf":
        regression = params.get("regression", "constant")
        if regression not in _ADF_CRIT:
            raise ValidationError("regression must be none|constant|trend")
        lags = params.get("lags")
        if lags is None:  # Schwert rule
            lags = int(12 * (n / 100) ** 0.25)
        lags = int(lags)
        if lags < 0 or n - lags < 10:
            raise ValidationError("lags too large for series length")
        rows, target = [], []
        for t in range(lags + 1, n):
            row = []
            if regression in ("constant", "trend"):
                row.append(1.0)
            if regression == "trend":
                row.append(float(t))
            row.append(y[t - 1])
            row += [y[t - j] - y[t - j - 1] for j in range(1, lags + 1)]
            rows.append(row)
            target.append(y[t] - y[t - 1])
        fit = _ols(rows, target, intercept=False)
        gamma_idx = {"none": 0, "constant": 1, "trend": 2}[regression]
        stat = fit["t"][gamma_idx]
        crit = _ADF_CRIT[regression]
        return _clean({
            "test": "Augmented Dickey-Fuller", "statistic": stat,
            "gamma": fit["beta"][gamma_idx], "lags": lags,
            "regression": regression, "n_used": len(target),
            "critical_values": {str(k): v for k, v in crit.items()},
            "reject_unit_root_at": [lvl for lvl, cv in crit.items()
                                    if stat < cv],
            "conclusion": "reject unit root (evidence of stationarity)"
            if stat < crit[0.05] else
            "cannot reject unit root (consistent with non-stationarity; "
            "also low power against near-unit-root alternatives)",
            "assumptions": ["null: unit root; alternative: stationary",
                            "critical values are MacKinnon asymptotic; "
                            "finite-sample values differ slightly",
                            "lag length by Schwert rule unless supplied; "
                            "structural breaks bias ADF toward non-rejection"]})
    if test == "kpss":
        kind = params.get("regression", "level")
        if kind not in _KPSS_CRIT:
            raise ValidationError("regression must be level|trend for KPSS")
        if kind == "level":
            resid = [v - _mean(y) for v in y]
        else:
            fit = _ols([[float(t)] for t in range(n)], y)
            resid = fit["residuals"]
        lags = params.get("lags")
        if lags is None:
            lags = int(4 * (n / 100) ** 0.25)
        lags = int(lags)
        if lags < 0 or lags >= n:
            raise ValidationError("KPSS lags must satisfy 0 <= lags < n")
        # Bartlett long-run variance
        gamma0 = sum(r ** 2 for r in resid) / n
        lrv = gamma0
        for j in range(1, lags + 1):
            cov_j = sum(resid[t] * resid[t - j] for t in range(j, n)) / n
            lrv += 2 * (1 - j / (lags + 1)) * cov_j
        if lrv <= 0:
            raise ExecutionError("non-positive long-run variance estimate",
                                 code="lrv")
        partial, s = [], 0.0
        for r in resid:
            s += r
            partial.append(s)
        stat = sum(v ** 2 for v in partial) / (n ** 2 * lrv)
        crit = _KPSS_CRIT[kind]
        return _clean({
            "test": "KPSS", "statistic": stat, "lags": lags, "kind": kind,
            "critical_values": {str(k): v for k, v in crit.items()},
            "reject_stationarity_at": [lvl for lvl, cv in crit.items()
                                       if stat > cv],
            "conclusion": "reject stationarity" if stat > crit[0.05]
            else "cannot reject stationarity",
            "assumptions": ["null: (trend-)stationary — opposite of ADF; "
                            "running both is informative",
                            "Bartlett kernel long-run variance; result is "
                            "sensitive to lag truncation"]})
    raise ValidationError("test must be adf|kpss")


def _ses_fit(y, alpha):
    level = y[0]
    sse = 0.0
    for t in range(1, len(y)):
        sse += (y[t] - level) ** 2
        level = alpha * y[t] + (1 - alpha) * level
    return level, sse


def _holt_fit(y, alpha, beta):
    level, trend = y[0], y[1] - y[0]
    sse = 0.0
    for t in range(1, len(y)):
        pred = level + trend
        sse += (y[t] - pred) ** 2
        new_level = alpha * y[t] + (1 - alpha) * pred
        trend = beta * (new_level - level) + (1 - beta) * trend
        level = new_level
    return level, trend, sse


def _forecast_core(y, method, horizon, params):
    n = len(y)
    alpha_level = _alpha(params)
    z = _z_ppf(1 - alpha_level / 2)
    if method == "naive":
        point = [y[-1]] * horizon
        resid = [y[t] - y[t - 1] for t in range(1, n)]
        sigma = math.sqrt(_mean([r ** 2 for r in resid]))
        half = [z * sigma * math.sqrt(h) for h in range(1, horizon + 1)]
        info = {}
    elif method == "mean":
        point = [_mean(y)] * horizon
        sigma = math.sqrt(_var(y))
        half = [z * sigma * math.sqrt(1 + 1 / n)] * horizon
        info = {}
    elif method == "drift":
        slope = (y[-1] - y[0]) / (n - 1)
        point = [y[-1] + slope * h for h in range(1, horizon + 1)]
        resid = [y[t] - y[t - 1] - slope for t in range(1, n)]
        sigma = math.sqrt(_mean([r ** 2 for r in resid]))
        half = [z * sigma * math.sqrt(h * (1 + h / (n - 1)))
                for h in range(1, horizon + 1)]
        info = {"drift_per_step": slope}
    elif method == "ses":
        a = params.get("alpha_smooth")
        if a is None:
            grid = [i / 100 for i in range(1, 100)]
            a = min(grid, key=lambda v: _ses_fit(y, v)[1])
        a = _num(a, "alpha_smooth")
        if not 0 < a <= 1:
            raise ValidationError("alpha_smooth must be in (0,1]")
        level, sse = _ses_fit(y, a)
        sigma = math.sqrt(sse / max(n - 2, 1))
        point = [level] * horizon
        half = [z * sigma * math.sqrt(1 + (h - 1) * a ** 2)
                for h in range(1, horizon + 1)]
        info = {"alpha_smooth": a, "level": level}
    elif method == "holt":
        a, b = params.get("alpha_smooth"), params.get("beta_smooth")
        if a is None or b is None:
            best = min(((i / 20, j / 20) for i in range(1, 20)
                        for j in range(1, 20)),
                       key=lambda ab: _holt_fit(y, ab[0], ab[1])[2])
            a, b = best
        a, b = _num(a, "alpha_smooth"), _num(b, "beta_smooth")
        if not (0 < a <= 1 and 0 < b <= 1):
            raise ValidationError("smoothing parameters must be in (0,1]")
        level, trend, sse = _holt_fit(y, a, b)
        sigma = math.sqrt(sse / max(n - 3, 1))
        point = [level + trend * h for h in range(1, horizon + 1)]
        half = [z * sigma * math.sqrt(
            h * (1 + a * b * (h - 1) + a ** 2 * h * (2 * h - 1) / 6
                 + a * b * h * (h - 1) / 2))
            for h in range(1, horizon + 1)]
        info = {"alpha_smooth": a, "beta_smooth": b,
                "level": level, "trend": trend}
    elif method == "ar":
        max_p = int(params.get("max_order", 5))
        if max_p < 0:
            raise ValidationError("max_order must be >= 0")
        order = params.get("order")
        candidates = [int(order)] if order is not None \
            else list(range(0, max_p + 1))
        valid = [p_ for p_ in candidates
                 if p_ >= 0 and n - p_ > p_ + 2]
        if not valid:
            raise ValidationError("series too short for requested AR order")
        # AIC values are only comparable on a COMMON estimation sample:
        # fitting order p on n-p points and order 0 on n points (the old
        # behaviour) compares likelihoods over different data. Select on
        # t >= max(valid), then refit the winner on its full sample.
        start = max(valid) if order is None else valid[0]
        target_c = y[start:]
        m_c = len(target_c)

        def _ar_fit(p_, start_):
            if p_ == 0:
                mu = _mean(y[start_:])
                rss = sum((v - mu) ** 2 for v in y[start_:])
                return [mu], rss
            X = [[y[t - j - 1] for j in range(p_)]
                 for t in range(start_, n)]
            fit = _ols(X, y[start_:])
            return fit["beta"], fit["sigma2"] * fit["dof"]

        best = None
        for p_ in valid:
            try:
                _, rss = _ar_fit(p_, start)
            except ExecutionError:
                if order is not None:
                    raise
                # Singular candidate order (e.g. the series obeys an
                # exact lower-order recurrence): exclude it from
                # selection instead of failing the whole forecast.
                continue
            if rss <= 0:
                aic = -math.inf  # perfect fit on the common sample
            else:
                aic = m_c * math.log(rss / m_c) + 2 * (p_ + 1)
            if best is None or aic < best[0]:
                best = (aic, p_)
        aic_best, p_ = best
        beta, rss_full = _ar_fit(p_, p_)
        m_full = n - p_
        sigma = math.sqrt(rss_full / max(m_full - p_ - 1, 1))
        history = list(y)
        point = []
        for h in range(horizon):
            if p_ == 0:
                nxt = beta[0]
            else:
                nxt = beta[0] + sum(beta[j + 1] * history[-1 - j]
                                    for j in range(p_))
            point.append(nxt)
            history.append(nxt)
        # psi-weights for forecast-error variance
        psi = [1.0]
        for j in range(1, horizon):
            psi.append(sum(beta[k + 1] * psi[j - k - 1]
                           for k in range(min(p_, j))) if p_ else 0.0)
        half = []
        cum = 0.0
        for h in range(horizon):
            cum += psi[h] ** 2
            half.append(z * sigma * math.sqrt(cum))
        info = {"order": p_, "coefficients": beta, "aic": aic_best,
                "aic_common_sample_n": m_c,
                "aic_note": "orders compared by AIC on a common "
                            "estimation sample; winner refit on its "
                            "full sample"}
    else:
        raise ValidationError("method must be naive|mean|drift|ses|holt|ar")
    return point, half, sigma, info


def ts_forecast(params, ctx):
    y = _series(params, 5)
    horizon = int(params.get("horizon", 10))
    if not 1 <= horizon <= 1000:
        raise ValidationError("horizon must be in [1,1000]")
    method = params.get("method", "ses")
    point, half, sigma, info = _forecast_core(y, method, horizon, params)
    return _clean({
        "method": method, "horizon": horizon, "n": len(y),
        "point_forecast": point,
        "prediction_interval": [[point[h] - half[h], point[h] + half[h]]
                                for h in range(horizon)],
        "interval_level": 1 - _alpha(params), "residual_sigma": sigma,
        **info,
        "assumptions": ["intervals assume Gaussian innovations and known "
                        "parameters (parameter uncertainty ignored, so "
                        "intervals are slightly narrow)",
                        "no seasonality in these methods; deseasonalise "
                        "first or the forecast will miss seasonal swings",
                        "AR estimated by OLS (conditional MLE)"]})


def ts_change_points(params, ctx):
    y = _series(params, 10)
    n = len(y)
    min_seg = int(params.get("min_segment", 5))
    if min_seg < 2 or 2 * min_seg > n:
        raise ValidationError("min_segment incompatible with series length")
    # robust sigma from first differences
    diffs = [y[t] - y[t - 1] for t in range(1, n)]
    mad = statistics.median([abs(d - statistics.median(diffs)) for d in diffs])
    sigma = 1.4826 * mad / math.sqrt(2) if mad > 0 else \
        math.sqrt(_var(diffs) / 2)
    penalty_factor = _num(params.get("penalty_factor", 2.0),
                          "penalty_factor")
    if penalty_factor < 0:
        raise ValidationError("penalty_factor must be >= 0")
    penalty = penalty_factor * math.log(n) * sigma ** 2
    # Centre before prefix sums: segment SSE is shift-invariant, but
    # sum(y^2) - sum(y)^2/m catastrophically cancels for a large mean
    # offset (e.g. y ~ 1e9 with unit shifts: the shift vanished).
    centre = statistics.median(y)
    prefix = [0.0]
    prefix2 = [0.0]
    for v in (v - centre for v in y):
        prefix.append(prefix[-1] + v)
        prefix2.append(prefix2[-1] + v * v)

    def sse(a, b):  # segment y[a:b]
        m = b - a
        s = prefix[b] - prefix[a]
        return (prefix2[b] - prefix2[a]) - s * s / m

    points = []

    def segment(a, b):
        best_gain, best_t = penalty, None
        base = sse(a, b)
        for t in range(a + min_seg, b - min_seg + 1):
            gain = base - sse(a, t) - sse(t, b)
            if gain > best_gain:
                best_gain, best_t = gain, t
        if best_t is not None:
            points.append(best_t)
            segment(a, best_t)
            segment(best_t, b)

    segment(0, n)
    points.sort()
    bounds = [0] + points + [n]
    segments = [{"start": bounds[i], "end": bounds[i + 1],
                 "mean": _mean(y[bounds[i]:bounds[i + 1]]),
                 "n": bounds[i + 1] - bounds[i]}
                for i in range(len(bounds) - 1)]
    return _clean({
        "change_points": points, "segments": segments, "n": n,
        "sigma_estimate": sigma, "penalty": penalty,
        "method": "binary segmentation on mean shifts, BIC-type penalty "
                  "(2 log n * sigma^2), sigma from MAD of differences",
        "assumptions": ["piecewise-constant mean, constant variance; "
                        "variance changes are not detected",
                        "penalty_factor trades false positives vs missed "
                        "shifts; inspect segment means, not just count",
                        "autocorrelated noise inflates false detections"]})


def ts_cross_validation(params, ctx):
    y = _series(params, 12)
    n = len(y)
    initial = int(params.get("initial_train", max(8, n // 2)))
    horizon = int(params.get("horizon", 1))
    step = int(params.get("step", 1))
    method = params.get("method", "naive")
    if initial < 5 or initial + horizon > n or horizon < 1 or step < 1:
        raise ValidationError("initial_train/horizon/step incompatible "
                              "with series length")
    origins = []
    errs_by_h = defaultdict(list)
    origin = initial
    while origin + horizon <= n:
        point, _, _, _ = _forecast_core(y[:origin], method, horizon, params)
        actual = y[origin:origin + horizon]
        errs = [actual[h] - point[h] for h in range(horizon)]
        for h, e in enumerate(errs):
            errs_by_h[h + 1].append(e)
        origins.append({"train_end": origin, "forecast": point,
                         "actual": actual, "errors": errs})
        origin += step
    if not origins:
        raise ValidationError("no valid forecast origins")
    all_errs = [e for o in origins for e in o["errors"]]
    # MASE denominator: in-sample naive MAE on first training window
    naive_mae = _mean([abs(y[t] - y[t - 1]) for t in range(1, initial)])
    return _clean({
        "method": method, "origins": origins, "n_origins": len(origins),
        "horizon": horizon,
        "rmse": math.sqrt(_mean([e ** 2 for e in all_errs])),
        "mae": _mean([abs(e) for e in all_errs]),
        "bias": _mean(all_errs),
        "mase": _mean([abs(e) for e in all_errs]) / naive_mae
        if naive_mae else None,
        "rmse_by_horizon": {str(h): math.sqrt(_mean([e ** 2 for e in v]))
                            for h, v in sorted(errs_by_h.items())},
        "assumptions": ["expanding window; model refit at each origin, "
                        "never trained on the future",
                        "MASE < 1 beats in-sample naive one-step forecasts"]})


def ts_leakage_check(params, ctx):
    findings = []
    pred_time = params.get("prediction_time")
    target = _arr(params["target"], "target") \
        if params.get("target") is not None else None
    target_name = str(params.get("target_name", "target")).lower()
    features = params.get("features")
    if not isinstance(features, list) or not features:
        raise ValidationError("features must be a non-empty array of objects")
    seen_values = {}
    for f in features:
        if not isinstance(f, dict) or "name" not in f:
            raise ValidationError("each feature needs a name")
        name = str(f["name"])
        if pred_time is not None and f.get("available_at") is not None:
            if _num(f["available_at"], "available_at") > _num(pred_time,
                                                              "prediction_time"):
                findings.append({"feature": name, "severity": "critical",
                                 "issue": "available_at is after "
                                          "prediction_time (future leakage)"})
        if target_name in name.lower() and name.lower() != target_name:
            findings.append({"feature": name, "severity": "warning",
                             "issue": "name contains the target name; check "
                                      "it is not target-derived"})
        if f.get("values") is not None:
            vals = _arr(f["values"], f"{name}.values")
            if len(set(vals)) == 1:
                findings.append({"feature": name, "severity": "warning",
                                 "issue": "constant feature"})
            key = tuple(vals)
            if key in seen_values:
                findings.append({"feature": name, "severity": "warning",
                                 "issue": f"identical to feature "
                                          f"{seen_values[key]}"})
            seen_values[key] = name
            if target is not None and len(vals) == len(target):
                if vals == target:
                    findings.append({"feature": name, "severity": "critical",
                                     "issue": "feature equals the target"})
                elif len(set(vals)) > 1 and len(set(target)) > 1:
                    mv, mt = _mean(vals), _mean(target)
                    cov = sum((a - mv) * (b - mt)
                              for a, b in zip(vals, target))
                    denom = math.sqrt(sum((a - mv) ** 2 for a in vals)
                                      * sum((b - mt) ** 2 for b in target))
                    corr = cov / denom if denom else 0.0
                    if abs(corr) >= 0.999:
                        findings.append({
                            "feature": name, "severity": "critical",
                            "issue": f"|corr| with target = {abs(corr):.4f} "
                                     "(near-perfect proxy / leakage)"})
                    elif abs(corr) >= 0.95:
                        findings.append({
                            "feature": name, "severity": "warning",
                            "issue": f"|corr| with target = {abs(corr):.4f}; "
                                     "verify it is legitimately known at "
                                     "prediction time"})
    train_ids, test_ids = params.get("train_ids"), params.get("test_ids")
    if train_ids is not None and test_ids is not None:
        overlap = set(map(str, train_ids)) & set(map(str, test_ids))
        if overlap:
            findings.append({"feature": None, "severity": "critical",
                             "issue": f"{len(overlap)} unit ids appear in "
                                      "both train and test"})
    train_ts, test_ts = params.get("train_timestamps"), \
        params.get("test_timestamps")
    if train_ts is not None and test_ts is not None:
        if min(_arr(test_ts, "test_timestamps")) \
                <= max(_arr(train_ts, "train_timestamps")):
            findings.append({"feature": None, "severity": "critical",
                             "issue": "test timestamps overlap/precede train "
                                      "timestamps (temporal leakage)"})
    critical = sum(1 for f in findings if f["severity"] == "critical")
    return {"findings": findings, "critical_count": critical,
            "warning_count": len(findings) - critical,
            "verdict": "leakage detected" if critical else
                       "no leakage detected by these checks",
            "assumptions": ["checks are necessary, not sufficient: leakage "
                            "through preprocessing fit on all data, target "
                            "encoding, or duplicate near-identical rows "
                            "needs pipeline-level review"]}


# ---------------------------------------------------------------- sensitivity
def sensitivity_sobol(params, ctx):
    bounds = params.get("bounds")
    if not isinstance(bounds, dict) or not bounds:
        raise ValidationError("bounds must be {variable: [low, high]}")
    variables = list(bounds)
    if len(variables) > 30:
        raise ValidationError("at most 30 variables")
    lo_hi = []
    for v in variables:
        b = bounds[v]
        if not (isinstance(b, list) and len(b) == 2):
            raise ValidationError(f"bounds[{v}] must be [low, high]")
        lo, hi = _num(b[0], "low"), _num(b[1], "high")
        if hi <= lo:
            raise ValidationError(f"bounds[{v}] high must exceed low")
        lo_hi.append((lo, hi))
    N = int(params.get("base_samples", 1024))
    if not 64 <= N <= 65536:
        raise ValidationError("base_samples must be in [64, 65536]")
    f = compile_expr(params["expression"], variables=tuple(variables))
    rng = random.Random(_seed(params))
    k = len(variables)
    sampling = str(params.get("sampling", "random")).lower()
    if sampling not in ("random", "halton"):
        raise ValidationError("sampling must be 'random' or 'halton'")

    def sample(offset=0):
        if sampling == "halton":
            # A and B must be independent: disjoint prime bases plus a
            # seeded Cranley-Patterson rotation per dimension.  (A plain
            # index offset makes B a near-copy of A in base 2 -- caught
            # by the Ishigami validation, S1(x1) collapsed to 0.)
            primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43,
                      47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103,
                      107, 109, 113]

            def halton(index, base):
                result, denom = 0.0, 1.0
                while index > 0:
                    denom *= base
                    result += (index % base) / denom
                    index //= base
                return result
            base_idx = 0 if offset == 0 else k
            shifts = [rng.random() for _ in range(k)]
            return [[lo + ((halton(i + 1, primes[base_idx + j])
                            + shifts[j]) % 1.0) * (hi - lo)
                     for j, (lo, hi) in enumerate(lo_hi)]
                    for i in range(N)]
        return [[lo + rng.random() * (hi - lo) for lo, hi in lo_hi]
                for _ in range(N)]

    A, B = sample(0), sample(N)

    def evaluate(rows):
        out = []
        for row in rows:
            try:
                out.append(f(**dict(zip(variables, row))))
            except (ValueError, ZeroDivisionError, OverflowError) as e:
                raise ExecutionError(f"expression undefined in bounds: {e}",
                                     code="domain")
        return out

    YA, YB = evaluate(A), evaluate(B)
    YAB = []
    for j in range(k):
        rows = [A[i][:j] + [B[i][j]] + A[i][j + 1:] for i in range(N)]
        YAB.append(evaluate(rows))
    second_order = bool(params.get("calc_second_order", False))
    YBA = []
    if second_order:
        if k < 2:
            raise ValidationError("second-order indices need >= 2 variables")
        for j in range(k):
            rows = [B[i][:j] + [A[i][j]] + B[i][j + 1:] for i in range(N)]
            YBA.append(evaluate(rows))
    var_y = _var(YA + YB)
    if var_y == 0:
        raise ExecutionError("output variance is zero over the bounds",
                             code="zero_variance")

    def indices(idxs):
        ya = [YA[i] for i in idxs]
        yb = [YB[i] for i in idxs]
        v = _var(ya + yb)
        s1, st = [], []
        for j in range(k):
            yab = [YAB[j][i] for i in idxs]
            # Saltelli et al. (2010) first-order; Jansen total-order
            s1.append(_mean([yb[i] * (yab[i] - ya[i])
                             for i in range(len(idxs))]) / v)
            st.append(_mean([(ya[i] - yab[i]) ** 2
                             for i in range(len(idxs))]) / (2 * v))
        return s1, st

    s1, st = indices(list(range(N)))
    boot = int(params.get("bootstrap", 200))
    ci_s1, ci_st, se_s1, se_st = None, None, None, None
    if boot > 0:
        if boot > 2000:
            raise ValidationError("bootstrap must be <= 2000")
        bs1 = [[] for _ in range(k)]
        bst = [[] for _ in range(k)]
        for _ in range(boot):
            idxs = [rng.randrange(N) for _ in range(N)]
            b1, bt = indices(idxs)
            for j in range(k):
                bs1[j].append(b1[j])
                bst[j].append(bt[j])
        ci_s1 = [[_quantile(sorted(bs1[j]), 0.025),
                  _quantile(sorted(bs1[j]), 0.975)] for j in range(k)]
        ci_st = [[_quantile(sorted(bst[j]), 0.025),
                  _quantile(sorted(bst[j]), 0.975)] for j in range(k)]
        se_s1 = [math.sqrt(_var(bs1[j])) if boot > 1 else 0.0
                 for j in range(k)]
        se_st = [math.sqrt(_var(bst[j])) if boot > 1 else 0.0
                 for j in range(k)]
    rows = [{"variable": variables[j], "S1": s1[j], "ST": st[j],
             "S1_ci_95": ci_s1[j] if ci_s1 else None,
             "ST_ci_95": ci_st[j] if ci_st else None,
             "S1_sampling_se": se_s1[j] if se_s1 else None,
             "ST_sampling_se": se_st[j] if se_st else None,
             "raw_unclipped": True,
             "negative_S1_is_sampling_noise": bool(s1[j] < 0),
             "interaction_share": st[j] - s1[j]} for j in range(k)]
    rows.sort(key=lambda r: -r["ST"])
    # convergence: nested prefixes of the same sample (no extra evals)
    convergence = []
    for frac in (0.25, 0.5, 1.0):
        m = max(16, int(N * frac))
        c1, ct = indices(list(range(m)))
        convergence.append({
            "base_samples": m,
            "S1": {variables[j]: c1[j] for j in range(k)},
            "ST": {variables[j]: ct[j] for j in range(k)},
            "max_abs_change_vs_full": max(
                [abs(c1[j] - s1[j]) for j in range(k)]
                + [abs(ct[j] - st[j]) for j in range(k)]) if frac < 1 else 0.0})
    out = {
        "indices_ranked_by_total": rows,
        "sum_S1": sum(s1), "sum_ST": sum(st),
        "output_variance": var_y,
        "base_samples": N,
        "model_evaluations": N * (k + 2) + (N * k if second_order else 0),
        "seed": _seed(params), "sampling": sampling,
        "convergence_nested_prefixes": convergence,
        "plausibility_warnings": (
            ["some raw indices lie outside [0,1]: sampling error is "
             "large relative to the index; increase base_samples or use "
             "sampling='halton' before interpreting"]
            if any(not 0 <= v <= 1 for v in s1 + st) else []),
        "method": "Saltelli sampling; S1 Saltelli-2010 estimator, "
                  "ST Jansen estimator; bootstrap CIs/SEs over sample rows; "
                  "indices reported raw and unclipped",
        "assumptions": ["inputs independent and uniform over bounds; "
                        "correlated inputs need a different decomposition",
                        "small negative S1 values are Monte Carlo noise "
                        "around zero, reported unclipped",
                        "increase base_samples until CIs are narrow enough "
                        "for the decision at hand",
                        "Halton sampling is deterministic quasi-random; "
                        "bootstrap SEs then describe row-resampling "
                        "variability, not QMC error"]}
    if second_order:
        # Saltelli et al. (2010): Sij = [mean(YBA_i * YAB_j) - f0^2]/V - S1_i - S1_j
        f0_sq = _mean(YA) * _mean(YB)
        s2 = {}
        for i in range(k):
            for j in range(i + 1, k):
                vij = _mean([YBA[i][t] * YAB[j][t] for t in range(N)])
                s2[f"{variables[i]}:{variables[j]}"] = \
                    (vij - f0_sq) / var_y - s1[i] - s1[j]
        out["S2_second_order_raw_unclipped"] = s2
    return _clean(out)


def sensitivity_convergence(params, ctx):
    hs = _arr(params.get("step_sizes"), "step_sizes", 3)
    vals = _arr(params.get("values"), "values", 3)
    if len(hs) != len(vals):
        raise ValidationError("step_sizes/values length mismatch")
    if any(h <= 0 for h in hs):
        raise ValidationError("step sizes must be > 0")
    pairs = sorted(zip(hs, vals), reverse=True)  # coarse -> fine
    hs = [p[0] for p in pairs]
    vals = [p[1] for p in pairs]
    exact = params.get("exact_value")
    out = {"step_sizes_coarse_to_fine": hs, "values": vals}
    if exact is not None:
        exact = _num(exact, "exact_value")
        errors = [abs(v - exact) for v in vals]
        out["errors"] = errors
        pts = [(math.log(h), math.log(e)) for h, e in zip(hs, errors) if e > 0]
        if len(pts) >= 2:
            fit = _ols([[p[0]] for p in pts], [p[1] for p in pts])
            out["observed_order"] = fit["beta"][1]
            out["order_method"] = "least-squares slope of log(error) vs log(h)"
        out["exact_value"] = exact
        return _clean({**out, "assumptions": [
            "errors in the asymptotic range (h small enough); a slope far "
            "from the formal order signals pre-asymptotic behaviour or bugs"]})
    # Richardson from the three finest, assuming (near-)constant ratio
    h1, h2, h3 = hs[-3], hs[-2], hs[-1]
    f1, f2, f3 = vals[-3], vals[-2], vals[-1]
    r21, r32 = h1 / h2, h2 / h3
    e21, e32 = f2 - f1, f3 - f2
    if e32 == 0:
        raise ExecutionError("finest two values identical; order undefined",
                             code="converged_exactly")
    R = e32 / e21 if e21 else None
    # solve (r32^p - 1)/(r21^p - 1) * ... via bisection on p using
    # e21/e32 = (h1^p - h2^p)/(h2^p - h3^p)
    target = e21 / e32
    if target <= 0:
        out.update({"convergence_ratio_R": R,
                    "behaviour": "oscillatory convergence (sign changes); "
                                 "Richardson order not defined",
                    "finest_value": f3})
        return _clean(out)

    def ratio(p):
        return (h1 ** p - h2 ** p) / (h2 ** p - h3 ** p)

    lo, hi = 1e-6, 50.0
    if not (ratio(lo) <= target <= ratio(hi) or ratio(hi) <= target <= ratio(lo)):
        raise ExecutionError("cannot solve for observed order from these "
                             "values (not in asymptotic range?)",
                             code="no_order")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if (ratio(mid) - target) * (ratio(lo) - target) <= 0:
            hi = mid
        else:
            lo = mid
    p_order = 0.5 * (lo + hi)
    extrapolated = f3 + (f3 - f2) / (r32 ** p_order - 1)
    rel_err = abs((f3 - f2) / f3) if f3 else None
    gci = 1.25 * rel_err / (r32 ** p_order - 1) if rel_err is not None else None
    out.update({
        "convergence_ratio_R": R,
        "behaviour": "monotonic convergence" if R is not None and 0 < R < 1
                     else "check: R outside (0,1)",
        "observed_order": p_order,
        "richardson_extrapolated": extrapolated,
        "estimated_error_finest": abs(extrapolated - f3),
        "gci_fine_pct": 100 * gci if gci is not None else None,
        "refinement_ratios": [r21, r32],
        "assumptions": ["asymptotic range: error ~ C h^p with constant C",
                        "GCI uses safety factor 1.25 (3+ grids, ASME/Celik)",
                        "compare observed vs formal order; large mismatch "
                        "means pre-asymptotic grids or implementation error"]})
    return _clean(out)


# ---------------------------------------------------------------- DOE
def _arms(params):
    arms = params.get("arms")
    if not isinstance(arms, list) or len(arms) < 2:
        raise ValidationError("arms must list at least two arm names")
    ratios = params.get("allocation_ratios") or [1] * len(arms)
    if len(ratios) != len(arms) or any(
            not isinstance(r, int) or r < 1 for r in ratios):
        raise ValidationError("allocation_ratios must be positive integers "
                              "matching arms")
    return [str(a) for a in arms], ratios


def _block_sequence(arms, ratios, count, rng):
    """Permuted-block sequence of length count honouring ratios as closely
    as possible."""
    block = []
    for arm, r in zip(arms, ratios):
        block += [arm] * r
    seq = []
    while len(seq) < count:
        b = block[:]
        rng.shuffle(b)
        seq += b
    return seq[:count]


def doe_randomization(params, ctx):
    arms, ratios = _arms(params)
    rng = random.Random(_seed(params))
    units = params.get("units")
    strata = params.get("strata")
    if units is None:
        n = int(params.get("n_units", 0) or 0)
        if n < len(arms):
            raise ValidationError("provide units or n_units >= len(arms)")
        units = [f"unit_{i+1}" for i in range(n)]
    units = [str(u) for u in units]
    if len(set(units)) != len(units):
        raise ValidationError("unit ids must be unique")
    allocation = {}
    if strata is not None:
        if not isinstance(strata, dict):
            raise ValidationError("strata must be {unit: stratum}")
        by = defaultdict(list)
        for u in units:
            if u not in strata:
                raise ValidationError(f"unit {u} missing from strata")
            by[str(strata[u])].append(u)
        for stratum, members in sorted(by.items()):
            shuffled = members[:]
            rng.shuffle(shuffled)
            seq = _block_sequence(arms, ratios, len(members), rng)
            for u, arm in zip(shuffled, seq):
                allocation[u] = {"arm": arm, "stratum": stratum}
    else:
        shuffled = units[:]
        rng.shuffle(shuffled)
        seq = _block_sequence(arms, ratios, len(units), rng)
        for u, arm in zip(shuffled, seq):
            allocation[u] = {"arm": arm}
    counts = defaultdict(int)
    for v in allocation.values():
        counts[v["arm"]] += 1
    return {"allocation": allocation, "counts": dict(counts),
            "arms": arms, "allocation_ratios": ratios, "seed": _seed(params),
            "method": "permuted-block randomisation"
                      + (" within strata" if strata else ""),
            "assumptions": ["record the seed and allocation before enrolment; "
                            "conceal allocation from recruiters",
                            "permuted blocks guarantee near-balance but are "
                            "partly predictable at block ends"]}


def doe_blocking(params, ctx):
    arms, ratios = _arms(params)
    rng = random.Random(_seed(params))
    units = params.get("units")
    if not isinstance(units, list) or len(units) < 2 * len(arms):
        raise ValidationError("units must be [{id, covariate}, ...]")
    parsed = []
    for u in units:
        if not isinstance(u, dict) or "id" not in u or "covariate" not in u:
            raise ValidationError("each unit needs id and covariate")
        parsed.append((str(u["id"]), _num(u["covariate"], "covariate")))
    block_size = sum(ratios)
    n_blocks = int(params.get("n_blocks", 0) or 0)
    if n_blocks == 0:
        n_blocks = max(1, len(parsed) // block_size)
    if n_blocks < 1 or n_blocks > len(parsed) // 2:
        raise ValidationError("n_blocks incompatible with unit count")
    ordered = sorted(parsed, key=lambda t: t[1])
    # contiguous matched blocks along the covariate
    blocks = []
    per = len(ordered) / n_blocks
    for b in range(n_blocks):
        members = ordered[int(round(b * per)):int(round((b + 1) * per))]
        if members:
            blocks.append(members)
    allocation, block_rows = {}, []
    for bi, members in enumerate(blocks):
        seq = _block_sequence(arms, ratios, len(members), rng)
        shuffled = members[:]
        rng.shuffle(shuffled)
        for (uid, cov), arm in zip(shuffled, seq):
            allocation[uid] = {"arm": arm, "block": bi, "covariate": cov}
        covs = [c for _, c in members]
        block_rows.append({"block": bi, "n": len(members),
                           "covariate_range": [min(covs), max(covs)],
                           "covariate_mean": _mean(covs)})
    all_covs = [c for _, c in parsed]
    within = _mean([_var([c for _, c in m]) if len(m) > 1 else 0.0
                    for m in blocks])
    return _clean({
        "allocation": allocation, "blocks": block_rows,
        "covariate_variance_total": _var(all_covs),
        "mean_within_block_variance": within,
        "variance_reduction_pct": 100 * (1 - within / _var(all_covs))
        if _var(all_covs) else None,
        "seed": _seed(params),
        "method": "matched blocks on sorted covariate, randomised within "
                  "block (randomised complete block design when block size "
                  "= sum of allocation ratios)",
        "assumptions": ["blocking helps only if the covariate predicts the "
                        "outcome; analyse with block effects included",
                        "one blocking variable here; use strata in "
                        "sia.experiment.randomization for categorical "
                        "combinations"]})


def doe_replication_power(params, ctx):
    d = abs(_effect_d(params))
    if d == 0:
        raise ValidationError("effect size must be non-zero")
    alpha = _alpha(params)
    target = _num(params.get("power", 0.8), "power")
    cells = int(params.get("cells", 2))
    if cells < 2:
        raise ValidationError("cells must be >= 2")
    # pairwise two-sample comparison between cells drives replication
    lo, hi = 2, 4
    while _power_t(d, hi, hi, alpha, "two_sided", "two_sample")[0] < target:
        lo, hi = hi, hi * 2
        if hi > 10_000_000:
            raise ExecutionError("required replication too large",
                                 code="n_too_large")
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if _power_t(d, mid, mid, alpha, "two_sided",
                    "two_sample")[0] >= target:
            hi = mid
        else:
            lo = mid
    reps = hi
    attrition = _num(params.get("attrition_rate", 0.0), "attrition_rate")
    if not 0 <= attrition < 1:
        raise ValidationError("attrition_rate must be in [0,1)")
    reps_adj = math.ceil(reps / (1 - attrition))
    return _clean({
        "replicates_per_cell": reps,
        "replicates_per_cell_with_attrition": reps_adj,
        "cells": cells, "total_runs": reps * cells,
        "total_runs_with_attrition": reps_adj * cells,
        "achieved_power_pairwise": _power_t(
            d, reps, reps, alpha, "two_sided", "two_sample")[0],
        "target_power": target, "effect_size_d": d, "alpha": alpha,
        "assumptions": ["powered for a two-sided pairwise cell comparison at "
                        "the stated d; factorial main effects pool across "
                        "cells and are powered higher",
                        "no multiplicity adjustment across cells; lower "
                        "alpha if many pairwise tests are planned",
                        "replication means independent experimental units, "
                        "not repeated measurements on one unit "
                        "(pseudoreplication)"]})


def doe_confounding(params, ctx):
    if params.get("generators") is not None:
        gens = params["generators"]
        if not isinstance(gens, dict) or not gens:
            raise ValidationError("generators must be {factor: 'ABC'}")
        base = [str(b) for b in params.get("base_factors", [])]
        words = []
        generated = {}
        for factor, expr in gens.items():
            expr = str(expr).replace(" ", "").replace("*", "")
            sign = 1
            if expr.startswith("-"):
                sign, expr = -1, expr[1:]
            elif expr.startswith("+"):
                expr = expr[1:]
            letters = list(expr)
            if not letters or len(set(letters)) != len(letters):
                raise ValidationError(f"bad generator for {factor}")
            generated[str(factor)] = (sign, letters)
            words.append((sign, frozenset(letters) | {str(factor)}))
            for letter in letters:
                if letter not in base and letter not in gens:
                    base.append(letter)
        # defining relation: closure under symmetric difference
        defining = {(1, frozenset())}
        for sign, word in words:
            defining |= {(s * sign, w ^ word) for s, w in list(defining)}
        defining = sorted(defining, key=lambda t: (len(t[1]), sorted(t[1])))
        resolution = min((len(w) for _, w in defining if w), default=None)
        factors = base + [f for f in generated if f not in base]
        effects = [frozenset([f]) for f in factors] + \
            [frozenset(c) for c in itertools.combinations(factors, 2)]
        alias = {}
        for eff in effects:
            aliases = []
            for sign, word in defining:
                other = eff ^ word
                if other and other != eff and len(other) <= 2:
                    aliases.append(("+" if sign > 0 else "-")
                                   + "".join(sorted(other)))
            alias["".join(sorted(eff))] = sorted(set(aliases))
        return {
            "design": f"2^({len(factors)}-{len(gens)}) fractional factorial",
            "factors": factors,
            "defining_relation": ["I"] + [
                ("+" if s > 0 else "-") + "".join(sorted(w))
                for s, w in defining if w],
            "resolution": resolution,
            "resolution_meaning": {
                3: "main effects aliased with 2-factor interactions",
                4: "main effects clear of 2FIs; 2FIs aliased with each other",
                5: "main effects and 2FIs clear of each other"}.get(
                    resolution, "see alias sets"),
            "alias_sets_main_and_2fi": alias,
            "assumptions": ["two-level factors coded +/-1",
                            "aliased effects cannot be separated by this "
                            "design; interpretation assumes higher-order "
                            "interactions are negligible"]}
    if params.get("design") is not None:
        design = params["design"]
        if not isinstance(design, dict) or len(design) < 2:
            raise ValidationError("design must be {factor: [levels per run]}")
        cols = {str(k): _arr(v, f"design[{k}]", 3) for k, v in design.items()}
        n = len(next(iter(cols.values())))
        if any(len(v) != n for v in cols.values()):
            raise ValidationError("all design columns must have equal length")
        names = list(cols)
        for a, b in itertools.combinations(names, 2):
            cols[f"{a}:{b}"] = [x * y for x, y in zip(cols[a], cols[b])]
        threshold = _num(params.get("correlation_threshold", 0.3),
                         "correlation_threshold")
        pairs = []
        for a, b in itertools.combinations(cols, 2):
            ca, cb = cols[a], cols[b]
            ma, mb = _mean(ca), _mean(cb)
            denom = math.sqrt(sum((x - ma) ** 2 for x in ca)
                              * sum((x - mb) ** 2 for x in cb))
            corr = sum((x - ma) * (y - mb)
                       for x, y in zip(ca, cb)) / denom if denom else 0.0
            if abs(corr) >= threshold:
                pairs.append({"effects": [a, b], "correlation": corr,
                              "fully_aliased": abs(abs(corr) - 1) < 1e-9})
        pairs.sort(key=lambda r: -abs(r["correlation"]))
        return _clean({
            "runs": n, "factors": names,
            "confounded_pairs": pairs, "threshold": threshold,
            "method": "correlations between main-effect and 2FI columns of "
                      "the supplied design matrix",
            "assumptions": ["|r|=1 means complete aliasing; intermediate "
                            "values inflate effect-estimate variance "
                            "(partial confounding)"]})
    raise ValidationError("provide generators (fractional factorial) or "
                          "design (factor columns)")


_PREREG_FIELDS = ["title", "hypotheses", "design", "sample_size",
                  "variables", "analysis_plan", "exclusion_criteria",
                  "stopping_rule"]


def doe_preregistration(params, ctx):
    doc = {}
    for field in _PREREG_FIELDS + ["research_questions", "data_collection",
                                   "exploratory_analyses", "authors"]:
        if params.get(field) is not None:
            doc[field] = params[field]
    if not doc.get("title") or not doc.get("hypotheses"):
        raise ValidationError("preregistration needs at least title and "
                              "hypotheses")
    missing = [f for f in _PREREG_FIELDS if not doc.get(f)]
    canonical = json.dumps(doc, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    lines = [f"# Pre-registration: {doc['title']}", "",
             f"SHA-256 (canonical JSON): `{digest}`", ""]
    for field in _PREREG_FIELDS + ["research_questions", "data_collection",
                                   "exploratory_analyses", "authors"]:
        if doc.get(field) is not None and field != "title":
            val = doc[field]
            lines.append(f"## {field.replace('_', ' ').title()}")
            if isinstance(val, list):
                lines += [f"- {v}" for v in val]
            elif isinstance(val, dict):
                lines += [f"- **{k}**: {v}" for k, v in val.items()]
            else:
                lines.append(str(val))
            lines.append("")
    return {"document": doc, "canonical_json": canonical,
            "sha256": digest, "markdown": "\n".join(lines),
            "missing_recommended_fields": missing,
            "completeness_pct": 100 * (len(_PREREG_FIELDS) - len(missing))
            / len(_PREREG_FIELDS),
            "assumptions": ["the hash proves this exact content existed when "
                            "timestamped externally; store it with a "
                            "trusted timestamp/registry for evidentiary value",
                            "deviations after data collection must be "
                            "reported as exploratory"]}


_VALIDITY_ITEMS = {
    "internal": ["random_assignment", "allocation_concealment",
                 "blinding", "no_differential_attrition",
                 "compliance_measured", "no_contamination"],
    "construct": ["manipulation_validated", "outcome_measure_validated",
                  "no_demand_effects"],
    "external": ["representative_sample", "setting_realism",
                 "treatment_version_realism"],
    "statistical_conclusion": ["powered_sample_size", "preregistered_analysis",
                               "multiplicity_controlled",
                               "assumptions_checked"],
    "reporting": ["preregistration", "all_outcomes_reported",
                  "data_and_code_shared"]}


def doe_validity_checklist(params, ctx):
    answers = params.get("answers")
    if not isinstance(answers, dict) or not answers:
        raise ValidationError("answers must be {item: true/false/score 0-1}")
    known = {item for items in _VALIDITY_ITEMS.values() for item in items}
    unknown = sorted(set(answers) - known)
    categories, total_score, total_items = {}, 0.0, 0
    gaps = []
    for cat, items in _VALIDITY_ITEMS.items():
        scores = {}
        for item in items:
            if item in answers:
                v = answers[item]
                if isinstance(v, bool):
                    s = 1.0 if v else 0.0
                else:
                    s = _num(v, item)
                    if not 0 <= s <= 1:
                        raise ValidationError(f"{item} score must be in [0,1]")
                scores[item] = s
            else:
                scores[item] = None
                gaps.append(f"{cat}.{item} (unanswered)")
            if scores[item] is not None and scores[item] < 1:
                gaps.append(f"{cat}.{item} (score {scores[item]})")
        answered = [s for s in scores.values() if s is not None]
        categories[cat] = {
            "items": scores,
            "score_pct": 100 * _mean(answered) if answered else None,
            "answered": len(answered), "total": len(items)}
        total_score += sum(answered)
        total_items += len(answered)
    overall = 100 * total_score / total_items if total_items else None
    return _clean({
        "categories": categories, "overall_score_pct": overall,
        "answered_items": total_items,
        "total_items": sum(len(v) for v in _VALIDITY_ITEMS.values()),
        "gaps": gaps, "unknown_items": unknown,
        "rating": ("strong" if overall is not None and overall >= 85 else
                   "moderate" if overall is not None and overall >= 60 else
                   "weak"),
        "assumptions": ["checklist scores are the agent's judgments; the "
                        "tool aggregates them transparently",
                        "unanswered items are gaps, not passes; a single "
                        "fatal flaw (e.g. no randomisation where claimed) "
                        "can outweigh a high average"]})


# ---------------------------------------------------------------- registration
def register(reg, T, types):
    S, I, N, B, A, O = (types[k] for k in "SINBAO")
    reg.add_engine(EngineSpec(
        id="meta_analysis", name="Meta-Analysis Engine", category="mathematics",
        purpose="Fixed/random-effects pooling, heterogeneity, forest/funnel "
                "plots, subgroup and meta-regression, influence analysis."))
    reg.add_engine(EngineSpec(
        id="time_series", name="Time Series Engine", category="mathematics",
        purpose="Decomposition, autocorrelation, stationarity tests, "
                "forecasting with prediction intervals, change points, "
                "expanding-window validation and leakage checks."))
    lim_std = ["Stdlib computation; optional scipy used only where strictly "
               "more exact and always labelled"]
    # statistics
    T("sia.stats.power_analysis", "statistics",
      "Power of one/two-sample or paired t-test (noncentral t, with normal "
      "approximation shown for comparison)", power_analysis,
      {"effect_size": N, "mean_difference": N, "sd": N, "n_per_group": I,
       "n1": I, "n2": I, "alpha": N, "alternative": S, "design": S},
      limitations=lim_std + ["Student (equal-variance) t; normal outcome"],
      basis="Noncentral t distribution; Cohen (1988) power analysis")
    T("sia.stats.sample_size", "statistics",
      "Smallest integer sample size reaching target power (noncentral t), "
      "with allocation ratio and attrition inflation", sample_size,
      {"effect_size": N, "mean_difference": N, "sd": N, "alpha": N,
       "power": N, "alternative": S, "design": S, "allocation_ratio": N,
       "attrition_rate": N},
      limitations=lim_std,
      basis="Inversion of noncentral-t power")
    T("sia.stats.effect_sizes", "statistics",
      "Cohen d / Hedges g or odds ratio / risk ratio / risk difference, "
      "each with confidence intervals", effect_sizes,
      {"a": A, "b": A, "mean1": N, "sd1": N, "n1": I, "mean2": N, "sd2": N,
       "n2": I, "table": A, "alpha": N},
      limitations=["Large-sample (Hedges-Olkin / Woolf) interval approximations"],
      basis="Hedges & Olkin (1985); Woolf (1955) log-OR variance")
    T("sia.stats.multiple_comparison", "statistics",
      "Bonferroni, Holm and Benjamini-Hochberg adjusted p-values with "
      "rejection decisions", multiple_comparison,
      {"p_values": A, "labels": A, "alpha": N}, ["p_values"],
      basis="Bonferroni; Holm (1979); Benjamini & Hochberg (1995)")
    T("sia.stats.permutation_test", "statistics",
      "Two-sample permutation test (exact enumeration when feasible, else "
      "seeded Monte Carlo with MC standard error)", permutation_test,
      {"a": A, "b": A, "statistic": S, "alternative": S,
       "permutations": I, "seed": I, "max_exact": I}, ["a", "b"],
      basis="Fisher-Pitman permutation inference under exchangeability")
    T("sia.stats.bootstrap_ci", "statistics",
      "Bootstrap percentile and BCa confidence intervals (mean/median/std)",
      bootstrap_ci,
      {"data": A, "statistic": S, "replicates": I, "alpha": N, "seed": I},
      ["data"], basis="Efron & Tibshirani bootstrap; BCa (Efron 1987)")
    T("sia.stats.calibration", "statistics",
      "Probability calibration: Brier, log loss, ECE/MCE, reliability bins, "
      "calibration intercept/slope, AUC", calibration,
      {"y_true": A, "y_prob": A, "bins": I}, ["y_true", "y_prob"],
      basis="Brier (1950); calibration slope/intercept (Cox 1958)")
    T("sia.stats.cross_validation", "statistics",
      "K-fold or holdout evaluation of mean/linear/ridge models with pooled "
      "and per-fold RMSE/MAE/R2", cross_validation,
      {"X": A, "y": A, "model": S, "mode": S, "folds": I,
       "test_fraction": N, "shuffle": B, "seed": I, "ridge_lambda": N},
      ["y"], limitations=["Exchangeable rows only; use time-series CV for "
                           "ordered data"],
      basis="Cross-validation (Stone 1974)")
    T("sia.stats.posterior_predictive_check", "statistics",
      "Posterior predictive check: observed statistic vs replicated "
      "statistics/datasets, PPP values with MC error",
      posterior_predictive_check,
      {"observed": A, "observed_statistic": N, "statistic": S,
       "replicated_statistics": A, "replicated_datasets": A},
      basis="Gelman et al., Bayesian Data Analysis, ch. 6")
    # meta-analysis
    meta_props = {"effects": A, "variances": A, "standard_errors": A,
                  "labels": A, "alpha": N, "method": S, "test": S,
                  "clusters": A}
    T("sia.meta.pool", "meta_analysis",
      "Fixed/random-effects pooling: FE/DL/Paule-Mandel/ML/REML tau2 side "
      "by side, Q, I2, Hartung-Knapp, prediction intervals, optional "
      "three-level multilevel model via clusters", meta_pool,
      meta_props, ["effects"],
      basis="DerSimonian & Laird (1986); Paule & Mandel (1982); "
            "Viechtbauer (2005) REML/ML; Hartung-Knapp (2001); "
            "Higgins-Thompson-Spiegelhalter prediction interval")
    T("sia.meta.forest_plot", "meta_analysis",
      "Forest plot SVG with per-study CIs, weights and pooled diamond",
      meta_forest_plot, {**meta_props, "model": S, "title": S}, ["effects"],
      basis="Inverse-variance meta-analysis display")
    T("sia.meta.funnel_plot", "meta_analysis",
      "Funnel plot SVG plus publication-bias suite: Egger, Begg rank, "
      "trim-and-fill (L0), Rosenthal fail-safe N, PET-PEESE", meta_funnel_plot,
      {**meta_props, "title": S}, ["effects"],
      limitations=["Egger test unreliable with <10 studies or high "
                   "heterogeneity"],
      basis="Egger et al. (1997)")
    T("sia.meta.subgroup", "meta_analysis",
      "Subgroup meta-analysis with Q-between test for subgroup differences",
      meta_subgroup, {**meta_props, "groups": A}, ["effects", "groups"],
      basis="Cochran Q decomposition")
    T("sia.meta.meta_regression", "meta_analysis",
      "Mixed-effects meta-regression (FE/DL/PM/ML/REML residual tau2, "
      "optional Hartung-Knapp) with QM/QE, R2 analog, prediction", meta_regression,
      {**meta_props, "moderator": A, "moderators": A,
       "moderator_name": S, "moderator_names": A, "predict_at": A}, ["effects"],
      basis="Mixed-effects meta-regression (Raudenbush)")
    T("sia.meta.leave_one_out", "meta_analysis",
      "Leave-one-out plus influence diagnostics: externally studentised "
      "residuals, hat, Cook distance, DFFITS, covratio, Baujat", meta_leave_one_out, meta_props, ["effects"],
      basis="Influence diagnostics for meta-analysis")
    # causal
    T("sia.causal.dag_d_separation", "causal_inference",
      "d-separation check in a DAG via ancestral moralisation",
      dag_d_separation,
      {"edges": A, "nodes": A, "x": S, "y": S, "conditioning_set": A},
      ["edges", "x", "y"], basis="Pearl d-separation; Lauritzen moralisation")
    T("sia.causal.adjustment_set", "causal_inference",
      "Backdoor-criterion validation of an adjustment set and search for "
      "minimal valid sets", causal_adjustment_set,
      {"edges": A, "nodes": A, "treatment": S, "outcome": S,
       "adjustment_set": A, "suggest": B}, ["edges", "treatment", "outcome"],
      limitations=["Backdoor criterion only (sufficient, not necessary)"],
      basis="Pearl backdoor criterion")
    causal_props = {"covariates": A, "covariate_names": A, "treatment": A,
                    "outcome": A, "alpha": N}
    T("sia.causal.propensity", "causal_inference",
      "Propensity scores (logistic IRLS) with 1:1 caliper matching (ATT), "
      "IPW (ATE) and covariate-balance SMDs", causal_propensity,
      {**causal_props, "caliper_sd": N, "trim_quantile": N},
      ["covariates", "treatment", "outcome"],
      basis="Rosenbaum & Rubin (1983); Austin caliper guidance")
    T("sia.causal.aipw", "causal_inference",
      "Cross-fitted doubly-robust AIPW ATE with influence-function SE and "
      "IPW/outcome-regression components", causal_aipw,
      {**causal_props, "folds": I, "seed": I},
      ["covariates", "treatment", "outcome"],
      basis="Robins, Rotnitzky & Zhao; Chernozhukov cross-fitting")
    T("sia.causal.instrumental_variable", "causal_inference",
      "Instrumental variables: 2SLS with robust SEs, first-stage F, "
      "reduced form and Wald ratio", causal_iv,
      {"outcome": A, "treatment": A, "instrument": A, "covariates": A,
       "covariate_names": A, "alpha": N},
      ["outcome", "treatment", "instrument"],
      basis="Two-stage least squares; LATE (Imbens & Angrist 1994)")
    T("sia.causal.difference_in_differences", "causal_inference",
      "Difference-in-differences ATT (2x2 means + regression, robust or "
      "unit-clustered SEs) with identification assumptions", causal_did,
      {"records": A, "outcome": A, "group": A, "period": A, "unit": A,
       "alpha": N},
      basis="Difference-in-differences under parallel trends")
    T("sia.causal.sensitivity_bounds", "causal_inference",
      "Unmeasured-confounding sensitivity: E-value (incl. CI limit) and "
      "Rosenbaum Gamma bounds for matched pairs", causal_sensitivity,
      {"risk_ratio": N, "odds_ratio": N, "baseline_risk": N,
       "ci_limit": N, "pair_differences": A, "gammas": A},
      basis="VanderWeele & Ding (2017) E-value; Rosenbaum sensitivity bounds")
    # time series
    T("sia.timeseries.decompose", "time_series",
      "Classical trend/seasonality decomposition (additive/multiplicative) "
      "with trend and seasonal strength", ts_decompose,
      {"series": A, "period": I, "model": S}, ["series", "period"],
      basis="Classical decomposition; Wang-Smith-Hyndman strength measures")
    T("sia.timeseries.autocorrelation", "time_series",
      "ACF/PACF (Durbin-Levinson) with white-noise bands and Ljung-Box test",
      ts_autocorrelation, {"series": A, "max_lag": I}, ["series"],
      basis="Ljung & Box (1978)")
    T("sia.timeseries.stationarity", "time_series",
      "ADF unit-root test or KPSS stationarity test with critical values "
      "and explicit null/alternative", ts_stationarity,
      {"series": A, "test": S, "regression": S, "lags": I}, ["series"],
      limitations=["MacKinnon asymptotic critical values for ADF"],
      basis="Dickey-Fuller; Kwiatkowski-Phillips-Schmidt-Shin (1992)")
    T("sia.timeseries.forecast", "time_series",
      "Forecasting: naive/mean/drift/SES/Holt/AR(p) (AIC order) with "
      "prediction intervals", ts_forecast,
      {"series": A, "horizon": I, "method": S, "alpha": N,
       "alpha_smooth": N, "beta_smooth": N, "order": I, "max_order": I},
      ["series"],
      limitations=["Gaussian intervals, parameter uncertainty ignored",
                   "no seasonal methods; deseasonalise first"],
      basis="Exponential smoothing (Holt); AR by OLS with psi-weight "
            "forecast variance")
    T("sia.timeseries.change_points", "time_series",
      "Mean-shift change-point detection by binary segmentation with "
      "BIC-type penalty", ts_change_points,
      {"series": A, "min_segment": I, "penalty_factor": N}, ["series"],
      basis="Binary segmentation (Scott & Knott; Killick et al.)")
    T("sia.timeseries.cross_validation", "time_series",
      "Expanding-window forecast evaluation (never trains on the future) "
      "with RMSE/MAE/MASE by horizon", ts_cross_validation,
      {"series": A, "initial_train": I, "horizon": I, "step": I,
       "method": S, "alpha_smooth": N, "beta_smooth": N, "order": I},
      ["series"], basis="Time-series cross-validation (Hyndman)")
    T("sia.timeseries.leakage_check", "time_series",
      "Leakage audit: future-available features, target proxies, constant/"
      "duplicate features, train-test id and timestamp overlap",
      ts_leakage_check,
      {"features": A, "prediction_time": N, "target": A, "target_name": S,
       "train_ids": A, "test_ids": A, "train_timestamps": A,
       "test_timestamps": A}, ["features"],
      limitations=["Necessary-not-sufficient checks; pipeline-level leakage "
                   "needs code review"],
      basis="Temporal/target leakage taxonomy (Kaufman et al. 2012)")
    # sensitivity (Monte Carlo propagation already exists as
    # sia.uncertainty.monte_carlo and is deliberately not duplicated)
    T("sia.sensitivity.sobol", "sensitivity_analysis",
      "Sobol global sensitivity indices (Saltelli sampling, raw unclipped "
      "S1/ST, optional S2, bootstrap CIs/SEs, convergence prefixes, "
      "random or Halton sampling) over uniform bounds",
      sensitivity_sobol,
      {"expression": S, "bounds": O, "base_samples": I, "seed": I,
       "bootstrap": I, "sampling": S, "calc_second_order": B}, ["expression", "bounds"],
      basis="Sobol (2001); Saltelli et al. estimators; Jansen total order")
    T("sia.sensitivity.convergence", "sensitivity_analysis",
      "Grid-refinement convergence study: observed order, Richardson "
      "extrapolation, GCI (or exact-error order fit)",
      sensitivity_convergence,
      {"step_sizes": A, "values": A, "exact_value": N},
      ["step_sizes", "values"],
      basis="Richardson extrapolation; Celik/ASME GCI procedure")
    # DOE (full factorial + LHS already exist in experiment_design)
    T("sia.experiment.randomization", "experiment_design",
      "Seeded permuted-block randomisation, optionally stratified, with "
      "allocation ratios", doe_randomization,
      {"units": A, "n_units": I, "arms": A, "allocation_ratios": A,
       "strata": O, "seed": I}, ["arms"],
      basis="Permuted-block randomisation")
    T("sia.experiment.blocking", "experiment_design",
      "Matched blocking on a covariate with within-block randomisation and "
      "variance-reduction report", doe_blocking,
      {"units": A, "arms": A, "allocation_ratios": A, "n_blocks": I,
       "seed": I}, ["units", "arms"],
      basis="Randomised complete block design")
    T("sia.experiment.replication_power", "experiment_design",
      "Replication per cell from power analysis, linked to total design "
      "size and attrition", doe_replication_power,
      {"effect_size": N, "mean_difference": N, "sd": N, "alpha": N,
       "power": N, "cells": I, "attrition_rate": N},
      basis="Noncentral-t power inversion")
    T("sia.experiment.confounding", "experiment_design",
      "Confounding/alias assessment: defining relation, resolution and "
      "alias sets for fractional factorials, or design-column correlations",
      doe_confounding,
      {"generators": O, "base_factors": A, "design": O,
       "correlation_threshold": N},
      basis="Fractional factorial alias theory (Box, Hunter & Hunter)")
    T("sia.experiment.preregistration", "experiment_design",
      "Structured pre-registration document (canonical JSON + Markdown + "
      "SHA-256) with completeness check", doe_preregistration,
      {"title": S, "hypotheses": A, "design": S, "sample_size": S,
       "variables": O, "analysis_plan": S, "exclusion_criteria": S,
       "stopping_rule": S, "research_questions": A,
       "data_collection": S, "exploratory_analyses": S, "authors": A},
      ["title", "hypotheses"],
      limitations=["Hash needs external trusted timestamp for evidentiary "
                   "value"],
      basis="Pre-registration (Nosek et al. 2018); SHA-256 content hash")
    T("sia.experiment.validity_checklist", "experiment_design",
      "Experimental validity checklist scoring (internal/construct/"
      "external/statistical/reporting) with explicit gaps",
      doe_validity_checklist, {"answers": O}, ["answers"],
      basis="Shadish, Cook & Campbell validity typology")
