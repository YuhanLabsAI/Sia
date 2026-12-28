"""Meta-analysis estimators: FE / DL / Paule-Mandel / ML / REML,
Hartung-Knapp, prediction intervals, meta-regression core, influence and
publication-bias diagnostics, and three-level (multilevel) models.

Stdlib only.  Model: yi ~ N(x_i'beta, vi + tau^2), vi treated as known.
ML/REML maximise the exact profile (restricted) log-likelihood over
tau^2 >= 0 (golden-section on log tau^2 plus the boundary), so the result
does not depend on Fisher-scoring step behaviour; the profile likelihood
itself is returned for independent checking.  Paule-Mandel solves
sum w_i(tau^2) r_i^2 = k - p.  DerSimonian-Laird is the generalised
moment estimator.  References: DerSimonian & Laird (1986); Paule &
Mandel (1982); Viechtbauer (2005, 2010) for REML/ML and metafor
conventions (I^2/H^2, Hartung-Knapp); Hartung & Knapp (2001);
Higgins, Thompson & Spiegelhalter (2009) prediction interval;
Duval & Tweedie (2000) trim-and-fill; Egger et al. (1997);
Begg & Mazumdar (1994); Stanley & Doucouliagos PET-PEESE.
"""
from __future__ import annotations

import math

from . import numerics as _N
from .errors import ValidationError, ExecutionError

METHODS = ("FE", "DL", "PM", "ML", "REML")


# --------------------------------------------------------------- linalg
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
        if abs(aug[p][c]) < 1e-14:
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


def _logdet_spd(M):
    """log|M| for symmetric positive-definite M via Cholesky."""
    n = len(M)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = M[i][j] - sum(L[i][t] * L[j][t] for t in range(j))
            if i == j:
                if s <= 0:
                    raise ExecutionError("matrix not positive definite",
                                         code="singular")
                L[i][j] = math.sqrt(s)
            else:
                L[i][j] = s / L[j][j]
    return 2.0 * sum(math.log(L[i][i]) for i in range(n))


def _wls(yi, vi, X, tau2):
    """GLS fit at fixed tau2. Returns beta, cov=(X'WX)^-1, residuals, w."""
    k, p = len(yi), len(X[0])
    w = [1.0 / (v + tau2) for v in vi]
    XtW = [[X[i][j] * w[i] for i in range(k)] for j in range(p)]
    XtWX = _matmul(XtW, X)
    cov = _inverse(XtWX)
    beta = _matvec(cov, _matvec(XtW, yi))
    resid = [yi[i] - sum(X[i][j] * beta[j] for j in range(p))
             for i in range(k)]
    return beta, cov, resid, w, XtWX


def _profile_loglik(yi, vi, X, tau2, reml):
    beta, cov, resid, w, XtWX = _wls(yi, vi, X, tau2)
    ll = -0.5 * (sum(math.log(v + tau2) for v in vi)
                 + sum(wi * r * r for wi, r in zip(w, resid)))
    if reml:
        ll -= 0.5 * _logdet_spd(XtWX)
    return ll


def _golden_max(f, lo, hi, tol=1e-12, iters=300):
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    a, b = lo, hi
    c, d = b - gr * (b - a), a + gr * (b - a)
    fc, fd = f(c), f(d)
    for _ in range(iters):
        if b - a < tol:
            break
        if fc < fd:
            a, c, fc = c, d, fd
            d = a + gr * (b - a)
            fd = f(d)
        else:
            b, d, fd = d, c, fc
            c = b - gr * (b - a)
            fc = f(c)
    x = 0.5 * (a + b)
    return x, f(x)


def _tau2_ml_reml(yi, vi, X, reml):
    scale = max(statistics_median(vi), 1e-12)
    spread = max(yi) - min(yi)
    hi = math.log(max(spread * spread, scale) * 1e6 + scale)
    lo = math.log(scale) - 30.0
    f = lambda u: _profile_loglik(yi, vi, X, math.exp(u), reml)
    u, ll = _golden_max(f, lo, hi)
    ll0 = _profile_loglik(yi, vi, X, 0.0, reml)
    if ll0 >= ll - 1e-12:
        return 0.0, ll0
    return math.exp(u), ll


def statistics_median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def _tau2_dl(yi, vi, X):
    k, p = len(yi), len(X[0])
    beta, cov, resid, w, _ = _wls(yi, vi, X, 0.0)
    Q = sum(wi * r * r for wi, r in zip(w, resid))
    # C = tr(W) - tr((X'WX)^-1 X'W^2 X)
    XtW2X = [[sum(w[i] ** 2 * X[i][a] * X[i][b] for i in range(k))
              for b in range(p)] for a in range(p)]
    C = sum(w) - sum(_matmul(cov, XtW2X)[j][j] for j in range(p))
    return (max(0.0, (Q - (k - p)) / C) if C > 0 else 0.0), Q


def _tau2_pm(yi, vi, X):
    k, p = len(yi), len(X[0])

    def g(tau2):
        _, _, resid, w, _ = _wls(yi, vi, X, tau2)
        return sum(wi * r * r for wi, r in zip(w, resid)) - (k - p)

    if g(0.0) <= 0:
        return 0.0
    lo, hi = 0.0, max(statistics_median(vi), 1e-12)
    while g(hi) > 0:
        hi *= 4.0
        if hi > 1e300:
            raise ExecutionError("Paule-Mandel root not bracketed",
                                 code="no_convergence")
    for _ in range(300):
        mid = 0.5 * (lo + hi)
        if g(mid) > 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-14 * max(1.0, hi):
            break
    return 0.5 * (lo + hi)


def fit(yi, vi, X=None, method="REML"):
    """Fit the (mixed-effects) meta-analysis model. X includes intercept."""
    method = str(method).upper()
    if method not in METHODS:
        raise ValidationError(f"method must be one of {METHODS}")
    k = len(yi)
    X = X or [[1.0]] * k
    p = len(X[0])
    if k <= p:
        raise ValidationError(f"need k > p studies (k={k}, p={p})")
    if method == "FE":
        tau2 = 0.0
    elif method == "DL":
        tau2, _ = _tau2_dl(yi, vi, X)
    elif method == "PM":
        tau2 = _tau2_pm(yi, vi, X)
    else:
        tau2, _ = _tau2_ml_reml(yi, vi, X, reml=(method == "REML"))
    beta, cov, resid, w, XtWX = _wls(yi, vi, X, tau2)
    # Fisher information for tau2 (REML form): 0.5*tr(P^2),
    # P = W - W X (X'WX)^-1 X' W.  Built explicitly; k is study-count sized.
    WX = [[w[i] * X[i][j] for j in range(p)] for i in range(k)]
    H = _matmul(_matmul(WX, cov), _transpose(WX))  # hat-like, W-scaled
    trP = sum(w) - sum(H[i][i] for i in range(k))
    trP2 = (sum(wi * wi for wi in w)
            - 2.0 * sum(w[i] * H[i][i] for i in range(k))
            + sum(H[i][j] * H[j][i] for i in range(k) for j in range(k)))
    info = 0.5 * trP2
    tau2_se = math.sqrt(1.0 / info) if info > 0 else None
    # metafor-style typical sampling variance / I^2 / H^2
    _, cov_fe, resid_fe, w_fe, _ = _wls(yi, vi, X, 0.0)
    WXfe = [[w_fe[i] * X[i][j] for j in range(p)] for i in range(k)]
    Hfe = _matmul(_matmul(WXfe, cov_fe), _transpose(WXfe))
    trP_fe = sum(w_fe) - sum(Hfe[i][i] for i in range(k))
    v_typ = (k - p) / trP_fe if trP_fe > 0 else None
    Q = sum(wi * r * r for wi, r in zip(w_fe, resid_fe))
    q_hk = sum(wi * r * r for wi, r in zip(w, resid)) / (k - p)
    return {
        "method": method, "k": k, "p": p, "beta": beta, "cov": cov,
        "se": [math.sqrt(max(cov[j][j], 0.0)) for j in range(p)],
        "tau2": tau2, "tau": math.sqrt(tau2), "tau2_se": tau2_se,
        "weights": w, "residuals": resid, "Q": Q, "Q_df": k - p,
        "I2_pct": (100.0 * tau2 / (tau2 + v_typ)
                   if v_typ is not None and tau2 + v_typ > 0 else 0.0),
        "H2": ((tau2 + v_typ) / v_typ if v_typ else None),
        "typical_sampling_variance": v_typ,
        "hk_q": q_hk,
        "loglik_ml": _profile_loglik(yi, vi, X, tau2, reml=False),
        "loglik_reml": _profile_loglik(yi, vi, X, tau2, reml=True),
        "hat": [H[i][i] / w[i] for i in range(k)],  # leverage h_ii
    }


def coef_rows(f, names, alpha=0.05, test="z"):
    """Coefficient table; test='z' (normal) or 'knha' (Hartung-Knapp t)."""
    if test not in ("z", "knha"):
        raise ValidationError("test must be 'z' or 'knha'")
    k, p = f["k"], f["p"]
    rows = []
    for j, name in enumerate(names):
        se = f["se"][j]
        if test == "knha":
            se_hk = se * math.sqrt(f["hk_q"])
            se_adhoc = se * math.sqrt(max(1.0, f["hk_q"]))
            stat = f["beta"][j] / se_hk if se_hk > 0 else math.inf
            log_p = _N.log_two_sided_p_from_t(stat, k - p)
            crit = _t_ppf(1 - alpha / 2, k - p)
            rows.append({
                "term": name, "estimate": f["beta"][j], "se": se_hk,
                "se_model": se, "se_hk_adhoc": se_adhoc,
                "statistic": stat, "df": k - p,
                "p_value": _N.p_from_log(log_p), "log_p_value": log_p,
                "ci": [f["beta"][j] - crit * se_hk,
                       f["beta"][j] + crit * se_hk],
                "ci_adhoc": [f["beta"][j] - crit * se_adhoc,
                             f["beta"][j] + crit * se_adhoc],
                "test": "Hartung-Knapp (t, df=k-p); ci_adhoc uses "
                        "max(q,1) modification"})
        else:
            stat = f["beta"][j] / se if se > 0 else math.inf
            log_p = _N.log_two_sided_p_from_z(stat)
            crit = _z_ppf(1 - alpha / 2)
            rows.append({
                "term": name, "estimate": f["beta"][j], "se": se,
                "statistic": stat, "p_value": _N.p_from_log(log_p),
                "log_p_value": log_p,
                "ci": [f["beta"][j] - crit * se, f["beta"][j] + crit * se],
                "test": "Wald z (normal)"})
    return rows


def _z_ppf(p):
    import statistics
    return statistics.NormalDist().inv_cdf(p)


def _t_ppf(p, df):
    lo, hi = -1.0, 1.0
    while _N.t_sf(lo, df) < 1 - p:
        lo *= 2
    while _N.t_sf(hi, df) > 1 - p:
        hi *= 2
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _N.t_sf(mid, df) > 1 - p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def prediction_interval(f, alpha=0.05, x_new=None):
    """PI for a new study's true effect at x_new (default intercept model).

    Two labelled variants: Higgins-Thompson-Spiegelhalter t_{k-2}
    (intercept-only) and the metafor predict() convention (z, or t_{k-p}
    under Hartung-Knapp).  They differ; neither is hidden.
    """
    k, p = f["k"], f["p"]
    x = x_new or [1.0] + [0.0] * (p - 1)
    mu = sum(xj * bj for xj, bj in zip(x, f["beta"]))
    var_mu = sum(x[a] * f["cov"][a][b] * x[b]
                 for a in range(p) for b in range(p))
    sd = math.sqrt(f["tau2"] + max(var_mu, 0.0))
    out = {"predicted": mu, "se_predicted": math.sqrt(max(var_mu, 0.0))}
    if k - p >= 1:
        crit = _t_ppf(1 - alpha / 2, k - p)
        out["pi_t_k_minus_p"] = [mu - crit * sd, mu + crit * sd]
    crit_z = _z_ppf(1 - alpha / 2)
    out["pi_z"] = [mu - crit_z * sd, mu + crit_z * sd]
    if p == 1 and k >= 3:
        crit = _t_ppf(1 - alpha / 2, k - 2)
        out["pi_higgins_thompson_spiegelhalter_t_k_minus_2"] = \
            [mu - crit * sd, mu + crit * sd]
    out["note"] = ("prediction interval is for the true effect in a new "
                   "study, not the mean; pi_z matches metafor predict() "
                   "under test='z'")
    return out


# ------------------------------------------------------------ diagnostics
def influence(yi, vi, labels, X=None, method="REML"):
    k = len(yi)
    X = X or [[1.0]] * k
    p = len(X[0])
    full = fit(yi, vi, X, method)
    # Q contributions under fixed-effect weights (Baujat x-axis)
    _, _, resid_fe, w_fe, _ = _wls(yi, vi, X, 0.0)
    rows = []
    for i in range(k):
        idx = [j for j in range(k) if j != i]
        loo = fit([yi[j] for j in idx], [vi[j] for j in idx],
                  [X[j] for j in idx], method)
        xi = X[i]
        pred = sum(xi[j] * loo["beta"][j] for j in range(p))
        var_pred = sum(xi[a] * loo["cov"][a][b] * xi[b]
                       for a in range(p) for b in range(p))
        denom = math.sqrt(vi[i] + loo["tau2"] + max(var_pred, 0.0))
        rstudent = (yi[i] - pred) / denom if denom > 0 else None
        dbeta = [full["beta"][j] - loo["beta"][j] for j in range(p)]
        # Cook's distance with the full-model precision X'WX
        w = full["weights"]
        XtWX = [[sum(w[t] * X[t][a] * X[t][b] for t in range(k))
                 for b in range(p)] for a in range(p)]
        cook = sum(dbeta[a] * XtWX[a][b] * dbeta[b]
                   for a in range(p) for b in range(p)) / p
        h = full["hat"][i]
        dffits = (rstudent * math.sqrt(h / (1 - h))
                  if rstudent is not None and h < 1 else None)
        try:
            covratio = math.exp(_logdet_spd(loo["cov"])
                                - _logdet_spd(full["cov"]))
        except ExecutionError:
            covratio = None
        rows.append({
            "label": labels[i], "omitted_estimate": loo["beta"][0],
            "omitted_tau2": loo["tau2"], "omitted_I2_pct": loo["I2_pct"],
            "delta_estimate": full["beta"][0] - loo["beta"][0],
            "rstudent": rstudent, "hat": h, "cooks_distance": cook,
            "dffits": dffits, "covratio": covratio,
            "baujat_q_contribution": w_fe[i] * resid_fe[i] ** 2,
            "baujat_influence": ((full["beta"][0] - loo["beta"][0])
                                 / loo["se"][0]) ** 2 if loo["se"][0] else None,
            "weight_pct": 100.0 * w[i] / sum(w)})
    return {"method": method, "full_estimate": full["beta"][0],
            "full_tau2": full["tau2"], "studies": rows,
            "most_influential_by_cook":
                max(rows, key=lambda r: r["cooks_distance"])["label"],
            "note": "rstudent is externally studentised (leave-one-out "
                    "refit incl. tau2); thresholds are guides, not tests"}


def _kendall_tau_b(x, y):
    n = len(x)
    conc = disc = tx = ty = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx = (x[i] > x[j]) - (x[i] < x[j])
            dy = (y[i] > y[j]) - (y[i] < y[j])
            if dx == 0 and dy == 0:
                continue
            if dx == 0:
                tx += 1
            elif dy == 0:
                ty += 1
            elif dx == dy:
                conc += 1
            else:
                disc += 1
    denom = math.sqrt((conc + disc + tx) * (conc + disc + ty))
    tau = (conc - disc) / denom if denom else 0.0
    # normal approximation, no-tie variance (labelled)
    var = 2.0 * (2 * n + 5) / (9.0 * n * (n - 1)) if n > 1 else 0.0
    z = tau / math.sqrt(var) if var > 0 else 0.0
    return tau, z, _N.two_sided_p_from_z(z), _N.log_two_sided_p_from_z(z)


def _trim_fill(yi, vi, method="REML"):
    """Duval-Tweedie trim-and-fill, L0 estimator, iterative trimming."""
    k = len(yi)
    order = sorted(range(k), key=lambda i: yi[i])

    def l0(idxs, centre):
        # signed ranks of |yi-centre| among included studies
        devs = sorted(idxs, key=lambda i: abs(yi[i] - centre))
        ranks = {idx: r + 1 for r, idx in enumerate(devs)}
        n = len(idxs)
        t_pos = sum(ranks[i] for i in idxs if yi[i] > centre)
        return max(0, round((4 * t_pos - n * (n + 1)) / (2 * n - 1)))

    mu = fit(yi, vi, method=method)["beta"][0]
    # side: excess of positive deviations -> missing on the left, and v.v.
    trimmed = []
    for _ in range(100):
        idxs = [i for i in range(k) if i not in trimmed]
        centre = fit([yi[i] for i in idxs], [vi[i] for i in idxs],
                     method=method)["beta"][0]
        k0 = l0(idxs, centre)
        # trim the k0 most extreme on the over-represented side
        pos = [i for i in idxs if yi[i] > centre]
        neg = [i for i in idxs if yi[i] < centre]
        side = pos if len(pos) >= len(neg) else neg
        new_trimmed = sorted(side, key=lambda i: -abs(yi[i] - centre))[:k0]
        if sorted(new_trimmed) == sorted(trimmed):
            mu = centre
            break
        trimmed = new_trimmed
        mu = centre
    if not trimmed:
        return {"k0_imputed": 0, "adjusted_estimate": mu,
                "note": "no studies imputed by L0 trim-and-fill"}
    filled_y = list(yi) + [2 * mu - yi[i] for i in trimmed]
    filled_v = list(vi) + [vi[i] for i in trimmed]
    adj = fit(filled_y, filled_v, method=method)
    return {"k0_imputed": len(trimmed),
            "imputed_effects": filled_y[k:],
            "adjusted_estimate": adj["beta"][0],
            "adjusted_se": adj["se"][0], "adjusted_tau2": adj["tau2"],
            "centre_before_fill": mu,
            "note": "L0 estimator; assumes asymmetry is publication bias "
                    "only -- heterogeneity can mimic it"}


def publication_bias(yi, vi, method="REML"):
    k = len(yi)
    sei = [math.sqrt(v) for v in vi]
    # Egger classic: OLS of yi/sei on 1/sei
    snd = [y / s for y, s in zip(yi, sei)]
    prec = [1.0 / s for s in sei]
    egger = _simple_ols(prec, snd)
    # PET: WLS yi ~ sei (weights 1/vi); PEESE: yi ~ vi
    pet = _wls(yi, vi, [[1.0, s] for s in sei], 0.0)
    peese = _wls(yi, vi, [[1.0, v] for v in vi], 0.0)
    tau, z_begg, p_begg, logp_begg = _kendall_tau_b(yi, vi)
    pooled = fit(yi, vi, method=method)
    # Rosenthal fail-safe N (one-sided alpha .05)
    z_sum = sum(y / s for y, s in zip(yi, sei))
    fsn = max(0.0, (z_sum / 1.6448536269514722) ** 2 - k)
    return {
        "k": k, "method": method,
        "egger": {"intercept": egger[0], "se": egger[2], "t": egger[4],
                  "df": k - 2, "p_value": egger[5],
                  "log_p_value": egger[6],
                  "note": "low power k<10; inflated type-I with large "
                          "heterogeneity / binary outcomes"},
        "begg_rank": {"kendall_tau_b": tau, "z": z_begg,
                      "p_value": p_begg, "log_p_value": logp_begg,
                      "note": "normal approx., no-tie variance"},
        "trim_and_fill": _trim_fill(yi, vi, method),
        "rosenthal_failsafe_n": fsn,
        "pet": {"estimate_at_sei_0": pet[0][0],
                "se": math.sqrt(max(pet[1][0][0], 0.0)),
                "slope_sei": pet[0][1]},
        "peese": {"estimate_at_vi_0": peese[0][0],
                  "se": math.sqrt(max(peese[1][0][0], 0.0)),
                  "slope_vi": peese[0][1]},
        "pooled_estimate": pooled["beta"][0],
        "assumptions": ["asymmetry != proof of publication bias; "
                        "heterogeneity, chance and methodological "
                        "quality differences also produce it",
                        "fail-safe N is a descriptive bound, not evidence "
                        "of robustness"]}


def _simple_ols(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((v - mx) ** 2 for v in x)
    if sxx == 0:
        raise ExecutionError("constant predictor", code="singular")
    slope = sum((x[i] - mx) * (y[i] - my) for i in range(n)) / sxx
    inter = my - slope * mx
    resid = [y[i] - inter - slope * x[i] for i in range(n)]
    s2 = sum(r * r for r in resid) / max(n - 2, 1)
    se_inter = math.sqrt(s2 * (1.0 / n + mx * mx / sxx))
    t = inter / se_inter if se_inter > 0 else math.inf
    log_p = _N.log_two_sided_p_from_t(t, n - 2) if n > 2 else 0.0
    return inter, slope, se_inter, math.sqrt(s2 / sxx), t, \
        _N.p_from_log(log_p), log_p


# ------------------------------------------------------------- multilevel
def multilevel(yi, vi, clusters, method="REML", X=None):
    """Three-level model: yi ~ N(x'beta, vi + tau2_within + tau2_between)
    with tau2_between shared within a cluster.  Profile (RE)ML over the
    two variance components (Nelder-Mead on log scale + boundary fits).
    """
    if method not in ("REML", "ML"):
        raise ValidationError("multilevel method must be REML or ML")
    k = len(yi)
    if k > 200:
        raise ValidationError("multilevel capped at k<=200 (dense covariance)")
    X = X or [[1.0]] * k
    p = len(X[0])
    groups = {}
    for i, c in enumerate(clusters):
        groups.setdefault(str(c), []).append(i)
    if len(groups) < 2:
        raise ValidationError("need at least two clusters")
    reml = method == "REML"

    def profile(tw, tb):
        V = [[(vi[i] + tw + tb) if i == j else
              (tb if clusters[i] == clusters[j] else 0.0)
              for j in range(k)] for i in range(k)]
        Vinv = _inverse(V)
        XtVi = _matmul(_transpose(X), Vinv)
        cov = _inverse(_matmul(XtVi, X))
        beta = _matvec(cov, _matvec(XtVi, yi))
        resid = [yi[i] - sum(X[i][j] * beta[j] for j in range(p))
                 for i in range(k)]
        quad = sum(resid[i] * Vinv[i][j] * resid[j]
                   for i in range(k) for j in range(k))
        ll = -0.5 * (_logdet_spd(V) + quad)
        if reml:
            ll -= 0.5 * _logdet_spd(_inverse(cov))
        return ll, beta, cov

    def neg_ll(u):
        try:
            return -profile(math.exp(u[0]), math.exp(u[1]))[0]
        except ExecutionError:
            return 1e300

    scale = max(statistics_median(vi), 1e-9)
    best = None
    for start in ([math.log(scale)] * 2,
                  [math.log(scale) - 4, math.log(scale) + 2],
                  [math.log(scale) + 2, math.log(scale) - 4]):
        u, val = _nelder_mead(neg_ll, start)
        if best is None or val < best[1]:
            best = (u, val)
    candidates = [(math.exp(best[0][0]), math.exp(best[0][1]))]
    # boundary candidates: one or both components zero (1-D profile)
    for fixed in ("within", "between"):
        f = (lambda u: -profile(0.0, math.exp(u))[0]) if fixed == "within" \
            else (lambda u: -profile(math.exp(u), 0.0)[0])
        u, _ = _golden_max(lambda u: -f(u), math.log(scale) - 25,
                           math.log(scale) + 15)
        candidates.append((0.0, math.exp(u)) if fixed == "within"
                          else (math.exp(u), 0.0))
    candidates.append((0.0, 0.0))
    scored = [(profile(tw, tb)[0], tw, tb) for tw, tb in candidates]
    ll, tw, tb = max(scored)
    _, beta, cov = profile(tw, tb)
    total = tw + tb
    return {"method": method, "k": k, "n_clusters": len(groups),
            "beta": beta,
            "se": [math.sqrt(max(cov[j][j], 0.0)) for j in range(p)],
            "tau2_within_cluster": tw, "tau2_between_cluster": tb,
            "tau2_total": total,
            "variance_partition_between_pct":
                100.0 * tb / total if total > 0 else None,
            "profile_loglik": ll,
            "note": "sampling variances treated as known; variance "
                    "components at the boundary (0) are common with few "
                    "clusters and do not prove absence of that level"}


def _nelder_mead(f, x0, step=1.0, iters=600, tol=1e-12):
    n = len(x0)
    pts = [list(x0)] + [[x0[j] + (step if j == i else 0.0)
                          for j in range(n)] for i in range(n)]
    vals = [f(p) for p in pts]
    for _ in range(iters):
        order = sorted(range(n + 1), key=lambda i: vals[i])
        pts = [pts[i] for i in order]
        vals = [vals[i] for i in order]
        if max(abs(vals[i] - vals[0]) for i in range(1, n + 1)) < tol:
            break
        centroid = [sum(pts[i][j] for i in range(n)) / n for j in range(n)]
        xr = [centroid[j] + (centroid[j] - pts[-1][j]) for j in range(n)]
        fr = f(xr)
        if fr < vals[0]:
            xe = [centroid[j] + 2 * (centroid[j] - pts[-1][j])
                  for j in range(n)]
            fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = [centroid[j] + 0.5 * (pts[-1][j] - centroid[j])
                  for j in range(n)]
            fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                for i in range(1, n + 1):
                    pts[i] = [pts[0][j] + 0.5 * (pts[i][j] - pts[0][j])
                              for j in range(n)]
                    vals[i] = f(pts[i])
    i = min(range(n + 1), key=lambda t: vals[t])
    return pts[i], vals[i]
