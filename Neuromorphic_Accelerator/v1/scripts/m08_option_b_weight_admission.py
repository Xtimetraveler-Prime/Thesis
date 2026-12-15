#!/usr/bin/env python3
"""Offline replay of exact accepted workload headers, no build or board."""
import argparse
import hashlib
import io
import json
from pathlib import Path,PurePosixPath
import re
import sys
import tarfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from neuromorphic_accelerator_v1 import m08_option_b_weights as w

ORIGINALS={
    "track_a":("ca269805dcfb4ca6d714ae9375549a2da80917fdb65048512603a46f5f77fd8e",84539483,
               "50d0865a43a7d6d6401a11e35c578942331322a5ce679ab6f576868c227eaf98",32),
    "track_b":("415acf7316723e06eb7c0973f268166ea44c0e9427b5beda7b90b3b794b8f1a6",153035473,
               "a2af0c79a5932bee0d13e8e2ed1dfe4f1aae27012afd5454bdbb3f8402bb7b2e",1000),
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def find_header(raw,expected,*,budget=768*1024*1024):
    """Search only existing accepted nested receipts; exact pinned header.
    No member extracted to disk. Bound recursion and compressed bytes read.
    """
    visited=set()
    def search(blob,depth):
        nonlocal budget
        if depth>16:
            raise ValueError("nested archive depth")
        digest=sha(blob)
        if digest in visited:return None
        visited.add(digest)
        budget-=len(blob)
        if budget<0:raise ValueError("nested archive byte budget")
        with tarfile.open(fileobj=io.BytesIO(blob),mode="r:gz") as t:
            members=t.getmembers()
            names=set()
            for m in members:
                path=PurePosixPath(m.name)
                if (path.is_absolute() or ".." in path.parts or m.name in names
                    or not (m.isfile() or m.isdir())):
                    raise ValueError("unsafe archive member")
                names.add(m.name)
            for m in members:
                if m.isfile() and PurePosixPath(m.name).name=="m08_application_workload.h" and m.size<=8*1024*1024:
                    value=t.extractfile(m).read()
                    if sha(value)==expected:return value
            nested=[m for m in members if m.isfile() and
                PurePosixPath(m.name).name.startswith("accepted_") and m.name.endswith(".tar.gz")]
            for m in sorted(nested,key=lambda m:(-m.size,m.name)):
                if m.size>budget:raise ValueError("nested archive byte budget")
                result=search(t.extractfile(m).read(),depth+1)
                if result is not None:return result
        return None
    value=search(raw,0)
    if value is None:raise ValueError("exact accepted workload header absent")
    return value


def matrices(header,hidden):
    if hidden not in (32,1000) or not re.search(rb"(?m)^#define APP_HIDDEN "+str(hidden).encode()+rb"U$",header):
        raise ValueError("workload geometry")
    def array(name,rows,cols):
        matches=re.findall(rb"static const na_s32 "+name+rb"\[\] = \{([^}]+)\};",header)
        if len(matches)!=1 or not re.fullmatch(rb"\s*(?:-?\d+\s*,\s*)+",matches[0]):
            raise ValueError("weight declaration")
        values=tuple(map(int,re.findall(rb"-?\d+",matches[0])))
        if len(values)!=rows*cols:raise ValueError("weight extent")
        return tuple(values[i:i+cols] for i in range(0,len(values),cols))
    return array(b"app_input_weights",hidden,784),array(b"app_output_weights",10,hidden)


def admitted(path,track):
    digest,size,header_digest,hidden=ORIGINALS[track]
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=size:
        raise ValueError("accepted original extent")
    raw=path.read_bytes()
    if sha(raw)!=digest:raise ValueError("accepted original identity")
    header=find_header(raw,header_digest)
    weights=matrices(header,hidden)
    images=[]
    for name,original in zip(("input_hidden","hidden_readout"),weights):
        encoded=w.encode(original)
        layer=w.decode(encoded)
        if layer.dense()!=original:raise ValueError("roundtrip mismatch")
        # Independent destination-major reference on adversarial subsets.
        for active in ((),tuple(range(layer.sources)),tuple(range(0,layer.sources,2)),
                       tuple(range(1,layer.sources,2)),(layer.sources-1,)):
            if layer.gather(active)!=tuple(sum(row[i] for i in active) for row in original):
                raise ValueError("subset accumulation mismatch")
        images.append((name,encoded))
    report=w.layout(images)
    report.update(original_sha256=digest,header_sha256=header_digest,
        image_sha256={n:sha(v) for n,v in images},exact_roundtrip=True,subset_checks=10,
        original_weights_only=True,physical_authorized=False)
    return report,images


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ("track-a","track-b","out"):
        p.add_argument("--"+flag,type=Path,required=True)
    a=p.parse_args()
    if a.out.exists() or a.out.is_symlink():raise FileExistsError(a.out)
    reports={};files={}
    for name,path in (("track_a",a.track_a),("track_b",a.track_b)):
        reports[name],images=admitted(path,name)
        for n,v in images:files[name+"_"+n+".nwb"]=v
    a.out.mkdir(parents=True,exist_ok=False)
    for name,raw in files.items():(a.out/name).write_bytes(raw)
    (a.out/"report.json").write_text(json.dumps(dict(
        status="M08_OPTION_B_WEIGHT_ADMISSION_ONLY",tracks=reports,
        accepted_exchanges_per_live=96,native_or_physical_authorized=False),indent=2,sort_keys=True)+"\n")
    print("M08_OPTION_B_WEIGHT_ADMISSION_ONLY tracks=2 layers=4 exact_roundtrip=1 KEEP_96")


if __name__=="__main__":
    main()
