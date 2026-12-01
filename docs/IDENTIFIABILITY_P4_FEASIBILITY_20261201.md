# P4 feasibility stage: bounded schema inspection (2026-12-01)

P2 NO-GO remains binding. No biological fitting, no numerical response extraction,
no manuscript changes. Verify only whether the public data could support a future
falsification study. Use versioned DANDI 000458/0.230317.0039 and Figshare 28440311 v1.
Preselect smallest NWB and smallest NWB exceeding 10 GB by asset size (tie: path);
this is a schema audit, not a representative biological sample. Inspect trial-table
columns and categorical design labels, acquisition group names/shapes, unit-table
columns and unit count, and any small region-label columns, without reading neural
traces, spike times, response data or running a model. Inspect ZIP central directory
only for the Figshare file. Hard cap 32 MiB transferred per remote file, 1 MiB blocks,
range support required, no fallback to full archive downloads. Preserve network
and schema errors. Future work would require frozen endpoint, animal-level splits,
artifact exclusion, independent sham or defensible controls, perturbation semantics,
and a comparative design with same-information baselines. Do not equate stimulation
or evoked response with direct causal edge. Metadata audit cannot override NO-GO.
