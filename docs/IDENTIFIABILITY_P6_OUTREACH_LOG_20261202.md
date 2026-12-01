# P6 outreach and next decision log — 2026-12-02

## Status and source of evidence
The corresponding researcher confirmed in the project conversation that both emails were sent from the institutional account. Recorded 2026-12-02 (Europe/Madrid); exact sending timestamps, Message-IDs, delivery receipts, and actual sent-message bytes have not been independently checked. The prepared subjects and requests below are reconstructed from the final institutional-send drafts in the conversation, not from mailbox exports. Status for both contacts: SENT (author-confirmed), response not yet reported. This supersedes only the outreach status ("drafts prepared; not sent") in IDENTIFIABILITY_P6_STRATEGY_AND_SEPARATION_20261202.md; its scientific NO-GO and scope restrictions remain unchanged. No private correspondence body or institutional account identifiers added to the repository. No data-sharing, authorship, or collaboration commitment has been made.

## Contact 1 — Mark H. Histed
- Study: LaFosse et al., Cellular-resolution optogenetics reveals attenuation-by-suppression in visual cortical neurons (PNAS 2024).
- Public archive: https://doi.org/10.5281/zenodo.13851356
- Prepared subject: Research collaboration and data availability – Cortical responses to optogenetic perturbations
- Request: full simultaneously imaged population including non-targeted cells; original trial timestamps and stimulation-pattern IDs; target-cell identities and stimulus parameters; unperturbed recordings and optical-artifact correction; clarification of trial alignment across cells in the public data.
- Purpose: determine feasibility of held-out physical perturbation prediction using population-level recordings; explore collaboration if mutually appropriate.
- Current blocker: P4C confirmed the selected-cell trace archive, not full synchronized population or physical-pattern mapping.
- Next evidence: author reply, file inventory, data-use terms, and explicit trial/target/population alignment.

## Contact 2 — Dietmar Plenz
- Study: Ribeiro et al., Critical scaling of novelty in the cortex (Nature Communications); related ensemble stimulation work mentioned in the request.
- Public archive: https://doi.org/10.5281/zenodo.17834168
- Prepared subject: Potential research collaboration – Computational modelling of cortical perturbation responses
- Request: trial-resolved population recordings in a safe numeric format (HDF5/NWB/NPZ); animal/session/stimulation-target IDs; timestamps and physical stimulus parameters; all attempted targets including non-responsive cells; unperturbed or sham periods where available; recordings without future-frame temporal interpolation if available.
- Purpose: same physical-perturbation generalization question; avoid outcome selection and temporal leakage.
- Current blocker: object-dtype archive, unverified full population and trial semantics, selection on response, future-frame preprocessing.
- Next evidence: author reply, numeric export or auditable safe conversion, documentation of selection and preprocessing, physical stimulus mapping and data-use terms.

## Focus: one question, no scope expansion
Does the relative predictive performance of neural dynamical models change between held-out trials from familiar stimulation patterns and held-out complete physical stimulation patterns, at matched information and training budgets, across independent experimental resources? This is a candidate question, not a result or established novelty claim. Wagenmaker and Sourmpis remain the nearest comparators. No new acquisition algorithm, MIS variant, claim authorization, non-compensatory evidence gate, semantic risk or deficit explanation. Do not copy MouseClaimBench code, results, datasets as new evidence, or alter either submitted manuscript. Preserve all earlier negative and inconclusive results.

## Ordered next actions
1. While awaiting replies: resolve the exact Wagenmaker/Sourmpis train/validation/test grouping, input representation, trial/pattern holdout, population vs behavioral endpoints, training budget, baseline code/data licensing and availability. Record source locations and unresolved questions, and identify whether our proposed contrast adds a substantive empirical question. Do not open a broad literature search or start fitting. If direct overlap leaves no distinct contribution, stop B-prime.
2. On reply: log author-provided facts and any restrictions separately from assumptions. Do not publish private messages or restricted data; retain local/institutional evidence and sanitized metadata only. Verify population completeness, simultaneous alignment, physical stimulus labels, animal/session independence, trial order, preprocessing, artifact masks, training windows, and inclusion of attempted targets. Require two compatible independent experimental resources for cross-resource generalization; a single usable resource is exploratory only. A positive reply alone is not a scientific pass.
3. Only after data and novelty feasibility: freeze P4D before reading held-out responses. Within-animal matched trial budgets, pattern-group-disjoint training/validation/test, comparator trial-holdout split, train-only preprocessing, common measured inputs and equal tuning budget; fixed continuous trajectory/contrast error and paired animal-level uncertainty. Calibrate the effect size/normalization on independent development data, not held-out outcomes. Document pattern support (e.g., novel combinations of known targets vs entirely unobserved targets), avoid impossible input mapping, and make the information set identical for every model. No causal-edge recovery claim.
4. Only after the frozen protocol passes: P4E run persistence/mean and appropriate regularized AR, low-rank AR and nonlinear RNN comparators, with relevant published implementations when reproducible; preserve all model-by-animal outputs, learning curves, error, compute budget, and negative outcomes. Repeat on the second independent resource. No outcome-driven metric/split repair.
5. P6 final decision: revise only if the empirical finding is useful, robust, distinct from nearest prior work and clearly separate from MouseClaimBench. Otherwise stop the methodological article and assess a narrowly scoped software/resource publication without double counting. Main and manuscript remain frozen.

## Follow-up
Recommend one polite reminder after 7–10 working days if no reply (not scheduled or sent). No repeated unsolicited outreach, and no new synthetic sweeps while blocked.
