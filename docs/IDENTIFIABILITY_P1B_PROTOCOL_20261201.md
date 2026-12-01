# P1B: nonlinear and degraded-observation diagnostic (2026-12-01)

Exploratory diagnostic already planned in P1A. P2 NO-GO is not overridden.
No manuscript edits, no replacement of historical results, no new claim gate.
The goal is to characterize response prediction, not infer a full causal graph.

Five-state nonlinear autoregression, state order X,M,Y,H,Q. Each state has
self-coefficient [.25,.30,.30,.45,.20] and independent N(0,.5^2) innovations.
Always Q <- .8*tanh(H). Direct Y <- .85*tanh(X);
indirect M <- .85*tanh(X), Y <- .85*tanh(M);
latent X <- .9*tanh(H), Y <- .9*tanh(Q);
direct_confounded combines latent with Y <- .55*tanh(X);
null has only the base dynamics. All cross-state links acyclic.
Burn 24 latent steps. Two views (X,M,Y vs all five) share datasets.
Three recording conditions: clean (stride 1, no measurement noise), noisy
(stride 1, independent N(0,.25^2) measurement error), coarse (stride 2, no
measurement noise). Horizons correspond to stride and twice stride.
At coarse resolution a one-recorded-step effect is not a direct-edge estimand.

20 replicates per regime/condition: 300 unique datasets. Train 64 sessions and
test 64 sessions, each 128 initial recorded states plus two future recorded
states. Disjoint stage seeds. Perturbation 512 independent sessions, each
8 active and 8 sham trajectories, independently drawn initial states and
innovations; unit shift to latent X at time zero. Measure observed Y at both
horizons. Ground-truth reference computed separately with 20000 paired
common-random-number trajectories per regime/condition (solely for scoring).
Report Monte Carlo uncertainty. No truth parameters or regime identity enter fits.

Fit two candidates per view: linear direct projections and additive nonlinear
basis [raw, tanh(raw)] with fixed ridge penalty .1 on slopes (unscaled sum
of squares); independent per-session fit, intercept unpenalized. Generic
basis is fixed, not learned from perturbations; it happens to contain the
generator nonlinearity, so this is not a generator-blind model class.
Predict h1/h2 Y on matched test session and compute hypothetical +1 shift of
recorded X, averaging predicted differences over its 128 anchors. Across
64 independent fit/test pairs calculate means and SEs. Under measurement
error, intervening on measured X is only a candidate prediction heuristic.
Observed loss is mean squared error averaged across both horizons. Compare
linear and nonlinear using the same datasets; store all rows.

Compatibility margins remain .15 per horizon, not biologically validated.
Use independent train/test-pair and perturbation-session SEs and maximum
97.5% t critical value per horizon as in P1A/P2. Also compare pointwise
plug-in decision (both absolute observed-predicted differences <= margin),
not an uncertainty-aware method. Compatibility/incompatibility/inconclusive
are separate from direct-effect existence. No use of post-hoc thresholds.
Reference label: compatible if both abs(predicted-truth)+1.96*MCSE <= margin,
incompatible if either abs(predicted-truth)-1.96*MCSE > margin, else ambiguous.
Report compatible / wrong-response support, rejection / false rejection and
inconclusive counts, conditional on reference label; reference is approximate.
Compare lower observational loss to actual intervention-response error in
paired model comparisons; prediction winner need not be response winner.
This is diagnostic, not confirmatory. No new GO criterion and no rescue of P2.
