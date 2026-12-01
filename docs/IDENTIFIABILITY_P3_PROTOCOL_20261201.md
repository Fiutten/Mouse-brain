# P3: external observational causal-discovery comparator (2026-12-01)

Exploratory comparison; no override of P2 NO-GO. No manuscript changes.
Use the P1A six linear regimes (same five-state coefficient matrices) with fresh
NumPy PCG64 seeds 60122026+1000*regime_index+replicate, eight independent replicates
per regime, eight sessions per replicate, 192 transitions per session after 24 burn
steps. Partial/full views paired. These are new draws, not P2 data.
Every comparator receives the identical observed arrays, no interventions or truth.
Use per-session conditional OLS slope for X->Y lag 1, two-sided 95% t lower bound >0.
Use official Tigramite 5.2.10.1 LPCMCI, ParCorr analytic, tau_min=0/tau_max=2,
pc_alpha=.05, default other settings. Multi-dataset DataFrame avoids fictitious
transitions between sessions. Record exact graph mark at X(t-1),Y(t) and all marks
at lag 1/2, plus p/val matrices. Report definite directed mark '-->', any adjacency,
and ambiguous/bidirected marks separately; PAG directed ancestry is not proof of
a direct synaptic edge. Do not equate no mark to absence in the true graph.
Use PCMCI+ with same input/tau_max/alpha as a second observational comparator
if supported. Its assumptions differ from LPCMCI; preserve results and errors.
Report per-regime/view counts; 8 replicates per cell are a smoke/diagnostic
sample and cannot certify low false-positive rates. No causal-superiority claim
against methods with different available evidence. Fix versions and capture
full rows + errors in workflow artifacts. Runtime cap; no silent exclusion of
failed runs. All scientific decisions remain provisional.
