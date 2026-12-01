"""Bounded schema-only audit. No neural traces, outcomes, or model fitting."""
import collections
import io
import json
import pathlib
import re
import urllib.request
import zipfile
import h5py
import numpy as np

BLOCK=1<<20
CAP=32*BLOCK
HEADERS={"User-Agent":"MouseBrainBench-schema-audit/1.0"}
def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers=HEADERS),timeout=30) as r:
        return json.loads(r.read(8_000_000))

class RangeFile(io.RawIOBase):
    def __init__(self,url):
        super().__init__()
        self.url=url; self.pos=0; self.transferred=0; self.cache={}
        req=urllib.request.Request(url,headers={**HEADERS,"Range":"bytes=0-0","Accept-Encoding":"identity"})
        with urllib.request.urlopen(req,timeout=30) as r:
            m=re.fullmatch(r"bytes 0-0/(\d+)",r.headers.get("Content-Range",""))
            if r.status!=206 or not m: raise OSError("range unsupported; refuse full download")
            self.size=int(m.group(1))
            self.url=r.geturl()
            if len(r.read(2))!=1: raise OSError("wrong probe length")
            self.transferred=1
    def readable(self):return True
    def seekable(self):return True
    def tell(self):return self.pos
    def seek(self,offset,whence=0):
        pos=offset if whence==0 else self.pos+offset if whence==1 else self.size+offset if whence==2 else -1
        if pos<0: raise OSError("invalid seek")
        self.pos=pos;return pos
    def read(self,n=-1):
        if n is None or n<0:n=self.size-self.pos
        n=max(0,min(n,self.size-self.pos))
        if n>CAP:raise OSError("single read exceeds cap")
        result=bytearray()
        while n:
            block=self.pos//BLOCK
            if block not in self.cache:
                start=block*BLOCK;end=min(start+BLOCK,self.size)-1
                want=end-start+1
                if self.transferred+want>CAP:raise OSError("transfer cap reached")
                req=urllib.request.Request(self.url,headers={**HEADERS,"Range":f"bytes={start}-{end}","Accept-Encoding":"identity"})
                with urllib.request.urlopen(req,timeout=30) as r:
                    if r.status!=206 or r.headers.get("Content-Range")!=f"bytes {start}-{end}/{self.size}":raise OSError("range response mismatch")
                    b=r.read(want+1)
                    if len(b)!=want:raise OSError("wrong range length")
                self.cache[block]=b;self.transferred+=want
            b=self.cache[block];offset=self.pos%BLOCK
            take=min(n,len(b)-offset)
            if take<=0:raise OSError("invalid block")
            result.extend(b[offset:offset+take]);self.pos+=take;n-=take
        return bytes(result)
    def readinto(self,b):
        data=self.read(len(b));b[:len(data)]=data;return len(data)

def stringify(x):
    return x.decode("utf-8","replace") if isinstance(x,bytes) else str(x)
def shape(d):
    return {"shape":list(d.shape),"dtype":str(d.dtype)}
def group_schema(g):
    return {k:shape(v) if isinstance(v,h5py.Dataset) else {"group":True} for k,v in g.items()}
def small_labels(group,allowed):
    result={}
    for key in allowed:
        if key in group and isinstance(group[key],h5py.Dataset):
            d=group[key]
            if d.ndim==1 and d.size<=100000:
                result[key]=dict(collections.Counter(stringify(v) for v in d[:]))
    return result
def inspect_nwb(asset):
    out={"path":asset["path"],"size":asset["size"]}
    url=f'https://api.dandiarchive.org/api/assets/{asset["asset_id"]}/download/'
    rf=None
    try:
        rf=RangeFile(url)
        with h5py.File(rf,"r") as f:
            out["root"]=list(f.keys())
            if "intervals/trials" in f:
                g=f["intervals/trials"]
                out["trials"]=group_schema(g)
                out["trial_labels"]=small_labels(g,["stimulus_type","stimulus_description","behavioral_epoch","is_valid","is_running","estim_target_region","stimulus_region","stimulus_target_region"])
            if "units" in f:
                g=f["units"]
                out["units"]=group_schema(g)
                out["unit_region_labels"]=small_labels(g,["brain_region","region","location","structure","structure_acronym"])
            if "acquisition" in f:
                out["acquisition"]={}
                for k,v in f["acquisition"].items():
                    out["acquisition"][k]=shape(v) if isinstance(v,h5py.Dataset) else {k2:shape(v2) for k2,v2 in v.items() if isinstance(v2,h5py.Dataset)}
    except Exception as e:out["error"]=repr(e)
    finally:
        if rf is not None:out["bytes_transferred"]=rf.transferred;rf.close()
    return out
def dandi():
    base="https://api.dandiarchive.org/api/dandisets/000458/versions/0.230317.0039/assets/?page_size=100"
    assets=sorted((x for x in get_json(base)["results"] if x["path"].endswith(".nwb")),key=lambda x:(x["size"],x["path"]))
    return [inspect_nwb(assets[0]),inspect_nwb(next(x for x in assets if x["size"]>10_000_000_000))]
def figshare():
    a=get_json("https://api.figshare.com/v2/articles/28440311")
    f=next(x for x in a["files"] if x["name"]=="tmpOptoSharing.zip")
    out={"file":f["name"],"size":f["size"],"file_id":f["id"]};rf=None
    try:
        rf=RangeFile(f'https://api.figshare.com/v2/file/download/{f["id"]}')
        with zipfile.ZipFile(rf) as z:
            files=[{"name":x.filename,"size":x.file_size,"compressed_size":x.compress_size} for x in z.infolist() if not x.is_dir()]
            out["file_count"]=len(files)
            out["extensions"]=dict(collections.Counter(pathlib.PurePosixPath(x["name"]).suffix.lower() for x in files))
            out["examples"]=files[:30]
            out["files"]=files
    except Exception as e:out["error"]=repr(e)
    finally:
        if rf is not None:out["bytes_transferred"]=rf.transferred;rf.close()
    return out

out={"scope":"schema_only_no_neural_values","dandi":None,"figshare":None}
for name,fn in [("dandi",dandi),("figshare",figshare)]:
    try:out[name]=fn()
    except Exception as e:out[name]={"error":repr(e)}
p=pathlib.Path("p4/schema.json");p.parent.mkdir(parents=True,exist_ok=True)
p.write_text(json.dumps(out,indent=2))
for name in ["dandi","figshare"]:
    data=out[name]
    if name=="figshare" and isinstance(data,dict):data={k:v for k,v in data.items() if k!="files"}
    print("P4_SCHEMA_"+name+"="+json.dumps(data,separators=(",",":")))
