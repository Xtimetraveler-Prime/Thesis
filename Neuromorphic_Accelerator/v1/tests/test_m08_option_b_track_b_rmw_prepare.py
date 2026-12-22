"""Focused binding and loader admission tests; no vendor or hardware."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_track_b_rmw_prepare as r


class PrepareTests(unittest.TestCase):
    def test_binding_reconstruction(self):
        payloads={k:b"sample"+k.encode() for k in r.n.PAYLOADS}
        outer={"bitstream":r.c.OLD_BIT,"fsbl":"11"*32,"pmu":"22"*32}
        workload=b"fixture"
        old_header,old,old_digest=r.n.package_header(payloads,outer,r.c.sha(workload))
        new_header,new,new_digest=r.n.package_header(payloads,dict(outer,bitstream=r.c.NEW_BIT),r.c.sha(workload))
        native={"payloads/"+name:payloads[k] for k,name in r.n.PAYLOADS.items()}
        native.update({"binding/binding.json":r.json.dumps({"binding":old}).encode(),"binding/m08_option_b_package.h":old_header})
        actual=dict(candidate_binding=new,old_binding_sha256=old_digest)
        with patch.object(r,"BINDING",new_digest):
            self.assertEqual(r.binding_header(actual,native,{"m08_option_b_workload.h":workload}),(new_header,new,new_digest))
            with self.assertRaises(ValueError):r.binding_header(actual,native,{"m08_option_b_workload.h":b"bad"})

    def test_loader_rebind(self):
        oldbit=b"oldbit";newbit=b"newbit"
        bundle={r.q.BIT:oldbit};values={"nbo1_option_b.bit":newbit}
        rows=[];lines=["m085_check_file $bit %d %s"%(len(oldbit),r.c.sha(oldbit))]
        for name,key in r.p.NAMES.items():
            v=name.encode();bundle["payloads/"+name]=v
            values[key]=bytes(len(v)) if name.startswith("bl31_load") else v
            row=dict(name=name,bytes=len(v),sha256=r.c.sha(v))
            if r.p.ADDR[name] is not None:row["address"]=r.p.ADDR[name]
            rows.append(row);lines.append("%s %d %s"%(name,len(v),r.c.sha(v)))
        lines.extend(["mwr -bypass-cache-sync 0xfffe9e80 0x4d303835","    nbo1_wait $uart",""])
        raw="\n".join(lines).encode();manifest=dict(runner_sha256=r.c.sha(raw),payloads=rows)
        total=sum(x["bytes"] for x in rows if "address" in x)
        with patch.object(r.c,"OLD_BIT",r.c.sha(oldbit)),patch.object(r.c,"NEW_BIT",r.c.sha(newbit)),patch.object(r.p,"DDR_BYTES",total):
            runner,new=r.rebind_runner(raw,manifest,bundle,values)
            self.assertIn(r.c.sha(newbit).encode(),runner)
            self.assertEqual(sum(a["sha256"]!=b["sha256"] for a,b in zip(rows,new)),2)
            for key in ("fsbl.elf","bl31_load0.bin"):
                changed=dict(values,**{key:b"bad"})
                with self.assertRaises(ValueError):r.rebind_runner(raw,manifest,bundle,changed)

if __name__=="__main__":unittest.main()
