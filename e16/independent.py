"""Read-only E16 audit, independent of model fitting and scoring routines."""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
MODELS = [f"E{i}" for i in range(17)]
LEVELS = (.95, .99)
FOUR_HOURS = pd.Timedelta(hours=4)


def _require(test, message):
    if not test:
        raise ValueError(message)


def _holm(ps):
    """Holm adjustment across both quantiles, retaining every comparison."""
    _require(len(ps) == 32, "Each sample must have 32 one-sided comparisons")
    _require(all(0 <= x <= 1 for x in ps), "Invalid probability")
    adjusted = np.zeros(32)
    bound = 0.
    for rank, j in enumerate(sorted(range(32), key=ps.__getitem__)):
        bound = max(bound, (32-rank)*ps[j])
        adjusted[j] = min(1., bound)
    return adjusted


def _dm(d, slots, length):
    """One-sided DM on rival minus E16. Demean only at observed origins."""
    if np.all(d == 0):
        return 0., 1.
    x = np.zeros(length)
    x[slots] = d - d.mean()
    # At a physical lag k only exact pairs contribute. No compressed gaps.
    total = np.dot(x, x)
    for k in range(1, 42):
        total += 2. * ((42-k) / 42.) * np.dot(x[k:], x[:-k])
    _require(len(d) > 42 and total > 1.e-14 * d.dot(d),
             "Degenerate nonzero difference or too few observations")
    dm = float(d.sum() / math.sqrt(total))
    return dm, .5 * math.erfc(dm / math.sqrt(2.))


def _calendar(part):
    def dates(start, stop):
        return pd.date_range(start, stop, freq=FOUR_HOURS, tz="UTC", inclusive="left")
    if part == "historical":
        return dates("2025-01-01","2025-12-25").append(dates("2026-01-01","2026-08-25"))
    if part == "extension":
        return dates("2026-09-01","2026-12-01")
    raise ValueError("Unknown evaluation period")


def _sample(part, base, challenger, ranking, pairs, weights):
    origins = _calendar(part)
    n = len(origins)
    full = pd.date_range(origins[0], origins[-1], freq=FOUR_HOURS)
    slots = full.get_indexer(origins)
    errors = {}

    def check_numbers(key, observed, reference):
        a, b = np.asarray(observed,float), np.asarray(reference,float)
        _require(np.isfinite(a).all() and np.isfinite(b).all(), "Invalid "+key)
        np.testing.assert_allclose(a,b,atol=1.e-10,rtol=1.e-10,err_msg=part+" "+key)
        errors[key] = max(errors.get(key,0.), float(np.max(np.abs(a-b))))

    _require(len(base)==32*n and set(base.model)==set(MODELS[:-1]),"Wrong base panel")
    _require(len(challenger)==2*n and set(challenger.model)=={"E16"},"Wrong E16 panel")
    panel = pd.concat([base,challenger], ignore_index=True)
    _require(panel.origin.dt.tz is not None and panel.target.dt.tz is not None,
             "Forecast dates require a time zone")
    _require((panel.target-panel.origin==FOUR_HOURS).all(),"Target horizon mismatch")
    _require((panel.status=="ok").all(),"Unsuccessful forecasts")
    keys = ["origin","model","level"]
    grid = pd.MultiIndex.from_product([origins, MODELS, LEVELS], names=keys)
    panel = panel.set_index(keys,verify_integrity=True)
    _require(panel.index.difference(grid).empty,"Unexpected origin, model or level")
    panel = panel.reindex(grid)
    _require(not panel[["loss_bp","var_raw_bp","var_bp","pinball_bp","hit","crossing"]]
             .isna().any().any(), "Incomplete test records")

    def values(key):
        return panel[key].to_numpy().reshape(n,17,2)

    y = values("loss_bp")
    _require(np.all(y==y[:, :1, :1]), "Inconsistent realized loss at a common origin")
    raw = values("var_raw_bp")
    pred = np.sort(raw,axis=2)
    check_numbers("ordering_bp", values("var_bp"), pred)
    cross = raw[:,:,0]>raw[:,:,1]
    _require(np.all(values("crossing")==cross[:,:,None]), "Wrong crossing flags")
    # Independent reconstruction using each constituent's ordered VaR.
    mix = sum(pred[:,j,:]*weights[:,k] for k,j in enumerate((14,13,9)))
    check_numbers("raw_combination_bp",raw[:,16,:],mix)
    check_numbers("final_combination_bp",pred[:,16,:],np.sort(mix,axis=1))
    hits = y>pred
    _require(np.all(values("hit")==hits),"Inconsistent exception flags")
    levels = np.asarray(LEVELS)
    scores = np.maximum(levels*(y-pred),(1.-levels)*(pred-y))
    check_numbers("pinball_bp",values("pinball_bp"),scores)

    def keyed(df, column, names):
        index = pd.MultiIndex.from_product([LEVELS,names], names=["level",column])
        data = df.set_index(["level",column],verify_integrity=True)
        _require(len(data)==len(index) and data.index.difference(index).empty,
                 "Invalid identifiers in "+column+" table")
        return data.reindex(index)

    ranked = keyed(ranking, "model", MODELS)
    comparisons = keyed(pairs, "rival", MODELS[:-1])
    pvalues, gains, result = [], [], {}
    for k, c in enumerate(LEVELS):
        tab = ranked.loc[c]
        mean = scores[:,:,k].mean(axis=0)
        count = hits[:,:,k].sum(axis=0)
        check_numbers("mean_score_bp",tab.pinball_bp,mean)
        check_numbers("exception_count",tab.exceptions,count)
        check_numbers("exception_rate",tab.rate,count/n)
        # A tie can occupy any of the positions spanned by its group.
        check_numbers("rank_permutation",np.sort(tab["rank"]),np.arange(1,18))
        order = np.argsort(tab["rank"].to_numpy())
        check_numbers("rank_order",mean[order],np.sort(mean))
        result[str(c)] = dict(e16_rank=int(tab.loc["E16","rank"]),
                              e16_exceptions=int(count[16]),e16_pinball_bp=float(mean[16]),
                              best=MODELS[order[0]])
        for j, rival in enumerate(MODELS[:-1]):
            d = scores[:,j,k] - scores[:,16,k]
            statistic, probability = _dm(d, slots, len(full))
            row = comparisons.loc[(c,rival)]
            check_numbers("gain_bp",row.gain_bp,d.mean())
            check_numbers("gain_pct",row.gain_pct,100.*(1.-mean[16]/mean[j]))
            check_numbers("dm",row.dm,statistic)
            check_numbers("p_one",row.p_one,probability)
            pvalues.append(probability)
            gains.append(d.mean())
    adjusted = _holm(pvalues)
    check_numbers("p_holm",comparisons.p_holm,adjusted)
    wins = (np.asarray(gains)>0)&(adjusted<=.05)
    for k,c in enumerate(LEVELS):
        result[str(c)]["favorable_rivals"] = [MODELS[j] for j in range(16) if wins[16*k+j]]
    return dict(origins=n,records=len(panel),calendar_gap_bars=len(full)-n,
                rankings_verified=34,comparisons_verified=32,holm_wins=int(wins.sum()),
                levels=result,max_abs_error=errors)


def check(directory):
    """Check both locked samples in directory and return JSON-safe diagnostics."""
    directory = Path(directory)
    parts = ("historical","extension")
    files = [directory/(part+"_"+suffix) for part in parts
             for suffix in ("E16.parquet","ranking.csv","pairs.csv")]
    files += [directory/"extension_base.parquet", ROOT/"freeze.json"]
    _require(all(p.is_file() for p in files), "Both completed samples and freeze required")
    weights = np.asarray(json.loads((ROOT/"freeze.json").read_text())["weights"],dtype=float)
    _require(weights.shape==(2,3) and np.isfinite(weights).all()
             and weights.min()>=-1.e-10, "Invalid frozen weights")
    np.testing.assert_allclose(weights.sum(axis=1),1.,rtol=0,atol=1.e-10)
    chunks = sorted((ROOT.parent/"forecasts"/"test").glob("bars_*.parquet"))
    _require(bool(chunks), "Historical forecasts missing")
    audits = {}
    for part in parts:
        if part=="historical":
            base = pd.concat([pd.read_parquet(path) for path in chunks],ignore_index=True)
        else:
            base = pd.read_parquet(directory/"extension_base.parquet")
        audits[part] = _sample(
            part,base,pd.read_parquet(directory/(part+"_E16.parquet")),
            pd.read_csv(directory/(part+"_ranking.csv"),float_precision="round_trip"),
            pd.read_csv(directory/(part+"_pairs.csv"),float_precision="round_trip"),
            weights)
    return audits


if __name__ == "__main__":
    print(json.dumps(check(ROOT/"results"),indent=2,allow_nan=False))
