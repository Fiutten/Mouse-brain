# P1A development experiment: multivariate dynamical candidates

Status: exploratory extension following P0, not confirmatory publication evidence.
P0 result retained without changes. This is a linear dynamical pilot, not P1 completion.
No edits to the manuscript, previous results, main, or MouseClaimBench.

## Question
Does conditional lag prediction distinguish a direct source-target interaction from
an indirect path, delayed common input, reverse direction, or no connection?
How does hiding the two nuisance states change the answer? Can a fitted candidate
predict independent perturbation responses at two horizons?

## Generators
Five states in the order X,M,Y,H,Q. Stable linear VAR(1) with independent N(0,1)
innovations at each step. Matrix row=target, column=source; self coefficients
X=.25,M=.30,Y=.30,H=.45,Q=.20; Q<-H=.70 in every regime.
Regimes: direct Y<-X=.50; indirect M<-X=.55,Y<-M=.55;
latent delayed common input X<-H=.70,Y<-Q=.80;
direct+confound Y<-X=.35,X<-H=.70,Y<-Q=.80;
reverse X<-Y=.50; null (only the specified self and nuisance dynamics).
All systems have acyclic cross-state edges and stable self coefficients.
Partial view exposes X,M,Y; full view additionally exposes H,Q. Same data across views;
paired comparisons, not independent samples. No measurement noise in this pilot.

## Fixed design
40 replicates per regime and perturbation-session count {16,64}, 480 independent
simulated replicate datasets; two paired views (960 evaluations).
24 independent train and 24 independent test sessions, each 96 observed transitions
after 16 burn-in steps. Perturbation arms: 16 fresh trajectories per arm per session,
16 burn-in steps, additive unit shift of X state at time zero (not of H or Y),
measure Y at horizons 1 and 2. Independent active and sham innovations; session means
are the units. Fresh deterministic streams by stage and regime; no overlap between
training, observational test, and perturbation data.
Seed = 30122026 + 1000*cell + replicate. No threshold selection from these outcomes.

Fit unrestricted conditional VAR(1) via per-session OLS with intercept; restricted
candidate refits the target row without X lag; all other rows unchanged. Average
matrices and intercepts for held-out prediction. For predicted intervention effects,
calculate A e_X and A^2 e_X for each fitted session; report their means and standard errors.
Compare held-out target MSE using the paired session gain (restricted minus full).
Observational baselines: positive conditional lag coefficient with lower 95% CI >0;
predictive gain with lower 95% CI >0 AND positive average X coefficient.
These are association/prediction diagnostics, not general causal-discovery algorithms.
Intervention-only positive h1 lower simultaneous CI is a comparator; a causal effect
at h2 does not by itself establish a direct edge.
Compatibility: nominal simultaneous intervals (Bonferroni, 97.5% t intervals per
horizon) for observed minus predicted response, combining independent session
standard errors using max critical value. Margin +/-0.15 per horizon, inherited
from P0, not validated biologically. Compatible if both difference intervals are inside
the margin; incompatible if either interval is entirely outside; otherwise inconclusive.
A direct-candidate support event additionally requires positive h1 lower bound.
Do not convert inconclusive outcomes to absent edges; report all statuses.
Report per-regime, view and n counts, rates, Wilson intervals, effect coverage, and
average predicted/observed impulse responses. Record all rows, not just averages.

## Boundaries and checks
Truth matrix is used exclusively by generator and post-evaluation scoring.
Fit and assessment accept data, fitted candidates and observed contrasts only.
Intervention truth A[Y,X] and (A^2)[Y,X] evaluated separately; test direct, indirect,
confounded and zero cases analytically. Test exact least squares and paired views.
No claim of superior causal discovery or biological validity, no aggregate biological
sample size. The protocol is chosen after P0 and before P1A outcomes; not external
preregistration. P1B remains open: nonlinear systems, measurement error, lag mismatch,
latent-aware external causal baselines and real perturbation data. If P1A reveals
poor sensitivity or false support, preserve it and do not tune the current test set.
