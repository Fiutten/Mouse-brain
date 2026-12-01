# Identifiability research audit — 2026-12-01

## Decision: NO-GO for manuscript editing or submission

Two exploratory pilot protocols were committed before their corresponding runs.
Both are standalone JavaScript implementations to permit independent, dependency-free
recomputation. They do not alter the legacy Python MIS implementation, historical
artifacts, publication freeze, or manuscript. They are NOT external validation,
new causal-discovery algorithms, or proof of biological identifiability.

## Traceability

- Base main: ff0aca9f7b7c9eddf201e1942240c7afdd5f0f8f.
- P0 protocol dd561dc308a63d15bdd6505dfdfd70cb66d14556; code a6120e21b08b036525c35ce2383d57d7d44aa62b; results bdae74e99af180666de5dde2c6042810fd12d841.
- P1A protocol 7eab759f75c63fdbbca3ec172baae2c29205287e; code 87cdcdff7093144b7bb02f4a4f9272ed6b651d92; results ce82e9636c0d150ab98bc4b077a9946e57fda5c3.
- Both pilots independently rerun in GitHub Actions run 46606757270 at commit 85fe395cc1d4065e51da84c30ed2373f01a93717, both jobs succeeded. All records compared recursively: categorical values exactly, numeric values to 1e-10*max(1,abs(reference)).
- Reproduce: node scripts/identifiability_p0.mjs; node scripts/identifiability_p1a.mjs.

## P0: exact observational equivalence

900 paired observational samples, 1800 mechanism-specific intervention evaluations.
The direct and latent models have identical Gaussian observational distributions;
sharing each observational dataset between the two worlds is deliberate, not independent
sampling. The same observations are compatible with different intervention effects.
The observed-data fit does not receive b, rho, or any mechanism label.
Prediction-only passes in 892/900 paired datasets and lag-regression in 894/900.
These are not causal admission rates for prediction methods; the stress test shows
why using them as causal admission rules would be invalid.
Intervention-only positive lower CI: 793/900 direct, 22/900 latent.
Candidate compatibility plus positive effect: 232/900 direct, 2/900 latent.
All two false supports occur at b=.15, the weakest effect. Retain them.
Latent direct-candidate rejection: 529/900; other outcomes inconclusive except
2 false supports. Direct candidate: 0 rejections, 668 inconclusive.
These pooled counts describe the simulation grid only, not a population rate.
The 0.15 equivalence margin is arbitrary and exploratory, not a biologically calibrated limit.

## P1A: fitted multivariate dynamics

480 independently generated replicate datasets in six regimes, two perturbation-session
budgets (16 and 64); two paired views (960 evaluations), not 960 independent datasets.
Train and test observations are separate, and interventions use independent draws.
The true matrix is only supplied to the simulator and post-evaluation scoring.
Full and X-to-Y-restricted VAR candidates are fitted with OLS per session.
Per-session impulses define an ensemble-average two-horizon response; this is not
the impulse of the average coefficient matrix at horizon 2. One-step average predictions
are consistent with the ensemble average at horizon 1.
No measurement error or nonlinear model mismatch was included.

- Positive conditional lag: 320/320 evaluations with a direct edge, 87/640 without.
- Positive one-step interventional lower simultaneous CI: 254/320 with a direct edge,
  8/640 without (127/160 and 4/320 unique datasets respectively; views paired).
- Positive direct-candidate compatibility: 0/320 with direct edge, 0/640 without.
  This is a failure of sensitivity, not a perfect classifier.
- Delayed common input, partial view: observational conditional lag and prediction
  gain each pass 80/80 despite zero true direct effect. Full view: lag 1/80 and
  prediction gain 0/80. Interventional incompatibility with the partial full-VAR
  candidate: 24/80; 56/80 inconclusive.
- Direct+confound, 64 sessions: mean predicted h1 response .64190 partial and .35133 full,
  observed intervention mean .34431; true effect .35. Partial candidate rejected
  in 14/40, full candidate in 0/40, remaining evaluations inconclusive.
- Direct, 64 sessions, partial view: median CI half-widths .13635 and .13208 against
  equivalence margin .15; 32/40 had both half-widths <= .15, yet 0/40 satisfied both
  full equivalence intervals. Positive effect alone was detected in 40/40.
- Direct+confound, 64 sessions, full view: median widths .20737 and .21382, so zero
  replicates had sufficient precision even under ideal centering. Increasing the
  margin after seeing this would be invalid.

All negative and inconclusive rows remain in frozen artifacts. These results rule out
the claim that the current compatibility rule is useful at the examined precision budgets.
The observational and intervention comparisons estimate different information sets;
they cannot be used to claim algorithmic superiority. Reproducibility checks are not
independent scientific validation. Nominal t intervals for combined standard errors
are approximations; coverage is reported, not assumed. No false-support-free claim.

## Direct prior art and external resources (metadata only)

- Smith et al., Network modelling methods for FMRI (2011), PMID 20817103,
  https://pubmed.ncbi.nlm.nih.gov/20817103/ — simulation-based comparison of network
  estimation methods; lag-based inference and direction are known challenges.
- Gerhardus & Runge (2020), High-recall causal discovery for autocorrelated time series
  with latent confounders, https://proceedings.neurips.cc/paper_files/paper/2020/hash/94e70705efae423efda1088614128d0b-Abstract.html
  — latent-aware baseline required (LPCMCI). Current pilots do not benchmark it.
- Sourmpis et al., Biologically informed cortical models predict optogenetic
  perturbations, eLife 106827, https://doi.org/10.7554/eLife.106827.3 ,
  https://github.com/Sourmpis/BiologicallyInformed — direct prior art for testing
  models fitted without perturbation trials on synthetic and real mouse perturbation
  outcomes. Therefore the proposed direction cannot claim novelty merely for adding
  perturbation-based tests. Check their public code/data and reuse as independent
  comparator if access and licensing permit.
- DANDI 000458, version 0.230317.0039,
  https://dandiarchive.org/dandiset/000458/0.230317.0039 ,
  https://docs.dandiarchive.org/example-notebooks/000458/FlatironInstitute/001_summarize_contents/
  — simultaneous EEG/Neuropixels with electrical cortical pulses, public NWB,
  repeated stimulation trials. Metadata identifies multiple large assets and repeated
  subjects. Must verify region coverage, unstimulated training periods, suitable
  controls, session/animal grouping, actual timing, and artifact exclusion before
  proposing a frozen experiment. Electrical stimulation is not equivalent to a
  perfectly localized unit shift or evidence for a direct synaptic edge.
- Russo et al. (2025), https://doi.org/10.1038/s41467-025-58717-2 ,
  optogenetic processed data https://figshare.com/articles/dataset/Data_Mouse_Opto/28440311/1
  — companion candidate for external validation of bounded perturbation responses.
  No numerical data were accessed or analyzed in this audit.

## Next decision gates

1. Precision feasibility: define a scientifically justified effect scale and margin
   before new tests. Derive prospective training/perturbation precision requirements
   from the development pilot; distinguish insufficient evidence from incompatibility.
   Freeze a disjoint confirmation grid, with required sensitivity and false-support
   limits and uncertainty. Avoid post-hoc relaxation of margin.
2. Independent nonlinear generator and observation model: nonlinear dynamics,
   measurement noise, subsampling, hidden states, alternative fitted candidates and
   latent-aware causal-discovery comparator. Do not equate recovering simulated
   direct effects with biological causal graph recovery.
3. Before any real-data numerical access, freeze the external resource, units,
   split by animal, endpoint, confound/perturbation assumptions, model fitting
   budgets, controls and thresholds. No dataset is yet approved or confirmed usable.
4. Proceed only if empirical contribution is differentiated from external baselines
   and existing work, with useful positive and negative outcomes. If not, stop this
   direction or reposition the original resource benchmark with explicitly limited
   scope. No promise of publication and no manuscript edit at this point.
5. Keep MouseClaimBench separate: no RDF, SHACL, ASP, profile/authorization,
   provenance integrity, deficit reasoning, or duplicated biological experiments.
