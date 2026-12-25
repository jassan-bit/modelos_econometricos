# E22.2 — Stability and confirmatory feasibility
**Paper 5: Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value.** 25-12-2026.
 
## Decision
A10 remains frozen (not superior). In the primary scale, A10 ranks 1/24 at VaR95 and 7/24 at VaR99 on 4254 *already inspected historical* origins. It improves against A00 at both levels in pooled pinball but not against E19/B2 at 99. No simultaneous descriptive interval excludes zero. No confirmation, no proof of equivalence, no new hyperparameter or data selection. The alternative prespecified scale reverses the comparison at 99; keep it as sensitivity only. Critical issue: at the 99% level, strong competitors and uncertainty dominate.
 
## 1. Replayed sample and control
Pre-analysis committed d75dce1d7dac311a2cc2c5028a203ea64ebf63ca; E22.1 parameter hash fixed in INPUT_SHA256SUMS. Same 3960 development bars and final GPD (u=1.130141, p0=.100103, beta=.708334, xi=.141491 for primary), h=6, eta=.30, severity eta=0. No fitting in E22.2. Starting Dec 25 2024 UTC, 4380 consecutive 4h bars, update states only after observation, score 4254 identical E19/20/21 origins. 126 bars warmup/unscored calendar gaps still update filter. E19 original predictions reconstructed from final frozen fits, exact input alignment to 3 archived references. E22 not available at historical origin in real time; replay causally valid conditional on selected parameters, not prospective.
 
## 2. Numerical accuracy (pooled, pinball bp)
| Model | VaR95 | VaR99 |
|---|---:|---:|
| A00 static GPD | 10.677960 | 3.587635 |
| A10 dynamic frequency (E22 primary) | 10.601334 | 3.544677 |
| B2 recalibrated E19 | 10.674697 | 3.517149 |
| E19 | 10.675230 | 3.527596 |
| E20 | 10.652288 | 3.469215 |
| E21 | 10.677017 | 3.463748 |
 
A10 gains over A00 +0.71761%, +1.19741%; over B2 +0.68726%, −0.78267%; over E19 +0.69222%, −0.48419%; over E20 +0.47834%, −2.17517%; over E21 +0.70884%, −2.33643%. Positive=lower pinball. Ranking among 23 prior procedures plus A10: historical (3564) 1/24 and 4/24; extension (546) 4/24, 18/24; December (144) 18/24, 21/24; pooled 1/24 and 7/24. Ranking includes 23 prior rows from E21 official aggregates on identical declared calendar, and per-origin audit of E19/E20/E21, not independent recomputation of all 20 predecessors. A10 vs E19 by retrospective split: +0.31460%, −1.44223% historical; −1.18895%, −0.22687% extension; +6.63415%, +6.91056% December. Small December sample and ranking inferior to many procedures; not select it. Against E19 by volatility regime, low −0.1442%, −1.6448% (n1699); middle +0.7820%, +0.5422% (n1839); high +1.3985%, −1.1324% (n716). Contrast sign changes, not stable. Prespecified alternative scale pooled 10.57842 and 3.46318 (gain vs E19 +.90682% and +1.82618%; vs E21 +.92341%, +.01652%). This sensitivity is descriptive and cannot replace primary ex post.
 
## 3. Calibration and statistical uncertainty
A10 223/4254=5.2421% VaR95 (212.7 expected) and 51/4254=1.1989% VaR99 (42.54 expected), E19 223 and 61. A00 228 and 58; B2 222 and 59; E20 224 and 51; E21 226 and 52. Improved numerical coverage at 99 vs E19 but not proof of better conditional calibration; at 95 coverage equal E19 and a little worse than B2. Threshold indicator: 502 excesses; static expects 425.839, dynamic 446.103. Although dynamic raises expected hits toward observed, pooled Brier .104410 vs .104402 static and Bernoulli log loss .364934 vs .364627 static (both marginally worse). Conditional severity PIT mean .474696, identical by construction. Frequency update did not consistently improve its own proper score. No crossing, all positive. 
 

Simultaneous conditional descriptive 95% bands, 5000 stratified paired resamples, 42-bar blocks, normalized by fixed development B0 (percentage points of K, not rival-relative gain):
| Rival | Level | Estimate | Lower | Upper |
|---|---|---:|---:|---:|
| A00 | 95 | 0.6390 | -0.5843 | 1.8623 |
| A00 | 99 | 1.1321 | -0.9158 | 3.1799 |
| B2 | 95 | 0.6118 | -0.5608 | 1.7844 |
| B2 | 99 | -0.7254 | -2.9928 | 1.5419 |
| E19 | 95 | 0.6162 | -0.5659 | 1.7984 |
| E19 | 99 | -0.4501 | -2.9913 | 2.0911 |
No interval lies wholly above 0 or entirely inside proposed ±.5%. Neither material superiority nor equivalence established. Sensitivity 18/84 and alternate-scale bands in intervals.csv. Family is simultaneous six, exploratory; no confirmatory p-value. E20/E21 comparisons are descriptive, not tested.
 
## 4. Margin and feasibility
K95=11.991338, K99=3.794711 (2024 OOF B0). Candidate delta=.5% of K = .05995669 and .01897356 bp-score, half/double sensitivity .25/1%. No claim of economic relevance; no external source gives this threshold. Require director validation. Estimand D=100 E[S_r-S_A10]/K. Same bands for positive, negative and equivalent claims: lower >delta material improvement; upper <−delta material deterioration; entire band inside (−delta,delta) practical equivalence; otherwise undetermined. A01=A00/A11=A10 exactly so severity state comparison is structurally unidentified as a test of alternative dynamic severity models. 
 

Development-only block-mean empirical bootstrap with independently drawn calibration/evaluation samples, 5,000 each for each of 21 block×duration settings. All six paired effects and their covariance retained. Null family coverage .9436–.9612 (MC variability ~.3 percentage points at 95%; proxy, not assured nominal level under structural breaks). Alternative mean shifts add to sampled block means, not simulated realistic losses/forecasts. Stress multipliers 1.5/2 jointly scale noise and SE: sensitivity of power to variance, not size validation under misspecified covariance or regime shifts. Same fixed six-contrast critical value for frequency and benchmark subsets; not adaptive selection. 
 

Primary block 42, margin .5%, 52 weeks/year, 2184 bars/year, no missing data:
| True common gain | 5 years n=10920 joint power (%) | 10 years n=21840 | 20 years n=43680 | First tested duration with ≥80% |
|---|---:|---:|---:|---|
| 1% | 0.20 | 2.10 | 8.66 | >30 years (18.12% at 30) |
| 2% | 20.52 | 67.00 | 96.66 | 20 years |
| 3% | 85.88 | 99.90 | 100.00 | 5 years |
| 2024 mean vector | 0.00 | 0.00 | 0.04 | not viable (E19_99 true gain .2915% below margin) |
| Zero equivalence | 0.00 | 0.00 | 0.00 | >30 years |
At 2% scenario the two frequency effects jointly reach 89.80% at ten years, conditional on fixed six-family adjustment. At 1.5× dispersion, two-percent six-family first ≥80% at 30 years, at 2× none by 30. 3% scenario baseline passes 80% at 5y, 1.5× at 10 and 2× at 20. These large hypothesized gains exceed observed values; cannot justify prospective sample selection using them as expected effect. E22.1 development vector: (.9504,1.4489,.6058,.9084,.6247,.2915), all percentages of K. With development vector, at 5y F pair power 1.76%, six joint 0/5000; even 30y F pair 77.74%. Genuine six-way material superiority not achievable asymptotically under that exact alternative since E19_99 below margin. Do not plan 20–30 year experiment as if stationary; such durations illustrate infeasibility.
 
## 5. Next phase and pre-confirmation gates
- Obtain restricted full texts via Uninorte library/authors, verify nearest methodological overlap and new citations; use institutional access for Scopus/WoS/JCR. See BIBLIOGRAFIA.md for paths attempted. No novelty certificate and no Q1 guarantee.
- E22.3 recommended: benchmark modern discrete SPOT/RPOT (verify license and method, reproduce published example then adapt only development), explore independent historical *external* dataset if genuinely untouched by project, compare at fixed 4h horizon and common scaling. Do not retune A10 on 2025–26, do not choose sensitivity using current outputs, avoid overlapping shorter horizons to fake sample size. If no credible 80% feasible prospective design, report evidence as exploratory methodological assessment; do not claim superiority.
- Propose prospective protocol after gates: director approves margin and target estimand (both frequency levels and benchmark gate, or prospectively distinct one-level question scientifically motivated and disclosed), benchmark, fixed inference/size simulation across regimes, immutable code+data hashes and exact start/time-of-prediction ledger. Set fixed n based on realistic effect (≥80% joint where all claims required) before observing outcomes, rule for missing bars written before collection, no interim unblinding or tuning, report all comparisons plus calibration and interval coverage. Potential alternate market replication requires separate estimand and validation of transfer; does not multiply independent BTC observations by number of markets. The current six-contrast family is for mechanism + closest controls, not substitute for all 23 benchmarks or prior four E21 Holm tests. No prospective date/n is approved, no collection started, no power gate met for plausible small effects.
 
## 6. Reproducibility
Run from root `python e22_2/replay.py`, `python e22_2/power.py`, `python e22_2/plot.py`. Forecasts by scale are lossless float64, all new distinct quantiles, timestamp, split, regime, realized loss, state/scale and POT hits. Recover A01/A11 as aliases of A00/A10; E19–E21 from their exact archives; no duplicated prior forecasts. score, coverage, all group aggregates deterministically recoverable. Prefix perturbations 18/18 passed, maximum absolute forecast deviation 0 bp, independent reference exact; see audit.json. SHA256 inputs and outputs registered. Repeat runs compare result hashes in replication_checks.txt. No source data or prior model results overwritten.
