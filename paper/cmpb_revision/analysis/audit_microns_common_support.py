"""Read-only MICrONS common-support diagnostic for the historical three cohorts.

Run from the Mouse-brain repository root. This does not overwrite any frozen
results. It requires the original cohort exports and the existing repository
analysis modules. Report deterministic common-support point contrasts only;
no pair-independence p-values or claims of independent biological replication.
"""
from pathlib import Path
import argparse,json,sys
import numpy as np
import pandas as pd


def support_summary(frame, group_columns, metric='readout_location'):
    """Use exactly the string-encoded stratum IDs of the legacy matched null."""
    connected=frame[frame['connected']].copy()
    controls=frame[~frame['connected']].copy()
    if connected.empty or controls.empty:
        raise ValueError('connected and non-connected pairs required')
    cg=connected[group_columns].astype(str).agg('|'.join,axis=1)
    ug=controls[group_columns].astype(str).agg('|'.join,axis=1)
    c=connected.assign(_group=cg).groupby('_group')[metric].agg(['size','mean'])
    u=controls.assign(_group=ug).groupby('_group')[metric].agg(['size','mean'])
    joined=c.join(u,how='left',lsuffix='_connected',rsuffix='_control')
    valid=joined['size_control'].notna()
    n=int(joined['size_connected'].sum());supported=int(joined.loc[valid,'size_connected'].sum())
    if not np.isfinite(connected[metric]).all() or not np.isfinite(controls[metric]).all():
        raise ValueError('nonfinite descriptor')
    unsupported=int(n-supported)
    common=None if not supported else float(((joined.loc[valid,'mean_connected']-joined.loc[valid,'mean_control'])*joined.loc[valid,'size_connected']).sum()/supported)
    means=joined['mean_control'].fillna(float(controls[metric].mean()))
    legacy_expected=float(((joined['mean_connected']-means)*joined['size_connected']).sum()/n)
    return {'connected_pairs':n,'control_pairs':len(controls),'connected_strata':len(joined),'unmatched_strata':int((~valid).sum()),'unmatched_connected_pairs':unsupported,'unmatched_fraction':unsupported/n,'matched_connected_pairs':supported,'legacy_expected_contrast_with_fallback':legacy_expected,'common_support_contrast':common}


def run(repo):
    sys.path.insert(0,str(repo.resolve()))
    from mousebrainbench.benchmarks.microns_primary_robustness import COHORTS,_load_units,_prepare_edges,_build_pair_frame,_add_metric_columns,_safe_cut_from_reference
    result={}
    for spec in COHORTS:
        units_file=repo/spec.units;edges_file=repo/spec.edges
        if not units_file.is_file() or not edges_file.is_file():
            result[spec.name]={'status':'missing_original_exports','units':str(units_file),'edges':str(edges_file)};continue
        units=_load_units(units_file);edges=_prepare_edges(edges_file,set(units['pt_root_id'].astype('int64')))
        frame=_build_pair_frame(units,edges);_add_metric_columns(frame,units)
        ref=frame[~frame['connected']].copy()
        for col,q in [('distance',8),('pre_degree',5),('post_degree',5)]:frame[col+'_bin']=_safe_cut_from_reference(frame[col],ref[col],q)
        result[spec.name]={'status':'computed','distance':support_summary(frame,['distance_bin']),'degree':support_summary(frame,['pre_degree_bin','post_degree_bin']),'distance_and_degree':support_summary(frame,['distance_bin','pre_degree_bin','post_degree_bin'])}
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());a=p.parse_args();print(json.dumps(run(a.repo),indent=2))
