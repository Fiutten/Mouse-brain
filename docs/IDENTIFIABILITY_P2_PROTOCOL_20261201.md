# P2: prospective precision check on disjoint linear systems (2026-12-01)

Status: frozen simulation follow-up to P1A, not independent external or biological validation.
P0/P1A, publication freeze, paper and MouseClaimBench unchanged.

## Precision design
Retain the exploratory equivalence margin 0.15 state units (unit source shift),
the two horizons and simultaneous 97.5% t intervals per horizon. Do NOT widen
the margin. P1A with n=64 had 90th-percentile contrast SDs of .483/.462 in
direct, .767/.776 in direct+confound, .639/.663 in latent. For intervention-only
half-width .06, ceil((2.25*SD/.06)^2) gives 329/300,827/847,575/618 respectively.
These are planning estimates, not power guarantees: fitted-candidate uncertainty
and two-horizon agreement also matter. Set n=256 and 1024 independent contrast
sessions; increase training to 96 sessions x192 transitions, independent test
24 x192 transitions. Each contrast averages 16 independent active and 16 sham
trajectories. 80 replicates per regime/budget, six P1A regimes, both paired views.
Fresh seeds 40122026+1000*cell+replicate. 960 unique datasets, 1920 paired-view
evaluations. No reuse of P0 or P1A seeds or calibration outcomes as test data.

## Method
Retain P1A matrices and candidate fit (session OLS, full and restricted row).
Use 16 burn steps for observations. For computational efficiency, generate
contrast sessions from the exact bivariate Gaussian law of independent
active-minus-sham sample means, using finite-burn covariance propagation,
including shared state/noise between horizon 1 and 2. This changes simulator
implementation, not estimand. Validate covariance/mean algebra and compare
one explicit independent-arm simulation with the analytic contrast law;
keep deviations. No truth parameters enter fitting or candidate assessment.
Compute the same P1A observational and intervention comparisons and all
status counts. For candidate-quality evaluation (post-assessment only),
report absolute true-response error at each horizon and whether both errors
are <=0.15. This is a response test, not identification of the entire graph.
For combined uncertainty use max t critical value of independent train and
intervention samples, as in P1A. Nominal interval coverage is checked.

## Fixed GO criteria (simulation feasibility only)
At n=1024, full-view direct and direct+confound each require >=80% direct
candidate support and Wilson lower 95% bound >=70%. In each no-direct
regime and view, Wilson upper 95% bound on support must be <=5%.
Latent partial-view wrong full candidate must be incompatible in >=80%.
Direct+confound partial candidate support must be <=5% (known response bias).
Failure of any condition = P2 NO-GO. Do not repair against these outcomes.
These thresholds are engineering feasibility criteria, not clinical or
biological tolerances. Report each condition and uncertainty separately;
paired views are not independent samples. Compare to intervention-only
positive effect and observational associations, but do not claim superiority
because these methods estimate different targets. No paper edits.
