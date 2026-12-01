"""P4 feasibility only: public metadata; no experimental traces or fitting."""
import json
import pathlib
import urllib.request
import urllib.parse
import collections
def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":"MouseBrainBench-research-metadata/1.0","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=30) as r:
        return json.loads(r.read(8_000_000))
def dandi():
    base="https://api.dandiarchive.org/api/dandisets/000458/versions/0.230317.0039/"
    meta=get(base)
    url=base+"assets/?page_size=100"
    assets=[]
    pages=0
    while url:
        if pages>=20: raise RuntimeError("pagination limit")
        if urllib.parse.urlparse(url).hostname!="api.dandiarchive.org": raise RuntimeError("unexpected host")
        r=get(url)
        assets.extend({"path":x["path"],"size":x["size"],"asset_id":x.get("asset_id",x.get("identifier"))} for x in r["results"])
        url=r.get("next")
        if url: url=urllib.parse.urljoin(base,url)
        pages+=1
    nwb=[x for x in assets if x["path"].endswith(".nwb")]
    return {"version": "0.230317.0039","version_metadata":meta,"n_assets":len(assets),"n_nwb":len(nwb),
            "n_subject_path_labels":len({x["path"].split("/")[0] for x in nwb}),
            "subject_sessions":dict(collections.Counter(x["path"].split("/")[0] for x in nwb)),
            "size_bytes":sum(x["size"] for x in assets),"assets":assets}
def figshare():
    a=get("https://api.figshare.com/v2/articles/28440311")
    return {"title":a.get("title"),"version":a.get("version"),"license":a.get("license"),
            "description":a.get("description"),"files":[{"name":f["name"],"size":f["size"],"id":f["id"],"downloadUrl":f.get("downloadUrl")} for f in a["files"]]}
def zenodo():
    a=get("https://zenodo.org/api/records/4720013")
    return {"title":a["metadata"]["title"],"license":a["metadata"].get("license"),"files":[{"key":f["key"],"size":f["size"],"checksum":f.get("checksum")} for f in a["files"]]}
out={"scope":"metadata_only_no_numeric_analysis","resources":{}}
for name,fn in [("dandi_000458",dandi),("figshare_28440311",figshare),("zenodo_4720013",zenodo)]:
    try:out["resources"][name]=fn()
    except Exception as e:out["resources"][name]={"error":repr(e)}
path=pathlib.Path("p4/metadata.json")
path.parent.mkdir(parents=True,exist_ok=True)
path.write_text(json.dumps(out,indent=2))
for name,res in out["resources"].items():
    s={k:v for k,v in res.items() if k not in ["version_metadata","assets","description"]}
    if "assets" in res:
        s["smallest_nwb"]=sorted((x for x in res["assets"] if x["path"].endswith(".nwb")),key=lambda x:x["size"])[:5]
    print("P4_"+name+"="+json.dumps(s,separators=(",",":")))
