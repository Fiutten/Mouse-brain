# Follow-up decision report — 2026-12-01

## Decision: NO-GO for incorporating the extension as a new methodological contribution or for resubmission

The earlier P0/P1A results remain frozen. No manuscript file, original Python MIS
implementation, historical result or publication freeze was modified. Do not
merge this branch. P2 fails its prospective feasibility criteria. P1B demonstrates
a standard uncertainty-versus-abstention tradeoff but not a sufficient advantage.
P3 is a small observational diagnostic, not a superiority test. P4 verifies
resource availability/schema, not real-data response validation. The paper
remains scientifically unready.

## P2: prospective precision check

Protocol commit 3451d5033a12d7c3b7b6d61baffa28549b1bf35b; code a73fe034f5aac0d02154086a4c20d5dc32a13447.
Retained margin .15; 960 disjoint synthetic datasets, 1920 paired-view
evaluations. All rows archived under results/identifiability_p2_20261201.
The simulator uses the exact finite-burn Gaussian contrast law; one 2000-session
explicit independent-arm comparison is retained. Analytic mean [.35,.1925],
explicit [.34178,.16383]; analytic covariance diagonal .46461/.46461 and
off-diagonal .25394; explicit .46560/.47245 and .26087. This is a finite-sample
sanity check, not independent scientific validation.

At 1024 perturbation sessions, direct and direct+confounded full-view candidate
support = 80/80 each. Both partial-view confounded regimes have 80/80 incompatible
responses and 0/80 direct supports. Full-view latent 1/80, reverse 1/80 and null
4/80 direct supports; reverse and null repeat across paired views. Five of twelve
fixed conditions fail (latent/full, reverse/both, null/both): NO_GO.
These false supports concern the positive-effect decision, not necessarily
inaccurate response compatibility. Null full and partial reference responses
remain within margin in 80/80; nominal simultaneous interval coverage is
70/80 at that cell, which warrants checking before any error guarantee.
The sensitivity improvement changes both training and perturbation budgets,
not just number of intervention sessions. 0/80 per cell would have Wilson upper
95% bound ~4.58%; 1/80 or 4/80 does not meet the <=5% bound.
No thresholds were changed. Initial archive API request failed due invalid
branch-ref URL; all simulations were rerun deterministically and saved as
per-regime files with summary. Independent Actions recomputation succeeded.

## P1B: nonlinear, noisy and coarsely sampled response diagnostics

Protocol b87d97d77eb148c557a0559a8b36987613dfa17e; code 0276bf4bcd7cf547bdb04f95ae963d37d59f5e76.
300 new datasets, 1200 paired model/view evaluations, 600 paired model comparisons.
Reference labels based on separate 20,000-trajectory common-noise Monte Carlo
response estimates; intervention arms actually evaluated are independent.
Under coarse sampling a recorded-step effect need not correspond to a direct
edge. Additive tanh basis is fixed but includes the generator's nonlinearity.
Under measurement error shifting recorded X is a candidate heuristic, not
an identified latent intervention. Margin .15 is exploratory and non-biological.

| Decision | Reference-compatible (960) | Reference-incompatible (240) |
|---|---:|---:|
| Interval compatibility | 916 | 0 |
| Interval incompatibility | 0 | 209 |
| Inconclusive | 44 | 31 |
| Plug-in compatibility | 957 | 1 |
| Plug-in incompatibility | 3 | 239 |

No ambiguous reference labels. 75 abstentions avoid 4 incorrect plug-in
decisions; this is not compelling superiority. Paired views and candidate
classes are not independent replicates. The prediction-winner and response-RMSE
winner differ in 405/600 comparisons; zero comparisons have an incompatible
prediction winner while the alternative is compatible. This is rank discordance,
not a demonstrated large decision benefit. All 240 reference-incompatible
candidates occur in partial-view latent/direct+confounded cells. No evidence
that the method handles borderline effects or arbitrary nonlinear generators.
All rows and comparisons archived under results/identifiability_p1b_20261201.

## P3: external observational baselines

Tigramite 5.2.10.1 LPCMCI and PCMCI+, ParCorr analytic, tau_max=2, pc_alpha=.05.
48 new simulated datasets; 96 paired-view evaluations, eight replicates/cell.
All comparators receive identical observations; no perturbation or truth data.
Initial simulator coefficient draft corrected to P1A before execution.
First Actions run 46625878245 failed before comparison due missing joblib.
Pinned joblib/scikit-learn/threadpoolctl dependencies and reran without changing
scientific parameters; run 46626161240 succeeded, zero reported method errors.
Full graph and p/val matrices stored as six run artifacts; the permanent
summary_from_actions.json records IDs and expiry (2027-03-01). Scripts and
pinned workflow allow regeneration after expiry. No full matrices are claimed
to have been permanently committed.

Partial-view latent confound: OLS 8/8 positive, LPCMCI 7/8 '-->' and 1/8 'o->',
PCMCI+ 8/8 '-->'; full view OLS 2/8, LPCMCI 6/8 no adjacency, 1/8 'o->',
1/8 '<->', PCMCI+ 2/8 '-->' and 6/8 no adjacency. No such marks in the indirect,
reverse, null cases. These PAG marks are not equivalent to direct synaptic
edges; an absence of a mark is not proof of no edge. Results are small-sample
diagnostics of a constructed confounding case. Do not claim superiority of
our interventional test over observational algorithms with less information.

## P4: external data feasibility, not validation

Public catalog checked by Actions, run 46626161240. DANDI 000458 v0.230317.0039:
24 NWB assets, 23 distinct subject path labels, 361,482,309,556 bytes. Figshare
28440311 v1: CC BY 4.0, one 1,501,595,640-byte ZIP. Zenodo 4720013:
54,554,997,242-byte data/code archive plus 14,547,965-byte publication PDF.
The last resource is the dataset already used by Sourmpis et al.; not a novel
external test merely by reusing it.

Bounded schema audit run 46626711604 succeeded. Two NWBs selected before
access by size (smallest, and smallest >10 GB), and ZIP central directory.
- Smallest NWB sub-521885: 360 trials, electrical biphasic MOs only; EEG 30
  channels, no units table. 2,809,627 bytes transferred.
- 11.69 GB sub-551399: 1440 trials, all electrical biphasic MOs, awake/
  isoflurane/recovery, 593 units with location labels including VAL (82), PL
  (205), MOs (99). EEG and two LFP probe groups. 9,845,618 bytes transferred.
- Figshare: 99,668 files (99,444 NPY, 128 CSV, 96 pickle), including PSTH and
  trial-specific spike-latency files. 21,006,329 bytes transferred. No files
  extracted or pickles deserialized.
No neural response values or fitted results were inspected. Both examined
NWB tables contain only active electrical stimulation; no sham label there.
Cannot infer lack of sham across all files. Need defensible non-stimulation
windows or matched sham, artifact exclusion, cross-animal split, known
perturbation amplitude/target mapping and a meaningful biological tolerance.
Raw electrical stimulation is not a localized unit shift or evidence of
a direct synaptic connection. P4 numerical analysis is deferred, not passed.
Artifacts and permanent log summaries retained under results/identifiability_p4_20261201.

## Reproducibility

Run https://github.com/Fiutten/Mouse-brain/actions/runs/46626161240: nine jobs
succeeded (P2 and P1B every archived row and summary compared to 1e-10
relative/absolute floor; six external comparator jobs; metadata).
Run https://github.com/Fiutten/Mouse-brain/actions/runs/46626711604: bounded schema
audit succeeded. P0/P1A reproduction from earlier run 46606757270 remains valid.
The actions verify computational reproducibility, not biological validity.

## P5: novelty and separation

Direct antecedents:
- Qian et al., NeurIPS 2024, Partial observation can induce mechanistic
  mismatches in data-constrained models of neural dynamics:
  https://proceedings.neurips.cc/paper_files/paper/2024/hash/7caf9d251b546bc78078b35b4a6f3b7e-Abstract-Conference.html
  Already shows mechanism mismatches in teacher/student networks under partial
  observation despite matching recorded dynamics.
- Sourmpis et al., eLife 106827 (final version 2026),
  https://doi.org/10.7554/eLife.106827.3 :
  already compares observationally fitted models via synthetic and real
  optogenetic perturbations.
- Computation-through-Dynamics Benchmark:
  https://pmc.ncbi.nlm.nih.gov/articles/PMC11839132/ :
  standardized synthetic dynamics data, training/evaluation and quality metrics.
- Learning neural evolution operators: from decoding to identifiable causal
  state-space models (2026), doi:10.1088/1741-2552/ae9345:
  articulates observational equivalence, identifiability and perturbation-based
  falsification. Perspective, not a claim that the exact tests coincide.
Thus partial observability, a nonlinear simulator, or adding perturbations
does not establish methodological novelty. Standard interval equivalence
tests and conjunctive requirements are not new algorithms either.

Read-only comparison against MouseClaimBench main 68617ba0de1c6fdd11b859c6599b42e7926b021e:
docs/PRIOR_SUBMISSION_OVERLAP_DISCLOSURE.md and both DANDI profile configs.
Existing paper uses DANDI 001176 and 000039, not 000458 in those frozen protocols.
Allen VBN, Static/Dynamic Sensorium, IBL and MICRONS reuse is explicitly disclosed;
MICRONS dependence-aware extension remains within the same volume. New synthetic
scripts use no knowledge-graph profiles, SHACL/ASP, integrity or deficit reasoning.
Do not make general claim authorization the contribution of MouseBrainBench,
or re-present shared datasets/results as new independent biological evidence.
This verifies concrete boundaries but is not a full text-similarity audit of
a future manuscript. MouseClaimBench unchanged.

## Research stop and editorial decision

Do NOT include these results wholesale as a novelty rescue or submit the
rejected CMPB version with a new cover letter. Retain all work. P0/P2/P1B/P3
could be limited diagnostic controls in a substantially revised resource paper,
but only after correction/removal of the original oracle-dependent synthetic
claims, an explicit scope change, and author review. No such edits authorized
or made in this turn. Further synthetic sweeps or margin tuning are not justified.

A possible final research investment is an independently frozen empirical
model-falsification study with a meaningful effect tolerance and multiple
candidate models on actual perturbation data, compared against standard
equivalence/calibration methods using exactly the same observations and
interventions. Prior work makes even this a high-risk research direction.
Before execution establish trial/control feasibility, subject-level independent
splits, practical precision, and a distinct question not already answered by
Qian/Sourmpis/CtDB. If those conditions cannot be met, stop the methodological
extension and decide between a narrowly scoped resource/software publication
and discontinuing this paper. No publication guarantee.
