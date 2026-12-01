"""P4C: verify public archives and inspect headers only. Never unpickle."""
import ast, collections, gzip, hashlib, io, json, pathlib, re, struct, tempfile, urllib.request, zipfile

MIB=1024**2
OUT=pathlib.Path("p4c")
OUT.mkdir(exist_ok=True)
def download(record,name,expected,cap,dest):
    h=hashlib.md5(); n=0
    url=f"https://zenodo.org/records/{record}/files/{name}?download=1"
    req=urllib.request.Request(url,headers={"User-Agent":"MouseBrainBench-P4C/1.0"})
    with urllib.request.urlopen(req,timeout=40) as r, open(dest,"wb") as w:
        while True:
            b=r.read(MIB)
            if not b: break
            n+=len(b)
            if n>cap: raise ValueError("download cap exceeded")
            h.update(b); w.write(b)
    if h.hexdigest()!=expected: raise ValueError("checksum mismatch: "+h.hexdigest())
    return {"bytes":n,"md5":h.hexdigest()}
def npy_header(f):
    if f.read(6)!=b"\x93NUMPY": raise ValueError("not NPY")
    ver=tuple(f.read(2))
    if ver not in ((1,0),(2,0),(3,0)): raise ValueError("unsupported NPY version")
    n=struct.unpack("<H" if ver==(1,0) else "<I",f.read(2 if ver==(1,0) else 4))[0]
    if n>65536: raise ValueError("header cap")
    h=ast.literal_eval(f.read(n).decode("utf-8" if ver==(3,0) else "latin1"))
    return {"version":ver,"shape":h["shape"],"descr":h["descr"],"fortran_order":h["fortran_order"]}
def lafosse(p):
    out={"download":download(13851356,"IOfunction-PNAS-2024.zip","70c3f4becfa1df05dd1f1d9412d5ddf0",220*MIB,p),"npz":{},"notebook_source":{}}
    with zipfile.ZipFile(p) as z:
        members=z.infolist()
        if len(members)>500: raise ValueError("outer member cap")
        out["members"]=[{"name":x.filename,"size":x.file_size} for x in members]
        total=0
        for x in members:
            base=pathlib.PurePosixPath(x.filename).name
            if base.endswith(".npz"):
                try:
                    if x.file_size>64*MIB or total+x.file_size>250*MIB: raise ValueError("NPZ cap")
                    total+=x.file_size
                    with zipfile.ZipFile(io.BytesIO(z.read(x))) as inner:
                        if len(inner.infolist())>1000: raise ValueError("nested member cap")
                        result={}
                        for a in inner.infolist():
                            if a.filename.endswith(".npy"):
                                try:
                                    with inner.open(a) as f: result[a.filename]=npy_header(f)
                                except Exception as e: result[a.filename]={"error":repr(e)}
                        out["npz"][base]=result
                except Exception as e: out["npz"][base]={"error":repr(e)}
            if base.endswith(".ipynb"):
                try:
                    if x.file_size>4*MIB: raise ValueError("notebook cap")
                    nb=json.loads(z.read(x)); lines=[]
                    for i,c in enumerate(nb.get("cells",[])):
                        if c.get("cell_type")!="code": continue
                        src=c.get("source",""); src="".join(src) if isinstance(src,list) else src
                        for j,line in enumerate(src.splitlines()):
                            if re.search(r"np\.load|\.files|\bshape\b|\baxis\b|trial|stim|baseline|exptID|mouse|animal|frame|trace|allow_pickle",line,re.I):
                                lines.append({"cell":i,"line":j+1,"source":line[:500]})
                    out["notebook_source"][base]=lines[:400]
                except Exception as e: out["notebook_source"][base]={"error":repr(e)}
    out["fig2_files"]=sorted(k for k in out["npz"] if k.startswith("fig2_cell_traces_exptID"))
    out["fig2_suffixes"]=dict(collections.Counter(re.search(r"-(i\d+)\.npz$",k).group(1) if re.search(r"-(i\d+)\.npz$",k) else "unknown" for k in out["fig2_files"]))
    return out
def ribeiro(p):
    out={"download":download(17834168,"Dataset_B.npy.gz","15b4b5cefe26b120fc0481169d12d6eb",45*MIB,p)}
    with gzip.open(p,"rb") as f: out["header"]=npy_header(f)
    out["object_dtype_blocked"]=str(out["header"]["descr"]).startswith(("|O","<O",">O","O"))
    return out
out={"scope":"header_only_no_response_values_no_pickle","lafosse":None,"ribeiro":None}
with tempfile.TemporaryDirectory() as d:
    for name,fn in [("lafosse",lafosse),("ribeiro",ribeiro)]:
        try: out[name]=fn(pathlib.Path(d)/name)
        except Exception as e: out[name]={"error":repr(e)}
        print("P4C_"+name+"="+json.dumps({k:v for k,v in out[name].items() if k not in ("notebook_source","members")},separators=(",",":")),flush=True)
(OUT/"schema.json").write_text(json.dumps(out,indent=2))
# print only source lines useful for axes/labels, never outputs or response values.
for name,lines in out.get("lafosse",{}).get("notebook_source",{}).items():
    if isinstance(lines,list):
        selected=[x for x in lines if re.search(r"np\.load|\bshape\b|exptID|\baxis\b|\[.?(trial|trace|stim)|allow_pickle",x["source"],re.I)]
        print("P4C_SOURCE="+json.dumps({"notebook":name,"lines":selected[:75]},separators=(",",":")),flush=True)
