"""Log-space tail probabilities (survival functions), stdlib only.

Root cause of the historical ``p_value == 0.0`` defect: p-values were
computed as ``1 - cdf(x)``.  In IEEE-754 double precision ``cdf(x)`` rounds
to exactly 1.0 once the true tail is below ~1e-16 (normal z >~ 8.3), so the
subtraction catastrophically cancels and reports 0.0 -- a value no finite
test statistic can produce.  The same cancellation existed in
``1 - P(a, x)`` for chi-square and ``exp(log_bt)`` underflow in the
incomplete-beta front factor for extreme t statistics.

Fix: every tail is evaluated directly as a survival function, and in log
space, so ``log_p_value`` stays finite and accurate far beyond the point
where ``p_value`` itself underflows the double range (~5e-324,
log p < ~-744.44).  When ``p_value`` underflows it is reported as 0.0
*together with* the finite ``log_p_value``; the log value is authoritative.

Methods (Numerical Recipes, Press et al., ch. 6; Abramowitz & Stegun):
- normal SF: ``0.5*erfc(z/sqrt(2))`` while representable, else the
  optimally-truncated asymptotic Mills-ratio series in log space.
- regularised incomplete beta: Lentz continued fraction, front factor kept
  as a logarithm; the branch always evaluates the smaller tail directly.
- regularised upper incomplete gamma Q(a,x): series for P when x < a+1
  (then log1p(-P)), Lentz continued fraction for Q directly otherwise.
"""
from __future__ import annotations

import math

_LOG_SQRT_2PI = 0.5 * math.log(2.0 * math.pi)
_SQRT2 = math.sqrt(2.0)


def _check(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"{name} must be a number")
    if math.isnan(float(x)):
        raise ValueError(f"{name} must not be NaN")
    return float(x)


def _check_df(df, name="df"):
    df = _check(df, name)
    if not math.isfinite(df) or df <= 0:
        raise ValueError(f"{name} must be finite and > 0")
    return df


def p_from_log(log_p):
    """exp(log_p), underflowing to 0.0 only below the double range."""
    if log_p is None:
        return None
    if log_p >= 0.0:
        return 1.0
    if log_p < -745.0:
        return 0.0
    return math.exp(log_p)


# ------------------------------------------------------------------- normal
def log_norm_sf(z):
    """log P(Z > z) for standard normal Z, accurate in the extreme tail."""
    z = _check(z, "z")
    if z == math.inf:
        return -math.inf
    if z == -math.inf:
        return 0.0
    if z < 0:
        # sf(z) = 1 - sf(-z); log1p keeps precision when sf(-z) is tiny.
        return math.log1p(-p_from_log(log_norm_sf(-z)))
    sf = 0.5 * math.erfc(z / _SQRT2)
    if sf > 0.0:
        return math.log(sf)
    # Asymptotic expansion: sf = phi(z)/z * S, S = sum (-1)^k (2k-1)!! z^-2k,
    # truncated while terms still decrease (optimal truncation).
    z2 = z * z
    term, total, k = 1.0, 1.0, 0
    while True:
        k += 1
        new_term = term * (-(2 * k - 1) / z2)
        if abs(new_term) >= abs(term):
            break
        term = new_term
        total += term
        if abs(term) < 1e-18:
            break
    return -0.5 * z2 - _LOG_SQRT_2PI - math.log(z) + math.log(total)


def norm_sf(z):
    return p_from_log(log_norm_sf(z))


def log_two_sided_p_from_z(z):
    z = _check(z, "z")
    return min(0.0, math.log(2.0) + log_norm_sf(abs(z)))


def two_sided_p_from_z(z):
    return p_from_log(log_two_sided_p_from_z(z))


# ------------------------------------------------------- incomplete beta
def _betacf(a, b, x):
    """Lentz continued fraction for the incomplete beta (NR 6.4)."""
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < 1e-300:
        d = 1e-300
    d = 1.0 / d
    h = d
    for m in range(1, 1000):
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
        if abs(delta - 1.0) < 3e-16:
            break
    return h


def log_betainc(a, b, x):
    """log of the regularised incomplete beta I_x(a, b)."""
    a, b, x = _check(a, "a"), _check(b, "b"), _check(x, "x")
    if a <= 0 or b <= 0 or not math.isfinite(a) or not math.isfinite(b):
        raise ValueError("a and b must be finite and > 0")
    if x <= 0.0:
        return -math.inf
    if x >= 1.0:
        return 0.0
    # log of front factor bt = x^a (1-x)^b / B(a,b); log1p(-x) for x near 1.
    log_bt = (math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
              + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return log_bt + math.log(_betacf(a, b, x)) - math.log(a)
    log_other = log_bt + math.log(_betacf(b, a, 1.0 - x)) - math.log(b)
    if log_other < math.log(0.5):
        return math.log1p(-math.exp(log_other))
    # Complement is not small: recompute the direct branch (accurate here
    # because I_x itself is not tiny in this regime).
    return math.log(max(1.0 - math.exp(log_other), 0.0)) \
        if log_other < 0 else -math.inf


def betainc(a, b, x):
    return p_from_log(log_betainc(a, b, x))


# ------------------------------------------------------ incomplete gamma
def log_gammaincc(a, x):
    """log of the regularised upper incomplete gamma Q(a, x) = Gamma(a,x)/Gamma(a)."""
    a, x = _check(a, "a"), _check(x, "x")
    if a <= 0 or not math.isfinite(a):
        raise ValueError("a must be finite and > 0")
    if x < 0:
        raise ValueError("x must be >= 0")
    if x == 0.0:
        return 0.0
    if x == math.inf:
        return -math.inf
    gln = math.lgamma(a)
    if x < a + 1.0:
        # Series for P(a,x); Q = 1 - P with P bounded away from 1 here.
        ap, total, delta = a, 1.0 / a, 1.0 / a
        for _ in range(10000):
            ap += 1.0
            delta *= x / ap
            total += delta
            if abs(delta) < abs(total) * 1e-16:
                break
        log_p = math.log(total) - x + a * math.log(x) - gln
        p = math.exp(log_p) if log_p < 0 else 1.0
        return math.log1p(-p) if p < 1.0 else -math.inf
    # Continued fraction for Q directly (NR 6.2), kept in log space.
    tiny = 1e-300
    b_, c, d = x + 1.0 - a, 1.0 / tiny, 1.0 / max(x + 1.0 - a, tiny)
    h = d
    for i in range(1, 10000):
        an = -i * (i - a)
        b_ += 2.0
        d = an * d + b_
        if abs(d) < tiny:
            d = tiny
        c = b_ + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-16:
            break
    return -x + a * math.log(x) - gln + math.log(h)


def gammaincc(a, x):
    return p_from_log(log_gammaincc(a, x))


# ------------------------------------------------------------------ t / chi2 / F
def log_t_sf(t, df):
    """log P(T > t), Student t with df degrees of freedom."""
    t, df = _check(t, "t"), _check_df(df)
    if t == math.inf:
        return -math.inf
    if t == -math.inf:
        return 0.0
    if t == 0.0:
        return -math.log(2.0)
    # x = df/(df+t^2); compute log x without overflow for huge t.
    log_x = -math.log1p((t * t) / df) if abs(t) < 1e150 else \
        math.log(df) - 2.0 * math.log(abs(t))
    x = math.exp(log_x) if log_x > -745 else 0.0
    if x == 0.0:
        # Extreme tail: I_x(a,b) ~ x^a / (a B(a,b)) as x -> 0.
        a, b = df / 2.0, 0.5
        log_ib = (a * log_x - math.log(a)
                  - (math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)))
    else:
        log_ib = log_betainc(df / 2.0, 0.5, x)
    log_sf_abs = -math.log(2.0) + log_ib  # P(T > |t|)
    if t > 0:
        return log_sf_abs
    return math.log1p(-p_from_log(log_sf_abs))


def t_sf(t, df):
    return p_from_log(log_t_sf(t, df))


def log_two_sided_p_from_t(t, df):
    t = _check(t, "t")
    return min(0.0, math.log(2.0) + log_t_sf(abs(t), df))


def two_sided_p_from_t(t, df):
    return p_from_log(log_two_sided_p_from_t(t, df))


def log_chi2_sf(x, df):
    x, df = _check(x, "x"), _check_df(df)
    if x <= 0.0:
        return 0.0
    return log_gammaincc(df / 2.0, x / 2.0)


def chi2_sf(x, df):
    return p_from_log(log_chi2_sf(x, df))


def log_f_sf(f, d1, d2):
    f, d1, d2 = _check(f, "f"), _check_df(d1, "d1"), _check_df(d2, "d2")
    if f <= 0.0:
        return 0.0
    if f == math.inf:
        return -math.inf
    x = d2 / (d2 + d1 * f)
    return log_betainc(d2 / 2.0, d1 / 2.0, x)


def f_sf(f, d1, d2):
    return p_from_log(log_f_sf(f, d1, d2))
