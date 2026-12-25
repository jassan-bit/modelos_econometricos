"""Read-only E17 verification from releases. No forecasting or scoring imports."""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
RIVALS = [f"E{i}" for i in range(17)] + ["E16-EQ"]
MODELS = RIVALS + ["E17"]
LEVELS = (.95, .99)
REGIMES = ("low", "middle", "high")
BAR = pd.Timedelta(hours=4)
FAMILY = len(RIVALS) * len(LEVELS)


def _require(ok, msg):
    if not ok:
        raise ValueError(msg)


def _holm(ps):
    """Step-down p-values. Unavailable tests retain their multiplicity slot."""
    _require(len(ps) == FAMILY, "Expected 36 one-sided comparisons")
    adj = np.full(FAMILY, np.nan)
    bound = 0.
    for step, i in enumerate(sorted(np.flatnonzero(np.isfinite(ps)), key=ps.__getitem__)):
        _require(0. <= ps[i] <= 1., "Invalid probability")
        bound = max(bound, (FAMILY-step)*ps[i])
        adj[i] = min(1., bound)
    return adj


def _dm(delta, slots, length):
    """Bartlett HAC from dot products of centered differences at physical lags."""
    if not np.any(delta):
        return 0., 1.
    if len(delta) <= 42:
        return np.nan, np.nan
    x = np.zeros(length)
    x[slots] = delta - delta.mean()
    # Missing pairs have zero contribution. The calendar gap still consumes lags.
    total = np.dot(x, x)
    for lag in range(1, 42):
        total += 2. * ((42-lag)/42.) * np.dot(x[lag:], x[:-lag])
    if total <= 1.e-14 * np.dot(delta, delta):
        return np.nan, np.nan
    dm = float(delta.sum()/math.sqrt(total))
    return dm, .5*math.erfc(dm/math.sqrt(2.))


def _calendar(part, n_origins):
    def dates(start, stop):
        return pd.date_range(start, stop, freq=BAR, tz="UTC", inclusive="left")
    if part == "historical":
        return dates("2025-01-01", "2025-12-25").append(dates("2026-01-01", "2026-08-25"))
    if part == "extension":
        return dates("2026-09-01", "2026-12-01")
    _require(part=="december" and 0 < n_origins <= 24*6 and n_origins%6 == 0,
             "The December sample must contain complete closed UTC days")
    return pd.date_range("2026-12-01", periods=n_origins, freq=BAR, tz="UTC")


def _keyed(df, column, labels):
    index = pd.MultiIndex.from_product([LEVELS, labels], names=["level", column])
    data = df.set_index(["level",column], verify_integrity=True)
    _require(len(data)==len(index) and data.index.difference(index).empty,
             "Missing or extra model identifiers in "+column+" table")
    return data.reindex(index)


def _sample(part, panel, ranking, pairs, weights, cuts):
    origins = _calendar(part, panel.origin.nunique())
    n = len(origins)
    full = pd.date_range(origins[0], origins[-1], freq=BAR)
    slots = full.get_indexer(origins)
    errors = {}

    def check_numbers(label, observed, reference, allow_nan=False):
        a, b = np.asarray(observed,float), np.asarray(reference,float)
        _require(a.shape==b.shape and not (np.isinf(a).any() or np.isinf(b).any()),
                 "Invalid shape or infinite values in "+label)
        np.testing.assert_allclose(a, b, rtol=1.e-10, atol=1.e-10,
                                   equal_nan=allow_nan, err_msg=part+" "+label)
        err = float(np.max(np.abs(a-b), where=np.isfinite(b), initial=0.))
        errors[label] = max(errors.get(label,0.), err)

    _require(panel.origin.dt.tz is not None and panel.target.dt.tz is not None,
             "Time zone required")
    _require((panel.target-panel.origin==BAR).all(), "Four-hour horizon mismatch")
    _require((panel.status=="ok").all(), "Unsuccessful forecast")
    grid = pd.MultiIndex.from_product([origins,MODELS,LEVELS], names=["origin","model","level"])
    panel = panel.set_index(grid.names, verify_integrity=True)
    _require(len(panel)==len(grid) and panel.index.difference(grid).empty,
             "Missing or extra origin, level or model in forecast archive")
    panel = panel.reindex(grid)
    required = ["loss_bp","var_raw_bp","var_bp","pinball_bp","hit","crossing","prior_vol6","regime"]
    _require(not panel[required].isna().any().any(), "Incomplete records")

    def values(key):
        return panel[key].to_numpy().reshape(n,len(MODELS),len(LEVELS))

    y, vol = values("loss_bp"), values("prior_vol6")
    _require(np.isfinite(y).all() and np.all(y==y[:,:1,:1]), "Inconsistent loss")
    _require(np.isfinite(vol).all() and np.all(vol>0) and np.all(vol==vol[:,:1,:1]),
             "Inconsistent ex ante volatility")
    vol = vol[:,0,0]
    state = np.where(vol<cuts[0], 0, np.where(vol<cuts[1], 1, 2))
    _require(np.all(values("regime")==np.asarray(REGIMES)[state,None,None]),
             "Regime label does not match frozen cutoffs")
    raw = values("var_raw_bp")
    ordered = np.sort(raw,axis=2)
    check_numbers("ordering_bp", values("var_bp"), ordered)
    crossed = raw[:,:,0]>raw[:,:,1]
    _require(np.all(values("crossing")==crossed[:,:,None]), "Incorrect crossing flags")
    # Combine only the ordered forecasts of the three source models.
    e14, e13, e9 = (ordered[:,j,:] for j in (14,13,9))
    check_numbers("equal_weight_bp", raw[:,-2,:], (e14+e13+e9)/3.)
    w = weights[state]
    rebuilt = e14*w[:,:,0] + e13*w[:,:,1] + e9*w[:,:,2]
    check_numbers("raw_combination_bp", raw[:,-1,:], rebuilt)
    check_numbers("final_combination_bp", ordered[:,-1,:], np.sort(rebuilt,axis=1))
    hit = y>ordered
    _require(np.all(values("hit")==hit), "Incorrect exception flags")
    levels = np.asarray(LEVELS)
    scores = np.maximum(levels*(y-ordered), (1.-levels)*(ordered-y))
    check_numbers("pinball_bp", values("pinball_bp"), scores)

    ranked = _keyed(ranking, "model", MODELS)
    comparisons = _keyed(pairs, "rival", RIVALS)
    for df in (ranked, comparisons):
        if "n" in df.columns:
            _require((df.n==n).all(), "Sample size mismatch")
    pvalues, gains, result = [], [], {}
    for k, c in enumerate(LEVELS):
        tab = ranked.loc[c]
        mean = scores[:,:,k].mean(axis=0)
        count = hit[:,:,k].sum(axis=0)
        check_numbers("mean_score_bp", tab.pinball_bp, mean)
        check_numbers("exception_count", tab.exceptions, count)
        check_numbers("exception_rate", tab.rate, count/n)
        check_numbers("rank_permutation", np.sort(tab["rank"]), np.arange(1,len(MODELS)+1))
        order = np.argsort(tab["rank"].to_numpy())
        check_numbers("rank_order", mean[order], np.sort(mean))
        result[str(c)] = dict(e17_rank=int(tab.loc["E17","rank"]),
                              e17_exceptions=int(count[-1]), e17_pinball_bp=float(mean[-1]),
                              e16_eq_rank=int(tab.loc["E16-EQ","rank"]), best=MODELS[order[0]])
        for j, rival in enumerate(RIVALS):
            d = scores[:,j,k]-scores[:,-1,k]
            statistic, probability = _dm(d, slots, len(full))
            row = comparisons.loc[(c,rival)]
            check_numbers("gain_bp", row.gain_bp, d.mean())
            check_numbers("gain_pct", row.gain_pct, 100.*(1.-mean[-1]/mean[j]))
            check_numbers("dm", row.dm, statistic, allow_nan=True)
            check_numbers("p_one", row.p_one, probability, allow_nan=True)
            pvalues.append(probability)
            gains.append(d.mean())
    adjusted = _holm(pvalues)
    check_numbers("p_holm", comparisons.p_holm, adjusted, allow_nan=True)
    wins = ((np.asarray(gains)>0)&(adjusted<=.05)).reshape(len(LEVELS),len(RIVALS))
    for k,c in enumerate(LEVELS):
        result[str(c)]["favorable_rivals"] = [name for name, win in zip(RIVALS,wins[k]) if win]
    return dict(origins=n, records=len(panel), calendar_gap_bars=len(full)-n,
                regime_counts={name:int((state==i).sum()) for i,name in enumerate(REGIMES)},
                crossings_e17=int(crossed[:,-1].sum()), rankings_verified=len(ranked),
                comparisons_verified=len(comparisons), holm_wins=int(wins.sum()),
                levels=result, max_abs_error=errors)


def check(out):
    """Rebuild every comparison from the stored forecast panel for each sample."""
    out = Path(out)
    frozen = json.loads((ROOT/"freeze.json").read_text())
    weights, cuts = np.asarray(frozen["weights"],float), np.asarray(frozen["cuts"],float)
    _require(weights.shape==(3,2,3) and np.isfinite(weights).all()
             and weights.min()>=-1.e-10, "Invalid frozen weights")
    np.testing.assert_allclose(weights.sum(axis=2), 1., atol=1.e-10, rtol=0)
    _require(cuts.shape==(2,) and np.isfinite(cuts).all() and 0.<cuts[0]<cuts[1],
             "Invalid frozen volatility cutoffs")
    parts = ["historical","extension"]
    if (out/"december_panel.parquet").is_file():
        parts.append("december")
    return {part:_sample(
        part, pd.read_parquet(out/f"{part}_panel.parquet"),
        pd.read_csv(out/f"{part}_ranking.csv",float_precision="round_trip"),
        pd.read_csv(out/f"{part}_pairs.csv",float_precision="round_trip"),
        weights, cuts) for part in parts}


if __name__=="__main__":
    print(json.dumps(check(ROOT/"results"), indent=2, allow_nan=False))
