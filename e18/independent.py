"""Reconstruct E18 and verify results with no forecasting or inference imports."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

HOME = Path(__file__).resolve().parent
ARCHIVE = HOME.parent / "e17"
RIVALS = [f"E{i}" for i in range(17)] + ["E16-EQ", "E17"]
MODELS = RIVALS + ["E18"]
SOURCES = {0.95: "E17", 0.99: "E16-EQ"}
BAR = pd.Timedelta(hours=4)
WINDOWS = {
    "historical": [("2025-01-01", "2025-12-25"), ("2026-01-01", "2026-08-25")],
    "extension": [("2026-09-01", "2026-12-01")],
    "december": [("2026-12-01", "2026-12-25")],
}


def _require(condition, msg):
    if not condition:
        raise ValueError(msg)


def _calendar(part):
    intervals = [pd.date_range(a, b, inclusive="left", freq=BAR, tz="UTC")
                 for a, b in WINDOWS[part]]
    return intervals[0].append(intervals[1:])


def _dm(d, slots):
    """Bartlett-weighted autocovariances on the physical grid, including gaps."""
    x = np.zeros(slots[-1] + 1)
    x[slots] = d - d.mean()
    total = np.dot(x, x)
    for lag in range(1, 42):
        total += 2 * (1 - lag / 42) * np.dot(x[lag:], x[:-lag])
    _require(total > 1.e-14 * np.dot(d, d), "Degenerate non-identity contrast")
    z = d.sum() / math.sqrt(total)
    return z, 0.5 * math.erfc(z / math.sqrt(2)), 0.5 * math.erfc(-z / math.sqrt(2))


def _holm(probs, size=36):
    """Monotone step-down correction of a single family of non-identity contrasts."""
    _require(len(probs) == size, f"Expected {size} genuine contrasts")
    bound, adjusted = 0., {}
    for step, key in enumerate(sorted(probs, key=probs.get)):
        bound = max(bound, (len(probs) - step) * probs[key])
        adjusted[key] = min(1., bound)
    return adjusted


def _align(data, **labels):
    keys = pd.MultiIndex.from_product(labels.values(), names=list(labels))
    indexed = data.set_index(list(labels), verify_integrity=True)
    _require(len(indexed) == len(keys) and indexed.index.difference(keys).empty,
             f"Unexpected origin, model or level in {list(labels)}")
    return indexed.reindex(keys)


def _joint(scores, slots, read_table, close):
    """Audit the equally weighted pair of scores and its own Holm family."""
    n = len(scores)
    table = read_table("joint_ranking").set_index("model", verify_integrity=True)
    pairs = read_table("joint_pairs").set_index("rival", verify_integrity=True)
    _require(set(table.index) == set(MODELS) and set(pairs.index) == set(RIVALS),
             "Unexpected joint ranking or comparison labels")
    table = table.loc[MODELS]
    _require((table.n == n).all() and (pairs.n == n).all() and (pairs.status == "ok").all(),
             "Invalid joint sample")
    loss = (scores[:, :, 0] + scores[:, :, 1]) * .5
    mu = np.array([math.fsum(col) / n for col in loss.T])
    places = np.array([1 + (mu < avg).sum() for avg in mu])
    close("joint_rank", table["rank"], places)
    close("joint_score_bp", table.pinball_bp, mu)
    close("joint_QSS", table.QSS, 1 - mu / mu[0])
    close("joint_gain_E0_pct", table.gain_E0_pct, 100 * (1 - mu / mu[0]))
    probs, reverse = {}, {}
    for j, rival in enumerate(RIVALS):
        row = pairs.loc[rival]
        d = loss[:, j] - loss[:, -1]
        dm, probs[rival], reverse[rival] = _dm(d, slots)
        close("joint_rival_bp", row.rival_bp, mu[j])
        close("joint_E18_bp", row.E18_bp, mu[-1])
        close("joint_gain_bp", row.gain_bp, d.mean())
        close("joint_gain_pct", row.gain_pct, 100 * (1 - mu[-1] / mu[j]))
        close("joint_dm", row.dm, dm)
        close("joint_p_one", row.p_one, probs[rival])
        close("joint_p_reverse", row.p_reverse, reverse[rival])
        close("joint_p_two", row.p_two, 2 * min(probs[rival], reverse[rival]))
    adjusted, deterioration = _holm(probs, 19), _holm(reverse, 19)
    winners = []
    for j, rival in enumerate(RIVALS):
        row = pairs.loc[rival]
        close("joint_p_holm", row.p_holm, adjusted[rival])
        close("joint_p_holm_reverse", row.p_holm_reverse, deterioration[rival])
        decision = "inconclusive"
        if adjusted[rival] <= .05 and mu[j] > mu[-1]:
            decision = "favorable"
            winners.append(rival)
        if deterioration[rival] <= .05 and mu[j] < mu[-1]:
            decision = "adverse"
        _require(row.decision == decision, "Wrong joint decision")
    return dict(e18_rank=int(places[-1]), e18_score_bp=float(mu[-1]), rankings_verified=len(table),
                comparisons_verified=len(pairs), favorable_rivals=winners)


def _sensitivity(summary, part, gains, adjusted, close):
    """Check weight feasibility via the endpoints and all pairwise line crossings."""
    _require(summary["sample"] == part, "Wrong sensitivity sample")
    diff = np.array([[gains[c, r] for c in SOURCES] for r in RIVALS])
    better = [r for r, d in zip(RIVALS, diff) if all(d < 0)]
    worse = [r for r, d in zip(RIVALS, diff) if all(d > 0)]
    sig = [r for r in worse if all(adjusted[c, r] <= .05 for c in SOURCES)]
    _require(summary["rivals_better_at_both"] == better and
             summary["rivals_worse_at_both"] == worse and
             summary["rivals_significantly_worse_at_both"] == sig,
             "Incorrect list of rivals across levels")
    points = {0., 1.}
    for a, b in diff:
        if a != b and a * b <= 0:
            points.add(b / (b - a))
    feasible = sorted(t for t in points if np.min(diff @ [t, 1 - t]) >= -1.e-12)
    bounds = [summary["min_weight_95"], summary["max_weight_95"]]
    _require(summary["feasible"] == bool(feasible), "Wrong feasible set")
    if feasible:
        close("feasible_weights", bounds, [feasible[0], feasible[-1]])
    else:
        _require(bounds == [None, None], "Unexpected weight bounds")
    return dict(significant_at_both=sig, feasible_weight_95=bounds if feasible else None)


def _sample(part, forecasts, out, frozen):
    origin = _calendar(part)
    slots = np.asarray((origin - origin[0]) // BAR, int)
    n = len(origin)
    errors = {}

    def close(name, observed, expected):
        a, b = np.asarray(observed, float), np.asarray(expected, float)
        _require(a.shape == b.shape and np.isfinite(a).all() and np.isfinite(b).all(),
                 f"Invalid values for {part} {name}")
        np.testing.assert_allclose(a, b, rtol=1.e-10, atol=1.e-10, err_msg=part + " " + name)
        errors[name] = max(errors.get(name, 0.), float(np.max(np.abs(a - b))))

    panel = pd.read_parquet(ARCHIVE / "results" / f"{part}_panel.parquet")
    _require((panel.split == part).all(), "Wrong sample in panel")
    records = pd.concat([panel, forecasts], ignore_index=True)
    _require((records.target - records.origin == BAR).all(), "Four-hour horizon mismatch")
    _require((records.status == "ok").all(), "Unsuccessful forecast")
    values = _align(records, origin=origin, model=MODELS, level=list(SOURCES))

    def cube(name):
        return values[name].to_numpy().reshape(n, len(MODELS), 2)

    y, signal = cube("loss_bp"), cube("prior_vol6")
    _require(np.isfinite(y).all() and np.all(y == y[:, :1, :1]), "Different realized losses")
    _require(np.isfinite(signal).all() and np.all(signal == signal[:, :1, :1]),
             "Inconsistent lagged volatility")
    state = np.searchsorted(frozen["cuts"], signal[:, 0, 0], side="right")
    _require(np.array_equal(cube("regime"), np.broadcast_to(
        np.asarray(frozen["regimes"])[state, None, None], y.shape)), "Incorrect regime labels")
    _require(np.all(cube("source_model")[:, -1, :] == np.array(list(SOURCES.values()))),
             "Incorrect E18 source model")
    q, raw = cube("var_bp"), cube("var_raw_bp")
    close("ordered_inputs_bp", q[:, :-1], np.sort(raw[:, :-1], axis=2))
    # Independently recover the two chosen quantiles from the original components.
    x = q[:, [14, 13, 9], :]
    w = np.asarray(frozen["weights"])[state, 0, :]
    close("dynamic_95_bp", q[:, -2, 0], np.sum(w * x[:, :, 0], axis=1))
    close("uniform_99_bp", q[:, -3, 1], np.mean(x[:, :, 1], axis=1))
    combined = np.column_stack([q[:, MODELS.index(source), k]
                                for k, source in enumerate(SOURCES.values())])
    _require(np.array_equal(combined, raw[:, -1]) and np.array_equal(combined, q[:, -1]),
             "E18 quantiles differ from their exact sources")
    gap = combined[:, 1] - combined[:, 0]
    crossed = raw[:, :, 0] > raw[:, :, 1]
    _require(np.all(cube("crossing") == crossed[:, :, None]), "Crossing flag mismatch")
    _require(np.all(gap >= 0), "Crossed E18 quantiles")
    hit = y > q
    _require(np.array_equal(cube("hit"), hit), "Incorrect exceptions")
    levels = np.array(list(SOURCES))
    scores = np.maximum(levels * (y - q), (1 - levels) * (q - y))
    close("pinball_bp", cube("pinball_bp"), scores)

    def read_table(label):
        return pd.read_csv(out / f"{part}_{label}.csv", float_precision="round_trip")

    ranks = _align(read_table("ranking"), level=list(SOURCES), model=MODELS)
    pairs = _align(read_table("pairs"), level=list(SOURCES), rival=RIVALS)
    _require((ranks.n == n).all() and (pairs.n == n).all(), "Sample size mismatch")
    probs, reverse, gains, info = {}, {}, {}, {}
    for k, (level, source) in enumerate(SOURCES.items()):
        table = ranks.loc[level]
        # math.fsum over each model separately preserves exact ties.
        means = np.array([math.fsum(s) / n for s in scores[:, :, k].T])
        places = np.array([1 + (means < avg).sum() for avg in means])
        count = hit[:, :, k].sum(axis=0)
        close("pinball_mean_bp", table.pinball_bp, means)
        close("rank", table["rank"], places)
        close("exceptions", table.exceptions, count)
        close("rate", table.rate, count / n)
        close("QSS", table.QSS, 1 - means / means[0])
        close("gain_E0_pct", table.gain_E0_pct, 100 * (1 - means / means[0]))
        for name in ["mcs_p", "in_mcs_95", "in_mcs_90"]:
            if name in table.columns:
                _require(table.loc["E18", name] == table.loc[source, name], "MCS tie mismatch")
        for j, rival in enumerate(RIVALS):
            key = (level, rival)
            row = pairs.loc[key]
            d = scores[:, j, k] - scores[:, -1, k]
            gains[key] = d.mean()
            close("rival_bp", row.rival_bp, means[j])
            close("E18_bp", row.E18_bp, means[-1])
            close("gain_bp", row.gain_bp, gains[key])
            close("gain_pct", row.gain_pct, 100 * (1 - means[-1] / means[j]))
            if rival == source:
                _require(row.status == "identical" and not np.any(d), "Identity not recorded")
                _require(row[["dm", "p_one", "p_holm"]].isna().all(), "Spurious test of identity")
                continue
            _require(row.status == "ok", "Missing comparison")
            dm, probs[key], reverse[key] = _dm(d, slots)
            close("dm", row.dm, dm)
            close("p_one", row.p_one, probs[key])
        info[str(level)] = dict(
            source=source, e18_rank=int(places[-1]), e18_exceptions=int(count[-1]),
            e18_pinball_bp=float(means[-1]), numerical_wins=int((means > means[-1]).sum()),
            best=[name for name, rank in zip(MODELS, places) if rank == 1])
    adjusted, deterioration = _holm(probs), _holm(reverse)
    for key, p in adjusted.items():
        row = pairs.loc[key]
        close("p_holm", row.p_holm, p)
        if "p_holm_reverse" in pairs:
            close("p_holm_reverse", row.p_holm_reverse, deterioration[key])
    for level in SOURCES:
        info[str(level)]["favorable_rivals"] = [j for (c, j), p in adjusted.items()
                                               if c == level and p <= .05 and gains[c, j] > 0]
    joint = _joint(scores, slots, read_table, close)
    summary = json.loads((out / "sensitivity.json").read_text())[part]
    sensitivity = _sensitivity(summary, part, gains, adjusted, close)
    return dict(origins=n, calendar_gap_bars=int(slots[-1] + 1 - n),
                e18_records=len(forecasts), e18_crossings=int((gap < 0).sum()),
                minimum_gap_bp=float(gap.min()), rankings_verified=len(ranks),
                identities_verified=2, comparisons_verified=len(probs),
                holm_wins=sum(len(v["favorable_rivals"]) for v in info.values()),
                levels=info, joint=joint, sensitivity=sensitivity, max_abs_error=errors)


def check(out):
    """Validate all three samples from archived E0–E17 forecasts and E18 output."""
    out = Path(out)
    frozen = json.loads((ARCHIVE / "freeze.json").read_text())
    forecasts = pd.read_parquet(out / "forecasts.parquet")
    _require((forecasts.model == "E18").all() and forecasts.split.isin(WINDOWS).all(),
             "Unexpected forecast model or split")
    return {part: _sample(part, forecasts[forecasts.split == part], out, frozen)
            for part in WINDOWS}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HOME / "results")
    print(json.dumps(check(parser.parse_args().out), indent=2, allow_nan=False))
