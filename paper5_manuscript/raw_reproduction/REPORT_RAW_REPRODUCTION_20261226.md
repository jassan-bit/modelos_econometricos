# Paper 5 — independent reproduction from the original raw archives

**Date:** 2026-12-26. **Status: PASS** for the frozen historical raw-data-to-forecast-and-score chain. This report closes the raw-input reproduction item left open in the previous publication audit; it does not confer statistical superiority or prospective validation.

## Scope and independence

The two scripts in this directory independently download and authenticate the original input archives and implement the mathematical computations using NumPy/Pandas/SciPy, without importing the original model implementation. The historical date range, eligibility mask, stored parameters and existing forecast origins are unchanged. This is a deterministic replay of already existing forecasts, not a new model-development experiment: zero fitting calls, zero simulation calls and zero new forecast origins. It covers the two frozen scaling variants, their static/dynamic tail and three benchmark controls, and the three main historical rival procedures. It does not claim to rerun the full 25-procedure development history, bootstrap simulations or prospective inference.

## Raw data and temporal alignment

| Check | Observed |
|---|---:|
| Original ZIP files verified against pinned SHA-256 and size | 71/71 |
| Total bytes of verified ZIP files | 21,883,658 |
| Original five-minute rows | 418,736 |
| Expected five-minute calendar slots | 418,752 |
| Missing slots (2023-03-24) | 16 |
| Invalid five-minute rows | 1 |
| Four-hour calendar bars | 8,724 |
| Initial warm-up bars excluded | 168 |
| Gap-affected bars excluded | 216 |
| Retained bars | 8,340 |
| Development bars | 3,960 |
| Continuous historical replay bars | 4,380 |
| Unscored replay bars | 126 |
| Common scored forecast origins | 4,254 |
| Archived input/artifact SHA-256 checks | 17/17 |

The archive range is January 2023 through 24 December 2026 (47 monthly archives and 24 daily archives). All original archive bytes matched the pre-existing [pinned manifest](../RAW_ARCHIVE_MANIFEST.csv), SHA-256 `e5fe86f5fdfeef33615df79e25ef7cd3b1515ee09e3a75d46f42b70b1543e772`. The downloaded ZIPs are not rehosted: the manifest records their original public URLs, lengths and exact hashes. The recovery script verifies those bytes before using them. The independently reconstructed sample, timestamps, eligibility and regime labels agree with the archived files.

## Independent numerical replay

| Check | Maximum absolute discrepancy |
|---|---:|
| Eleven four-hour observables (91,740 cells, native units) | 1.1641532182693481e-10 |
| Target four-hour loss (bp) | 1.1368683772161603e-13 |
| Primary scaling candidate VaR (bp) | 1.2505552149377763e-12 |
| Sensitivity scaling candidate VaR (bp) | 1.4779288903810084e-12 |
| Three historical rivals' VaR (bp) | 1.5916157281026244e-12 |
| 288 performance rows (native units) | 1.1368683772161603e-13 |
| 36 threshold-calibration rows (native units) | 5.684341886080802e-14 |
| Six paired loss-difference series (bp) | 7.105427357601002e-13 |

The two sets of dynamic probabilities match bit-for-bit at all scored origins. Hit indicators, crossing indicators and timestamp/regime alignment match exactly. Floating-point forecasts and observables agree within numerical precision, not necessarily bitwise. The audit distinguishes absolute errors in the natural units of different observables; the largest error concerns squared-return units, not VaR.

### Pooled quantile scores reproduced (basis points; smaller is better)

| Frozen procedure ID (artifact traceability only) | 95% VaR | 99% VaR |
|---|---:|---:|
| E22-S | 10.578424929627316 | 3.463176104185283 |
| E19 | 10.675229979392256 | 3.527596332277278 |
| E20 | 10.652288000441306 | 3.469215311164203 |
| E21 | 10.677017493593100 | 3.463748417237899 |

The candidate has 231 and 54 VaR exceedances respectively; these are reproduced counts, not evidence of successful coverage testing by themselves. Its mean score is lower than all three rivals at both levels. The closest 99% difference is approximately 0.0005723131 bp (0.016523% relative improvement); reproducing this difference does **not** establish its significance. Existing inferential conclusions and limitations remain unchanged.

## Reproduce the audit

From a checkout of this repository with the frozen forecast artifacts retained, install the pinned Python dependencies in a separate environment (Python 3.12.16):

```bash
python -m pip install -r paper5_manuscript/raw_reproduction/requirements.txt
python paper5_manuscript/raw_reproduction/recover_pinned_archives.py \
  --manifest paper5_manuscript/RAW_ARCHIVE_MANIFEST.csv \
  --cache /path/to/raw-pinned-archives \
  --report /tmp/paper5-archive-verification.json
python paper5_manuscript/raw_reproduction/independent_raw_replay.py \
  --repo . --cache /path/to/raw-pinned-archives \
  --manifest paper5_manuscript/RAW_ARCHIVE_MANIFEST.csv \
  --output /tmp/paper5-replay-verification.json
```

The replay reads the archived files and checks pinned hashes before comparisons; it does not overwrite experimental artifacts. In this audited execution the sensitivity forecast and pilot difference Parquet inputs were supplied from byte-identical copies of the pinned files (via the optional `--sensitivity` and `--pilot` arguments). The resulting detailed evidence is in [archive_verification.json](archive_verification.json) and [replay_verification.json](replay_verification.json).

## Scientific conclusion

The raw-data restoration, observable reconstruction, frozen historical forecasts, calibration rows, quantile scores and six paired differentials have been independently reproduced at the existing origins. The historical numerical ranking is reproducible. No new statistical claim, optimized parameters, experiment, sample, or model is introduced. A separate human third-party replication and prospective validation remain distinct from this computational verification.
