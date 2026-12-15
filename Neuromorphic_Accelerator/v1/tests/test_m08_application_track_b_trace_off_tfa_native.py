"""Offline source gates; real native BL31 build remains owner-local."""
import json
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_trace_off_tfa_native as t


def elf(entry,segments):
    # Minimal synthetic ELF64 with file-backed LOAD and zero-fill.
    data=bytearray(0x1000)
    data[:6]=b"\x7fELF\x02\x01"
    struct.pack_into("<HHIQQ",data,16,2,183,1,entry,64)
    struct.pack_into("<HH",data,54,56,len(segments))
    for i,(address,raw,size,flags) in enumerate(segments):
        off=0x400+i*0x100
        struct.pack_into("<II6Q",data,64+i*56,1,flags,off,address,address,len(raw),size,1)
        data[off:off+len(raw)]=raw
    return bytes(data)


class ApplicationTfaTests(unittest.TestCase):
    def test_exact_original_gate(self):
        with patch.object(t.q,"records") as records:
            with self.assertRaisesRegex(ValueError,"^not accepted accepted scaled trace-off protected FSBL original$"):
                t.accepted(b"not original",t.ORIGINAL_REV)
            records.assert_not_called()

    def test_native_log_requires_application_and_dispatchers(self):
        files=(t.PKG+"/"+t.SERVICE,t.PKG+"/m085_hp0_xmpu.c",t.tfa.SIP,t.tfa.STD,t.tfa.SETUP,t.fs.prior.IPI)
        lines=["  CC      "+f for f in files]
        good="\n".join(lines+["  LD      build/zynqmp/debug/bl31/bl31.elf","bl31.bin successfully built","exit=0",""])
        self.assertTrue(t.build_log_ok(good))
        for line in lines:
            self.assertFalse(t.build_log_ok(good.replace(line,"",1)))
        for bad in (good.replace("exit=0","exit=1"),good.replace("  LD","  XX"),good.replace("exit=0","error: failed\nexit=0")):
            self.assertFalse(t.build_log_ok(bad))

    def test_binding_regeneration_and_mutations(self):
        bit=b"bit"; pmu=b"pmu"; fsbl=b"fsbl"; hdr=b"workload"
        w={"hidden":1000,"lanes":8,"trace":False,"window":97536,"first":0,"frames":3,
           "selected_pixels_sha256":t.fs.b.route.l.n.SELECTED_SHA,
           "checkpoint_sha256":t.prep.CHECKPOINT_SHA,"effective_weights_sha256":t.prep.WEIGHT_SHA,
           "pool_sha256":t.prep.POOL_SHA,"physical_authorized":False,"header_sha256":t.q.sha(hdr)}
        outer={"bitstream":t.q.sha(bit),"pmu":t.q.sha(pmu),"fsbl":t.q.sha(fsbl)}
        payloads={n:n.encode() for n in t.PAYLOADS}
        h,m,digest=t.prep.package_header(t.prep.fmt.Layout(1000,8,False),payloads,outer,t.q.sha(hdr))
        data={path:payloads[n] for n,path in t.PAYLOADS.items()}
        data.update({"workload.json":json.dumps(w).encode(),"m08_application_workload.h":hdr,
            "accepted_test3_pmufw.elf":pmu,"protected_fsbl.elf":fsbl,
            "binding/m08_application_package.h":h.encode(),
            "binding/binding.json":json.dumps({"binding":m,"binding_sha256":digest}).encode()})
        with patch.object(t.fs.b,"BIT_SHA",outer["bitstream"]),patch.object(t.fs.prior,"PMU_SHA",outer["pmu"]), \
             patch.multiple(t,FSBL_SHA=outer["fsbl"],BINDING_SHA=digest), \
             patch.object(t.fs.b.route.l.n,"HEADER_SHA",t.q.sha(hdr)):
            self.assertEqual(t.regenerate(data,bit),m)
            for n in ("linux_Image_padded.bin","application_candidate.dtb","initramfs.cpio","bl33.bin",
                      "m08_application_workload.h","protected_fsbl.elf","accepted_test3_pmufw.elf",
                      "binding/m08_application_package.h"):
                bad=dict(data);bad[n]+=b"x"
                with self.subTest(name=n),self.assertRaises(ValueError):
                    t.regenerate(bad,bit)
            with self.assertRaises(ValueError):t.regenerate(data,b"wrong bit")

    def test_linked_complete_tables(self):
        rows=[dict(base=base,bytes=4,sha256=t.q.sha(bytes([i])*4))
              for i,base in enumerate((0x02000000,0x06000000,0x06200000,0x08000000))]
        desc=bytes.fromhex(t.BINDING_SHA)+struct.pack("<IIIIQQ",1000,8,0,97536,0x7fe00000,0x100000)
        table=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4) for r in rows)
        load=b"prefix"+desc+table
        self.assertEqual(t.linked_tables(load,{"boot":rows}),dict(descriptor_offset=6,boot_table_offset=70))
        for bad in (load+desc,load+table,load.replace(desc,desc[:-1]+b"x"),load[:-1],
                    load.replace(desc,bytes.fromhex(t.BINDING_SHA)+struct.pack("<IIIIQQ",1000,8,1,97536,0x7fe00000,0x100000))):
            with self.assertRaises(ValueError):t.linked_tables(bad,{"boot":rows})

    def test_actual_scaled_lifetime_callbacks(self):
        import shutil, subprocess, tempfile
        cc=shutil.which("cc")
        self.assertIsNotNone(cc)
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"scaled"
            subprocess.run([cc,"-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic",
                            "-I",str(t.q.ROOT/t.FW),str(t.q.ROOT/t.C_TEST),"-o",str(exe)],check=True)
            self.assertEqual(subprocess.check_output([exe]),b"M08_TRACK_B_TRACE_OFF_LIFETIME_PASS live=96 fault_positions=96\n")

    def test_inventory_loads_and_ranges(self):
        data={"protected_fsbl.elf":elf(0xfffc0000,[(0xfffc0000,b"F",4,7)]),
              "accepted_test3_pmufw.elf":b"pmu",
              "bl33.elf":elf(0x08000000,[(0x08000000,b"BL33",4,5)])}
        addresses=(0x02000000,0x06000000,0x06200000,0x08000000)
        rows=[]
        for (n,path),addr in zip(t.PAYLOADS.items(),addresses):
            raw=b"BL33" if n=="bl33" else n.encode()
            data[path]=raw
            rows.append({"name":n,"base":addr,"bytes":len(raw),"sha256":t.q.sha(raw)})
        good=elf(0x1000,[(0x1000,b"abcd",8,5),(0x2000,b"ef",8,6)])
        values,inv=t.inventory(data,b"bit",{"boot":rows},good)
        self.assertEqual(values["bl31_load0.bin"],b"abcd"+bytes(4))
        self.assertEqual(len(inv["staged_extents"]),6)
        self.assertFalse(inv["loader_validated"])
        self.assertFalse(inv["boot_authorized"])
        self.assertEqual(inv["artifacts"]["bl31.elf"]["sha256"],t.q.sha(good))
        for bad in (elf(0x1000,[(0x1000,b"abcd",8,7),(0x2000,b"ef",8,6)]),
                    elf(0x1000,[(0x1000,b"abcd",8,5),(0x200000,b"ef",8,6)])):
            with self.assertRaises(ValueError):t.inventory(data,b"bit",{"boot":rows},bad)
        wrong=dict(data);wrong["bl33.bin"]=b"wrong"
        with self.assertRaises(ValueError):t.inventory(wrong,b"bit",{"boot":rows},good)
        overlap=[dict(r) for r in rows];overlap[0]["base"]=0x1000
        with self.assertRaises(ValueError):t.inventory(data,b"bit",{"boot":overlap},good)


if __name__=="__main__":
    unittest.main()
