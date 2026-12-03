"""Audit the frozen CMPB calibration; optional exact-condition replay (no new design)."""
import argparse,csv,hashlib,importlib.util,json,math,sys,os,gzip,zipfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
KEYS={'operating':('n_sessions','noise','seed'),'strength':('latency_step','topology_strength','seed'),'independent_var':('scenario','n_sessions','noise','seed')}
def key(k,r):return tuple(r[x] for x in KEYS[k])
def replay(task):
    root,k,r=task
    spec=importlib.util.spec_from_file_location('cmpb_cal',root/'analysis/run_continuous_calibration.py');m=importlib.util.module_from_spec(spec);sys.modules['cmpb_cal']=m;spec.loader.exec_module(m)
    if k=='independent_var':x=m.evaluate_var_case(r['scenario'],seed=r['seed'],n_sessions=r['n_sessions'],noise=r['noise'])
    else:x=m.evaluate_gaussian_case(seed=r['seed'],n_sessions=r.get('n_sessions',24),observation_noise=r.get('noise',.08),latency_step=r.get('latency_step',.08),amplitude_step=.25,candidate_topology_strength=r.get('topology_strength',1.0))
    diffs=[abs(x['mis']-r['mis'])]+[abs(x['stats'][a]-v) for a,v in r['stats'].items()]+[abs(x['block_scores'][a]-v) for a,v in r['block_scores'].items()]
    return k,key(k,r),x['passed']==r['passed'] and x['blocks']==r['blocks'],max(diffs),x['stats']==r['stats']
def audit(root, rerun):
    b=root/'results/continuous_calibration';p=b/'continuous_calibration.json';original=p.read_bytes() if p.exists() else gzip.decompress((b/'continuous_calibration.json.gz').read_bytes());d=json.loads(original);raw=d['raw'];out={'original_json_sha256':hashlib.sha256(original).hexdigest(),'frozen_checks':{},'rerun':None}
    for k,rs in raw.items():
        n={'operating':336,'strength':432,'independent_var':432}[k];assert len(rs)==n==len({key(k,r) for r in rs});assert all(r['passed']==all(r['blocks'].values()) for r in rs);assert all(math.isclose(r['mis'],sum(r['block_scores'].values())/3,abs_tol=1e-12) for r in rs)
        prefix={'operating':'part_operating_','strength':'part_strength_','independent_var':'part_var_'}[k];parts=[r for f in b.glob(prefix+'*.json') for r in json.loads(f.read_text())]
        if not parts and (b/'original_partition_records.zip').exists():
            with zipfile.ZipFile(b/'original_partition_records.zip') as archive:
                parts=[r for name in archive.namelist() if name.startswith(prefix) and name.endswith('.json') for r in json.loads(archive.read(name))]
        assert len(parts)==len(rs) and {key(k,r):r for r in parts}=={key(k,r):r for r in rs},k
        name={'operating':'operating_surface','strength':'strength_surface','independent_var':'independent_var'}[k];fields=KEYS[k][:-1];summary=d[name];assert len(summary)==n//12
        csvrows=list(csv.DictReader((b/(name+'.csv')).open()));assert len(csvrows)==len(summary)
        for row in summary:
            sub=[r for r in rs if all(r[a]==row[a] for a in fields)];assert len(sub)==12==row['n_runs'];assert math.isclose(sum(r['passed'] for r in sub)/12,row['pass_rate'],abs_tol=1e-12);assert math.isclose(sum(r['mis'] for r in sub)/12,row['mean_mis'],abs_tol=1e-12)
            for block in ('reproducibility','topology','direction'):assert math.isclose(sum(r['blocks'][block] for r in sub)/12,row[block+'_pass_rate'],abs_tol=1e-12)
            matched=[r for r in csvrows if all(str(row[a])==r[a] or (isinstance(row[a],(int,float)) and math.isclose(row[a],float(r[a]),abs_tol=1e-12)) for a in fields)];assert len(matched)==1,(k,row)
            for a in ('n_runs','pass_rate','mean_mis','reproducibility_pass_rate','topology_pass_rate','direction_pass_rate'):assert math.isclose(float(matched[0][a]),row[a],abs_tol=1e-12)
        out['frozen_checks'][k]={'records':n,'passes':sum(r['passed'] for r in rs),'partition_files_match':bool(parts),'aggregate_cells':len(summary),'csv_match':True}
    s=raw['strength'];out['strength_nonzero']={'runs':sum(r['latency_step']>0 and r['topology_strength']>0 for r in s),'passes':sum(r['passed'] for r in s if r['latency_step']>0 and r['topology_strength']>0)};out['contested_cell']={'latency':.02,'alpha':.1,'runs':12,'passes':sum(r['passed'] for r in s if r['latency_step']==.02 and r['topology_strength']==.1)}
    out['state_scenarios']={k:{'runs':len(rs),'passes':sum(r['passed'] for r in rs),'block_pass_counts':{bl:sum(r['blocks'][bl] for r in rs) for bl in ('reproducibility','topology','direction')}} for k in sorted({r['scenario'] for r in raw['independent_var']}) for rs in [[r for r in raw['independent_var'] if r['scenario']==k]]}
    if rerun:
        tasks=[(root,k,r) for k,rs in raw.items() for r in rs]
        with ProcessPoolExecutor(max_workers=min(6,os.cpu_count() or 1)) as pool: check=list(pool.map(replay,tasks,chunksize=8))
        out['rerun']={'runs':len(check),'decision_and_block_matches':sum(x[2] for x in check),'max_abs_metric_difference':max(x[3] for x in check),'exact_stat_dict_matches':sum(x[4] for x in check),'mismatch_ids':[x[:2] for x in check if not x[2] or x[3]>1e-10]}
    print(json.dumps(out,indent=2));return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--rerun',action='store_true');a=p.parse_args();audit(a.root,a.rerun)
