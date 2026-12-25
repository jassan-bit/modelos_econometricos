"""Inference on the common, chronologically ordered 4-hour forecast panel.

The score is in basis points. Positive T12 differences favour E15.
See docs/infer.md for estimands, edge cases and assumptions.
"""
from pathlib import Path
from itertools import combinations
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import xlogy, expit
from scipy.stats import binomtest, chi2, norm

LEVELS = (0.95, 0.99)
PRIMARY = frozenset((0, 1, 2, 3, 4, 6, 7, 8, 9, 10))
SEED, REPS, LAG, BLOCKS = 42, 4999, 41, (42, 18, 84)
BAR = pd.Timedelta(hours=4)
NA = float("nan")


def _grid(times):
    t = pd.DatetimeIndex(times)
    if not len(t) or t.tz is None or t.hasnans or t.has_duplicates or not t.is_monotonic_increasing:
        raise ValueError("Need unique, ordered, timezone-aware forecast origins")
    t = t.tz_convert("UTC")
    if not t.equals(t.floor("4h")):
        raise ValueError("Origins must belong to the UTC four-hour grid")
    return np.asarray((t - t[0]) // BAR, dtype=int)


def _panel(times, y, q):
    g = _grid(times)
    y, q = np.asarray(y, float), np.asarray(q, float)
    if y.shape != (len(g),) or q.shape != (len(g), 16, 2):
        raise ValueError("Expected y[N], q[N,16,2] at the supplied origins")
    if not np.isfinite(y).all() or np.isinf(q).any() or (q[:, :, 1] < q[:, :, 0]).any():
        raise ValueError("Require finite losses, no infinite forecasts and ordered quantiles")
    # A wholly unavailable model retains its slot. Mixed missingness must be
    # resolved upstream, once, with the audit of the common calendar.
    ok = np.isfinite(q).all(axis=(0, 2))
    if not np.isnan(q[:, ~ok, :]).all():
        raise ValueError("Partially missing forecasts: supply the audited common panel")
    return g, y, q, ok


def _holm(p):
    """Unavailable tests keep their multiplicity slot but no reported p-value."""
    p = np.asarray(p, float)
    order = np.argsort(np.where(np.isfinite(p), p, 1.), kind="stable")
    adjusted = np.empty_like(p)
    adjusted[order] = np.minimum(1., np.maximum.accumulate(
        np.nan_to_num(p[order], nan=1.) * np.arange(p.size, 0, -1)))
    adjusted[~np.isfinite(p)] = np.nan
    return adjusted


def _hac(g, x):
    """Bartlett long-run covariance via rolling sums on a zero-padded time grid."""
    n = len(g)
    z = np.zeros((g[-1] + LAG + 2, x.shape[1]))
    z[g + 1] = x - x.mean(axis=0)
    np.cumsum(z, axis=0, out=z)
    # Each dot product at physical lag k appears (42 - k) times.
    w = z[1:].copy()
    w[LAG + 1:] -= z[1:-(LAG + 1)]
    return (w.T @ w) / ((LAG + 1) * n)


def _dm(g, d):
    if not np.isfinite(d).all():
        return NA, NA, NA, "missing"
    scale = float(np.max(np.abs(d)))
    if scale == 0:
        return 0., 1., 1., "exact_tie"
    if len(g) <= LAG + 1:
        return NA, NA, NA, "too_short"
    s = d / scale
    lrv = _hac(g, s[:, None])[0, 0]
    if not np.isfinite(lrv) or lrv <= 1.e-14 * np.mean(s*s):
        return NA, NA, NA, "degenerate"
    dm = s.mean() * np.sqrt(len(g) / lrv)
    return dm, 2 * norm.sf(abs(dm)), norm.sf(dm), "ok"


def compare(times, d):
    """Return signed HAC DM and its two-sided normal-reference p-value."""
    g, d = _grid(times), np.asarray(d, float)
    if d.shape != (len(g),):
        raise ValueError("Need one score difference per origin")
    return _dm(g, d)[:2]


def _ll(k, n, p=None):
    if n == 0:
        return 0.
    if p is None:
        p = k / n
    return xlogy(k, p) + xlogy(n-k, 1-p)


def _coverage(g, y, v, c):
    if not np.isfinite(v).all():
        return dict(status="missing")
    n, ex = len(g), 1-c
    h = (y > v).astype(int)
    k = int(h.sum())
    lr_uc = max(0., 2*(_ll(k, n) - _ll(k, n, ex)))
    exact = binomtest(k, n, ex)
    ci = exact.proportion_ci(.95, method="exact")
    adjacent = np.diff(g) == 1
    n00, n01, n10, n11 = np.bincount(
        (2*h[:-1] + h[1:])[adjacent], minlength=4)
    n0, n1 = n00+n01, n10+n11
    lk = n01 + n11
    lr_ind = lr_cc = NA
    if n0 and n1 and 0 < lk < n0+n1:
        markov = _ll(n01, n0) + _ll(n11, n1)
        lr_ind = max(0., 2 * (markov - _ll(lk, n0+n1)))
        lr_cc = lr_uc + lr_ind
    # DQ targets joint predictability by strictly earlier hits and current VaR.
    idx = np.flatnonzero(g[4:] - g[:-4] == 4) + 4
    dq = p_dq = NA
    rank = 0
    if len(idx) > 6:
        z = h - ex
        X = np.column_stack([np.ones(len(idx)), *(z[idx-j] for j in range(1,5)),
                             v[idx] - v[idx].mean()])
        X /= np.maximum(np.linalg.norm(X, axis=0), 1.e-15)
        b, _, rank, _ = np.linalg.lstsq(X, z[idx], rcond=1.e-10)
        if rank == 6:
            dq = np.sum((X @ b)**2) / (ex * c)
            p_dq = chi2.sf(dq, rank)
    return dict(status="ok", mean_var_bp=v.mean(), exceptions=k, expected=n*ex,
                rate=k/n, rate_low=ci.low, rate_high=ci.high, p_exact=exact.pvalue,
                n00=n00, n01=n01, n10=n10, n11=n11, rare_pairs=(n0+n1)*ex**2 < 5,
                lr_uc=lr_uc, p_uc=chi2.sf(lr_uc, 1), lr_ind=lr_ind,
                p_ind=chi2.sf(lr_ind, 1), lr_cc=lr_cc, p_cc=chi2.sf(lr_cc, 2),
                dq=dq, p_dq=p_dq, dq_n=len(idx), dq_rank=rank)


def _bootstrap(g, x, size):
    """Aligned circular calendar blocks, with an exact-length final block."""
    m, p = g[-1]+1, x.shape[1]
    result = np.full((REPS, p), np.nan)
    if m <= size or len(g) <= LAG + 1:
        return result
    valid = np.isfinite(x).all(axis=0)
    a = np.zeros((m, valid.sum()+1))
    a[g, :-1], a[g, -1] = x[:, valid], 1.
    sums = np.vstack((np.zeros(a.shape[1]), a, a[:size])).cumsum(axis=0)
    blocks = sums[size:size+m] - sums[:m]
    many, last = divmod(m, size)
    if last:
        end = sums[last:last+m] - sums[:m]
    rng = np.random.default_rng(SEED)
    for start in range(0, REPS, 128):
        stop = min(start+128, REPS)
        indices = rng.integers(m, size=(stop-start, many+bool(last)))
        agg = blocks[indices[:, :many]].sum(axis=1)
        if last:
            agg += end[indices[:, -1]]
        if (agg[:, -1] == 0).any():
            raise ValueError("Empty bootstrap replicate. The calendar is too sparse.")
        result[start:stop, valid] = agg[:, :-1] / agg[:, -1:]
    return result


def _mcs(score, draws):
    """Hansen, Lunde and Nason TR test and eR removal rule."""
    ids = np.where(np.isfinite(score).all(axis=0))[0]
    result = {i: dict(mcs_p=NA, in_mcs_95=False, in_mcs_90=False,
                      status="missing") for i in range(16)}
    # Group exact duplicates so they receive identical inclusion decisions.
    groups = []
    for i in ids:
        for group in groups:
            if np.array_equal(score[:, group[0]], score[:, i]):
                group.append(i)
                break
        else:
            groups.append([i])
    if not groups:
        return result
    reps = [group[0] for group in groups]
    mu = score[:, reps].mean(axis=0)
    count = len(reps)
    stats = np.zeros((count, count))
    ref = np.zeros((REPS, count, count))
    for i, j in combinations(range(count), 2):
        draws_ij = draws[:, reps[i]] - draws[:, reps[j]]
        delta = mu[i] - mu[j]
        centered = draws_ij - delta
        se = np.sqrt(np.mean(centered**2))
        if not np.isfinite(se) or se <= 1.e-12 * max(abs(mu[i]), abs(mu[j])):
            for k in ids:
                result[k].update(status="undefined_studentization")
            return result
        stats[i, j], stats[j, i] = delta / se, -delta / se
        ref[:, i, j] = ref[:, j, i] = np.abs(centered) / se
    active, adjusted = list(range(count)), 0.
    while active:
        s = stats[np.ix_(active, active)]
        t = s.max()
        worst = active[np.argmax(s.max(axis=1))]
        if len(active) > 1:
            ii, jj = np.array(list(combinations(active, 2))).T
            sims = ref[:, ii, jj].max(axis=1)
            p = (1 + np.sum(sims >= t)) / (REPS + 1)
        else:
            p = 1.
        adjusted = max(adjusted, p)
        for i in groups[worst]:
            result[i] = dict(status="ok", step=count-len(active)+1,
                             remaining=sum(len(groups[j]) for j in active),
                             statistic=t, step_p=p, mcs_p=adjusted,
                             in_mcs_95=adjusted > .05, in_mcs_90=adjusted > .1,
                             tied_models=len(groups[worst]))
        active.remove(worst)
    return result


def _challenge(g, s, c, sims):
    rows = []
    for i in range(15):
        d = s[:, i] - s[:, 15]
        dm, _, p, status = _dm(g, d)
        bad = norm.cdf(dm) if status == "ok" else p
        rival, challenger = s[:, i].mean(), s[:, 15].mean()
        r = dict(level=c, rival=f"E{i}", n=len(g),
                 family="primary" if i in PRIMARY else "secondary",
                 score_rival_bp=rival, score_e15_bp=challenger,
                 gain_bp=d.mean(), gain_pct=100*d.mean()/rival if rival > 0 else NA,
                 dm=dm, p_one=p, p_reverse=bad, status=status)
        for block, b in sims.items():
            suffix = "" if block == BLOCKS[0] else f"_{block}"
            den = b[:, i]
            diff = den - b[:, 15]
            pct = 100*diff/den if np.all(den > 0) else np.full(REPS, NA)
            for unit, vec in (("bp",diff), ("pct",pct)):
                lo, hi = np.quantile(vec, [.025,.975], method="linear")
                r["ci_low_"+unit+suffix], r["ci_high_"+unit+suffix] = lo, hi
        rows.append(r)
    return rows


def evaluate(times, y, q, outdir):
    """Write T07_coverage, T08_pairs, T12_challenge and MCS as CSV."""
    g, y, q, _ = _panel(times, y, q)
    out = Path(outdir)
    coverage, pairs, challenge, mcs = [], [], [], []
    for h, c in enumerate(LEVELS):
        u = y[:, None]-q[:, :, h]
        s = u * (c - (u < 0))
        sims = {b: _bootstrap(g, s, b) for b in BLOCKS}
        sets = _mcs(s, sims[BLOCKS[0]])
        for i in range(16):
            common = dict(level=c, model=f"E{i}", n=len(g))
            coverage.append(dict(**common, **_coverage(g, y, q[:, i, h], c)))
            mcs.append(dict(**common, **sets[i]))
        for i, j in combinations(range(16), 2):
            d = s[:, i] - s[:, j]
            dm, p, _, status = _dm(g, d)
            pairs.append(dict(level=c, model_i=f"E{i}", model_j=f"E{j}",
                              n=len(g), mean_diff_bp=d.mean(), dm=dm, p_two=p,
                              status=status))
        challenge.extend(_challenge(g, s, c, sims))
    pair = pd.DataFrame(pairs)
    pair["p_holm"] = pair.groupby("level")["p_two"].transform(_holm)
    ch = pd.DataFrame(challenge)
    for raw, adj in (("p_one", "p_holm"), ("p_reverse", "p_holm_reverse")):
        ch[adj] = ch.groupby("family")[raw].transform(_holm)
    ch["decision"] = np.select(
        [(ch.gain_bp > 0) & (ch.p_holm <= .05),
         (ch.gain_bp < 0) & (ch.p_holm_reverse <= .05)],
        ["favorable", "adverse"], default="inconclusive")
    for name, frame in (("T07_coverage", pd.DataFrame(coverage)),
                        ("T08_pairs", pair), ("T12_challenge", ch),
                        ("MCS", pd.DataFrame(mcs))):
        frame.to_csv(out / (name+".csv"), index=False)


def _cqfe(g, y, forecasts, c):
    """Two-step smooth GMM, free intercept. Test the two slope restrictions."""
    k = np.flatnonzero(np.diff(g) == 1) + 1
    n = len(k)
    result = dict(n=n, status="missing", eta_standardized=max(n,1)**(-1./3.),
                  intercept_bp=NA, beta_e0=NA, beta_rival=NA,
                  wald=NA, p_raw=NA, j_stat=NA, j_p=NA)
    if not np.isfinite(forecasts).all():
        return result
    if n <= LAG + 1:
        return dict(result, status="too_short")
    scale = np.std(y[k])
    # The lagged outcome belongs to a completed bar. Never use y[k] in Z.
    raw = np.column_stack([forecasts[k], y[k-1]])
    center, sd = raw.mean(axis=0), raw.std(axis=0)
    if scale <= 0 or np.any(sd <= 0):
        return dict(result, status="constant_variable")
    z = np.column_stack([np.ones(n), (raw-center)/sd])
    if np.linalg.cond(z) > 1.e8:
        return dict(result, status="collinear_instruments")
    x, target = z[:, :3], y[k]/scale
    gc = g[k]-g[k[0]]
    eta = result["eta_standardized"]

    def moments(theta, bandwidth, jac=False):
        u = (target - x@theta) / bandwidth
        # Stable approximation of min(u,0) at the nondifferentiable join.
        v = -1.e-6 * np.logaddexp(0., -1.e6 * u)
        m = z * (c + np.expm1(v))[:, None]
        if jac:
            w = expit(-1.e6 * u) * np.exp(v)
            return m.mean(axis=0), -(z.T @ (x * w[:, None])) / (n*bandwidth)
        return m

    def fit(start, root_w, width):
        def objective(theta):
            m, j = moments(theta, width, jac=True)
            v = root_w @ m
            return .5*(v@v), (root_w@j).T @ v
        opt = minimize(objective, start, jac=True, method="BFGS",
                       options=dict(gtol=1.e-8, maxiter=180))
        opt.derivative = root_w @ moments(opt.x, width, jac=True)[1]
        return opt

    def solve(starts, root_w, warm):
        candidates = []
        for theta in starts:
            if warm:  # continuation only, last objective always uses eta
                theta = fit(theta, root_w, 3*eta).x
            opt = fit(theta, root_w, eta)
            if opt.success and np.isfinite(opt.fun):
                candidates.append(opt)
        if not candidates:
            raise ValueError("optimizer_failed")
        return min(candidates, key=lambda opt: opt.fun)

    starts = []
    for weight in (0., .5, 1.):
        slopes = np.array([1.-weight, weight])*sd[:2]/scale
        intercept = np.quantile(target-x[:, 1:]@slopes, c)
        starts.append(np.r_[intercept, slopes])
    first = solve(starts, np.eye(4), True)
    s = _hac(gc, moments(first.x, eta))
    if np.linalg.cond(s) > 1.e10:
        return dict(result, status="singular_hac")
    root_w = np.linalg.inv(np.linalg.cholesky(s))
    last = solve([first.x, *starts], root_w, False)
    slope = last.x[1:]*scale/sd[:2]
    result.update(beta_e0=slope[0], beta_rival=slope[1],
                  intercept_bp=last.x[0]*scale - center[:2]@slope,
                  opt1=np.linalg.norm(first.jac, ord=np.inf),
                  opt2=np.linalg.norm(last.jac, ord=np.inf),
                  jac_cond=np.linalg.cond(last.derivative))
    # A solver may stop on a plateau or at a kink without identifying slopes.
    if (np.linalg.cond(first.derivative) > 1.e7 or result["jac_cond"] > 1.e7
            or np.linalg.norm(last.derivative) < 1.e-8):
        return dict(result, status="weak_jacobian")
    if result["opt1"] > 1.e-8 or result["opt2"] > 1.e-8:
        return dict(result, status="nonstationary_solution")
    # Sandwich uses the final HAC matrix and the actual second-step weights.
    a = np.linalg.pinv(last.derivative) @ root_w
    sandwich = a @ _hac(gc, moments(last.x, eta)) @ a.T / n
    back = np.diag(scale/sd[:2])
    cov = back @ sandwich[1:, 1:] @ back
    if np.linalg.cond(cov) > 1.e10:
        return dict(result, status="singular_slope_covariance")
    np.linalg.cholesky(cov)
    delta = slope - [1., 0.]
    wald = delta @ np.linalg.solve(cov, delta)
    j = 2*n*last.fun
    if not np.isfinite(wald+j) or wald < 0:
        return dict(result, status="invalid_statistic")
    result.update(j_stat=j, j_p=chi2.sf(j, 1), wald=wald, p_raw=chi2.sf(wald, 2),
                  status="exploratory")
    return result


def gk(times, y, q, outdir):
    """Write exploratory CQFE diagnostics for E0 versus each E1 through E14."""
    g, y, q, _ = _panel(times, y, q)
    rows = []
    for h, c in enumerate(LEVELS):
        for i in range(1,15):
            try:
                d = _cqfe(g, y, q[:, [0,i], h], c)
            except (ValueError, np.linalg.LinAlgError, FloatingPointError) as exc:
                d = dict(status="fit_error", error=str(exc), n=np.sum(np.diff(g)==1),
                         p_raw=NA, wald=NA)
            rows.append(dict(level=c, rival=f"E{i}", **d))
    frame = pd.DataFrame(rows)
    frame["p_holm"] = _holm(frame.p_raw)
    frame.to_csv(Path(outdir)/"GK.csv", index=False)


def selftest():
    """Deterministic unit and integration checks without project data."""
    from tempfile import TemporaryDirectory
    rng = np.random.default_rng(SEED)
    times = pd.date_range("2015-01-01", periods=4380, freq="4h", tz="UTC")
    n = len(times)
    scale = 100*np.exp(rng.normal(size=n)*.3)
    y = scale*rng.normal(size=n)
    q = np.array([1.645,2.326])[None,None,:] * (
        scale[:,None,None]*rng.uniform(.80,1.2,size=(n,16,1)))
    q[:,0] = scale[:,None]*[1.645,2.326]
    q[:,4] = q[:,0]
    q[:,15] = q[:,1]
    q[:,14] = np.nan
    np.testing.assert_allclose(_holm([.01, .03, .02, NA]), [.04, .06, .06, NA])
    assert compare(times, np.zeros(n)) == (0., 1.)
    assert np.isnan(compare(times, np.ones(n))[0])
    test_t = times[:240].delete([17,18,19,87])
    grid = _grid(test_t)
    x = rng.normal(size=(len(grid), 3))
    a = np.zeros((240,3))
    a[grid] = x - x.mean(axis=0)
    direct = a.T@a
    for lag in range(1,LAG+1):
        cross = a[lag:].T @ a[:-lag]
        direct += (1-lag/(LAG+1))*(cross+cross.T)
    np.testing.assert_allclose(_hac(grid,x), direct/len(grid), atol=1.e-12)
    draws = _bootstrap(grid, x, 42)
    starts = np.random.default_rng(SEED).integers(240, size=(5,6))
    a[:] = NA
    a[grid] = x
    indices = ((starts[...,None] + np.arange(42)) % 240).reshape(5,-1)[:,:240]
    np.testing.assert_allclose(draws[:5], np.nanmean(a[indices],axis=1), atol=1.e-12)
    cov = _coverage(grid, x[:,0], x[:,1], .95)
    assert cov["dq_n"] == len(grid) - 12
    assert sum(cov[k] for k in ("n00","n01","n10","n11")) == len(grid)-3
    with TemporaryDirectory() as folder:
        evaluate(times, y, q, folder)
        gk(times, y, q, folder)
        t7,t8,t12,mc,gkt = [pd.read_csv(Path(folder)/(name+".csv"))
                             for name in ("T07_coverage","T08_pairs","T12_challenge",
                                          "MCS","GK")]
        assert list(map(len,(t7,t8,t12,mc,gkt))) == [32,240,30,32,28]
        assert len(t12[t12.family=="primary"]) == 20
        tie = t12[t12.rival=="E1"]
        assert (tie.p_holm==1.).all() and (tie.gain_bp==0).all()
        assert (tie.decision=="inconclusive").all()
        assert (t12[t12.rival=="E14"].status=="missing").all()
        valid = mc[mc.status=="ok"]
        assert len(valid) == 30
        for _, group in valid.groupby("level"):
            assert group.sort_values("step").mcs_p.is_monotonic_increasing
            assert group.mcs_p.max() == 1.
            assert group[group.model.isin(["E1","E15"])].mcs_p.nunique()==1
        assert (gkt[gkt.rival=="E4"].status=="collinear_instruments").all()
        assert gkt[gkt.rival.isin(["E4","E14"])].p_holm.isna().all()
        assert gkt[gkt.status=="exploratory"].p_raw.between(0.,1.).all()
        assert (gkt.status=="exploratory").sum() >= 20
        return dict(n=n, hac_max_abs_error=float(np.max(np.abs(_hac(grid,x)-direct/len(grid)))),
                    gk_status=gkt.status.value_counts().to_dict())


if __name__ == "__main__":
    print(selftest())
