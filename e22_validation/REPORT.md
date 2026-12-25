# E22-S — Independent validation: design and feasibility audit
**Paper 5: Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value.** 2026-12-25.
 
**Decision: NOT_ACTIVATED.** No independent realization or confirmatory p-value. Candidate E22-S is locked from E22.1 sensitivity, selected post hoc based on E22.2; no re-estimation. Historical superiority is numerical only. Six primary hypotheses remain unchanged. 
 

## 1. Candidate fixed before new outcomes
Plan-before-pilot commit 33351c80fd7bb5828ca956db8e68dc31ebd94518. Calibration amendment before new Monte Carlo design 972b13ad5eb77036ccbf38ba7506c794420b50ee. E22-S is exactly A10 sensitivity with HF E19 scale (strength 1.0, elasticity .8, empirical identifier); u=1.12968644699, p0=.100103199174, beta=.743243342274, xi=.113431679823, POT tau=.90, 3876 standardized training losses and 388 exceedances. Frequency half-life 6 bars (24h), eta=.30; magnitude eta=0. Original E19/E20/E21 unchanged. All frozen parameter files and prior inputs pinned by INPUT_SHA256SUMS. No calls to fitting; origin-level forecasts reconstructed from retained historical observations only. 
 

## 2. Independent data audit
Historical source last complete interval 2026-12-24 20:00–2026-12-25 00:00 UTC. All 4254 evaluated origins and associated splits were used to select candidate, and 4380 post-development bars used to replay state. Neither historical reassembly nor same BTC from another exchange at matching time is independent confirmation of the temporal claim. Earlier data before parameter fit are inappropriate for ex-ante time-order unless model refit, prohibited here. No new observation requested/loaded and no prospective sample; post-cutoff observations before final activation will be warm-up only. The archived 2026-12-24 official 5m ZIP hash is 1f592b050c6c8679ebb522846328a86df13142e43c708794e91c98c857f70ef4 from [E17 raw sources](../e17/results/daily_sources.csv), required to initialize the close anchor. Raw archive not fetched this turn. 
 

## 3. Paired pilot effect size (historical, not confirmation)
| Rival | VaR | Rival pinball bp | E22-S pinball bp | Gain % |
|---|---:|---:|---:|---:|
| E19 | 95% | 10.675230 | 10.578425 | +0.906819 |
| E19 | 99% | 3.527596 | 3.463176 | +1.826179 |
| E20 | 95% | 10.652288 | 10.578425 | +0.693401 |
| E20 | 99% | 3.469215 | 3.463176 | +0.174080 |
| E21 | 95% | 10.677017 | 10.578425 | +0.923409 |
| E21 | 99% | 3.463748 | 3.463176 | +0.016523 |
The tightest competitor is E20 for VaR95, E21 for VaR99. The 99% margin relative to E21 is 0.000572 bp-score, not an economically validated improvement; it is below E22.2's proposed material threshold (.5% B0). The six comparisons were all numerically positive, not six significant tests. This pilot is only used to plan precision and calculate power; no retrospective p-values reported.
 

## 4. Six confirmatory contrasts (proposal, not activated)
Each d_(r,c,t) = pinball_c(y_t,q_r) - pinball_c(y_t,q_S), with null mean <=0 and one-sided alternative >0. Family E19/E20/E21 × 95/99, Holm 5%. All six improvements and all six adjusted p<=.05 required for joint superiority, with independently verified timestamps and complete predeclared calendar. Report effect sizes, simultaneous confidence intervals, coverage, hits, raw crossings. No interim results/optional stopping. Pinball validity and coverage distinct; economic relevance not assessed. Candidate weekly HAC Bartlett test uses weekly 42-bar loss-differential means and lag3, normal reference. Time dependence caution: Coroneo & Iacone (2025) https://doi.org/10.1016/j.ijforecast.2024.11.003; Holm (1979), https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf. The candidate normal reference did not pass size diagnostic, so operations.py ENABLE_PROSPECTIVE=False. 
 

## 5. Power and size pilot
5000 paired historical-resampling draws per scenario, no crossing segment boundaries, blocks 42/84/168 (1/2/4 weeks), same six loss differentials and coherent hypothetical candidate loss reduction relative to the best rival by level. December (144 bars) cannot fit 168-length blocks so not in that resampling pool; still included in 4254 effect means; acknowledge stress simulation sensitivity. HAC3 studentization same as proposed test. Test 1 null FWER (global) 1.60%–2.90%, worst partial-null rejection 4.92%–7.10%. Conservative global test alone is not evidence of strong control. Initial raw power retained. Calibration amendment takes each contrast's maximum empirical right-tail p over three independent 5000-draw null distributions; plus Holm. Evaluation with separate seeds and 5000 draws per setting. Calibration residual global FWER 1.62%–3.12%, worst partial 4.24%–5.66%; improvement, but Monte Carlo error and unmodeled structural changes mean no guarantee of nominal size. Cannot certify even this as final inferential procedure. Calibration distributions reproducible from source, seeds and SHA-256 fingerprints in calibration_manifest.csv. Stress dispersion x1.5/x2 not a proof of size under changed regime.
 
Calibrated conditional power, 42-bar resampling scenario, no variance stress, all six successful Holm tests, superiority margin zero:
| Scenario: true gain over strongest rival each level | 1 y / 2184 | 3 y / 6552 | 5 y / 10920 | 10 y / 21840 | First tested n for >=80% |
|---|---:|---:|---:|---:|---:|
| Historical six effects | 0.24% | 0.80% | 0.82% | 1.96% | >65520 (2.58% at 30y) |
| Half of historical best gains | 0.04% | 0.20% | 0.14% | 0.72% | >65520 (2.06% at 30y) |
| Common 0.25% | 0.12% | 0.24% | 0.40% | 2.14% | >65520 (18.90% at 30y) |
| Common 0.5% | 0.46% | 1.58% | 5.46% | 22.42% | 65520 (81.32% at 30y) |
| Common 1% | 4.24% | 26.20% | 50.98% | 84.42% | 21840 (10y) |
| Common 2% | 45.52% | 83.78% | 94.98% | 99.92% | 6552 (3y) |
| Common 3% | 79.62% | 97.16% | 99.96% | 100% | 4368 (2y) |
MDE (common true improvement over best competitor per level, six joint power 80% conditional): 1 year 3.039%, 2 years 2.369%, 3 years 1.868%, 5 years 1.393%, 10 years .935%, 20 years .627%, 30 years .492%. At historical means 5-year VaR95 triple joint 49.54%, VaR99 triple 0.96%, six joint 0.82%, E21_99 marginal 2.50%. Ten-year triple VaR95 85.78%, VaR99 2.00%. These are illustrative hypothetical resampling results, not an assurance or recommended long horizon. Historical tiny true effect does not yield a viable sample on evaluated grid; do not extrapolate years from stationary pseudo-model beyond grid nor choose inflated effects as forecast. All simulated n use 52 weeks/year (2184 bars/year), independent weeks are NOT guaranteed, and no actual collection.
 

## 6. Operations and audit
Prototype operations.py reconstructs all four fixed procedures (no fit) and emits only from completed prefix with sentinel for origin (no observed loss), explicit actual UTC time, sha256, exclusive file write and strict 10 min emission window. Code hard-disabled pending approval and actual receipt audit. A separate terminal evaluator demands full fixed n and dates, exact ledger/receipt/outcome alignment, source hashes and timestamps; the prototype cannot authenticate submitted external reference strings, therefore human independent provenance verification required. Raw p test failed size; must implement approved final calibration/inference before any activation. The collector.py is a **manual raw-source aggregator**, no download/automation; read at least one original prior close and complete official 5m data using published Binance format; no imputation or backfill after deadline. Source [Binance public market data REST](https://developers.binance.com/en/docs/products/spot/rest-api) uses public data endpoint and millisecond timestamps by default; verified formula uses exact original features and synthetic checks, no real new data. A new prospective origin must be strictly later than registered_at and historical cutoff. Need externally dated ledger receipt before target and ten-minute deadline; if latency, missing/inconsistent history/receipt, stop confirmation, no silently excluded origins. Proposed first origin after activation on approved 4h grid, no approved start/end. No cron or GitHub Action activated; no recurring costs.
 
Audit: archive pair 4254 origins exact loss alignment, max forecast difference E19 1.7053e-13 bp, E20/E21/E22-S 0 bp, 9 prefix checks exact, test of inactive configuration passed. Synthetic Holm, zero variance gate, aggregation/missing-data rejection passed. No changes to earlier model/results. 
 

## 7. Recommendation
1. Keep E22-S as a separately labelled post-selection candidate; do not change original A10. 
2. With current data, do NOT assert superiority. Before committing new outcomes, director must approve target effect/time horizon and a method with validated null calibration (including partial nulls, realistic dependence/regime changes), capture process and independent provenance. For a 3-year study only hypothetical 2% true reduction over strongest references was sufficiently powered under one pilot; the observed best-reference improvement at 99% is 0.016523%, so such an effect assumption is unsupported. We do not set an arbitrary sample size. 
3. Complete outstanding literature and modern SPOT/RPOT benchmark per E22.2; not prerequisites for the mathematical comparison alone but prerequisites for strong paper/research novelty claims. If no feasible independent study, publish exploratory evidence and limitation, or register a scientifically distinct future question focusing on 95% only, explicitly abandoning (not retrospectively declaring) joint claim. Do not tune on 2025–26 or open new labels until approved. 
