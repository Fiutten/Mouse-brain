# P0: observational equivalence and intervention falsification (development protocol)

Status: exploratory research pilot, not a manuscript result or preregistered external confirmation.
Parent: ff0aca9f7b7c9eddf201e1942240c7afdd5f0f8f.
The submitted manuscript, historical results and MouseClaimBench are out of scope.

## Question
Can a candidate with excellent observational prediction have the wrong interventional response?
How much independent randomized perturbation evidence is needed to distinguish two deliberately
observationally equivalent mechanisms? Do not claim that a gate or causal discovery algorithm is novel.

## Exact negative control
Use independent time-indexed Gaussian innovations. Each aligned trial represents (X_t,Y_{t+1});
different trials are independent. Direct world: X=N(0,1), Y=bX+e, e=N(0,1).
Latent world: H=N(0,r), U=N(0,1-r), X=H+U,
Y=(b/r)H+V, V=N(0,1-b^2(1-r)/r), all independent. r=0.6.
Both worlds have Var(X)=1, Cov(X,Y)=b, Var(Y)=1+b^2 and hence the same Gaussian
observational law. The structural effect of adding delta=1 to X is b in the direct
world and zero in the latent world. This is a soft additive intervention at the
source; no perturbation of H or direct stimulation of Y. It is not a brain simulation.

## Fixed design
b in {0.15,0.35,0.60}; intervention sessions in {8,24,64}; 100 paired replicates
per cell, seeds indexed 20261201+1000*cell+replicate. 24 independent training and 24
independent observational test sessions, 32 aligned pairs per session.
To exhibit observational equivalence, the same observational sample is deliberately shared
by both worlds within each replicate; no claim of independent replication across worlds.
Intervention sessions use fresh streams per world and separate active/sham draws (32 trials
per arm per session), session contrasts are the experimental units. Balanced arms.
No generator parameters or truth labels enter fit or evaluation functions. The evaluator
receives only training-derived candidate, observational test pairs and perturbation contrasts.

Train OLS slope/intercept separately per session then average; test MSE against the
training mean-only model. Report prediction-only positive gain with positive fitted slope,
lag-regression positive lower nominal 95% CI (not a general Granger implementation),
intervention-only positive lower 95% CI, and direct-candidate compatibility:
positive intervention lower CI AND the CI of (interventional effect - fitted slope) lies
entirely in [-0.15,0.15]. Margin is an exploratory effect-scale choice, not biologically
validated. Reject candidate when the difference CI lies wholly outside that margin;
otherwise inconclusive. The compatibility check combines independent standard errors
using the larger of the two session-level t critical values (conservative approximation).
Also report equivalence-to-zero of the intervention CI within +/-0.15, not proof of no edge.
Report per-cell rates and Wilson intervals; no pooling across cells as independent biology.
Prediction and lag association do not logically assert causality; interpreting their pass
as a causal admission is a stress-test misuse, not an accusation against those methods.

## Stop rules
- P0 only tests implementation and exposes an information boundary. It cannot establish
  novelty or readiness for submission, even if all outcomes are favourable.
- If the observation-only decision differs for the two paired worlds, fail the implementation.
- If the direct and latent covariance formulae differ or latent residual variance is invalid,
  fail the implementation.
- Keep all false support, inconclusive outcomes and false withholding; no post-outcome
  threshold changes. Any subsequent revision uses disjoint seeds and a new protocol.
- P1 must use richer multivariate dynamic systems, separately fitted candidates,
  partial observability, confounders with matched predictive performance, established
  baselines (including methods admitting latent confounding), independent perturbation
  evidence where available, and external neurocomputational data. Do not equate P0
  with P1 or with an independent biological validation.
- No paper edits or merging into main until scientific review and explicit go/no-go.
