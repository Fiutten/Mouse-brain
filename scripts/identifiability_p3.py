"""P3 observational comparator. No manuscript changes. See frozen protocol."""
import argparse
import collections
import importlib.metadata
import json
import pathlib
import traceback
import numpy as np
from scipy.stats import t
from tigramite import data_processing as pp
from tigramite.independence_tests.parcorr import ParCorr
from tigramite.lpcmci import LPCMCI
from tigramite.pcmci import PCMCI

REGIMES = ["direct", "indirect", "latent", "direct_confounded", "reverse", "null"]
# Match P1A: rows are targets, columns are lag-one sources.
def matrix(regime):
    a = np.diag([.25,.30,.30,.45,.20])
    a[4,3] = .70
    if regime == "direct": a[2,0] = .50
    if regime == "indirect": a[1,0] = .55; a[2,1] = .55
    if regime in ("latent","direct_confounded"):
        a[0,3] = .70; a[2,4] = .80
    if regime == "direct_confounded": a[2,0] = .35
    if regime == "reverse": a[0,2] = .50
    return a

def sample(a, seed):
    rng = np.random.default_rng(seed)
    x = np.zeros((8,5))
    data = []
    for i in range(24+193):
        x = x @ a.T + rng.normal(size=x.shape)
        if i >= 24: data.append(x.copy())
    return np.stack(data,axis=1)

def lag_test(data):
    slopes = []
    for session in data:
        x = np.column_stack((np.ones(len(session)-1),session[:-1]))
        slopes.append(float(np.linalg.lstsq(x,session[1:,2],rcond=None)[0][1]))
    m = float(np.mean(slopes))
    se = float(np.std(slopes,ddof=1)/np.sqrt(len(slopes)))
    return {"mean":m,"se":se,"positive":bool(m-t.ppf(.975,len(slopes)-1)*se>0)}

def finite_matrix(a):
    # Preserve undefined diagnostics as JSON null, never silently zero them.
    a=np.asarray(a,dtype=float)
    return np.where(np.isfinite(a),a,None).tolist()

def graph_result(r):
    g = r["graph"]
    return {"lag1_mark": str(g[0,2,1]), "lag2_mark": str(g[0,2,2]),
            "graph":g.tolist(),"p_matrix":finite_matrix(r["p_matrix"]),
            "val_matrix":finite_matrix(r["val_matrix"])}

def run(regimes):
    rows = []
    for regime in regimes:
        a = matrix(regime)
        assert np.max(np.abs(np.linalg.eigvals(a))) < 1
        for rep in range(8):
            seed = 60122026+1000*REGIMES.index(regime)+rep
            data = sample(a,seed)
            for view in ("partial","full"):
                observed = data[:,:,:3] if view=="partial" else data
                row={"regime":regime,"seed":seed,"view":view,
                     "n_sessions":8,"n_transitions":192,
                     "true_direct_lag1":float(a[2,0]),
                     "ols":lag_test(observed)}
                for method in ("lpcmci","pcmci_plus"):
                    try:
                        frame=pp.DataFrame({i:s.copy() for i,s in enumerate(observed)},analysis_mode="multiple")
                        ci=ParCorr(significance="analytic")
                        if method=="lpcmci":
                            result=LPCMCI(dataframe=frame,cond_ind_test=ci,verbosity=0).run_lpcmci(tau_min=0,tau_max=2,pc_alpha=.05)
                        else:
                            result=PCMCI(dataframe=frame,cond_ind_test=ci,verbosity=0).run_pcmciplus(tau_min=0,tau_max=2,pc_alpha=.05)
                        row[method]=graph_result(result)
                    except Exception as e:
                        row[method]={"error":repr(e),"trace":traceback.format_exc()}
                rows.append(row)
    summary=[]
    for regime in regimes:
        for view in ("partial","full"):
            g=[r for r in rows if r["regime"]==regime and r["view"]==view]
            s={"regime":regime,"view":view,"n":len(g),"ols_positive":sum(r["ols"]["positive"] for r in g)}
            for method in ("lpcmci","pcmci_plus"):
                s[method]=dict(collections.Counter(r[method].get("lag1_mark","ERROR") for r in g))
            summary.append(s)
    return {"protocol":"IDENTIFIABILITY_P3_PROTOCOL_20261201.md","tigramite":importlib.metadata.version("tigramite"),"numpy":np.__version__,"summary":summary,"rows":rows}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--regime",choices=REGIMES)
    p.add_argument("--output",required=True)
    args=p.parse_args()
    result=run([args.regime] if args.regime else REGIMES)
    path=pathlib.Path(args.output);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2,allow_nan=False))
    print("P3_SUMMARY="+json.dumps(result["summary"],separators=(",",":")))
    errors=sum("error" in r[m] for r in result["rows"] for m in ("lpcmci","pcmci_plus"))
    print("P3_ERRORS="+str(errors))
    if errors: raise SystemExit(2)
