"""Offline NBO1 native binding and linked table tests (no vendor build)."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import os
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_guarded_tfa_native as n


class NativeTfaTests(unittest.TestCase):
    def fixture(self):
        return {k:k.encode() for k in n.PAYLOADS},dict(bitstream="11"*32,pmu="22"*32,fsbl="33"*32),"44"*32

    def test_option_b_baseline_payload_identity(self):
        # Independent exact key list from the protected-FSBL receipt contract.
        names=("linux_Image_padded.bin","application_console_disabled.dtb",
               "initramfs.cpio","bl33.bin","bl33.elf","boot_layout.json","workload.json",
               "m08_option_b_workload.h","baseline_fsbl.elf","baseline_config.words")
        baseline={name:name.encode() for name in names}
        protected=dict(baseline)
        n.verify_baseline_payloads(protected,baseline)
        # A legacy Option A alias must not substitute for the Option B header.
        for side in (0,1):
            pair=[dict(protected),dict(baseline)]
            pair[side]["m08_application_workload.h"]=pair[side].pop("m08_option_b_workload.h")
            with self.assertRaisesRegex(ValueError,"missing Option B baseline payload: m08_option_b_workload.h"):
                n.verify_baseline_payloads(*pair)
        for name in names:
            for side in (0,1):
                pair=[dict(protected),dict(baseline)]
                del pair[side][name]
                with self.subTest(name=name,side=side), self.assertRaisesRegex(ValueError,"missing Option B baseline payload:"):
                    n.verify_baseline_payloads(*pair)
            with self.subTest(name=name), self.assertRaisesRegex(ValueError,"baseline payload drift"):
                n.verify_baseline_payloads(dict(protected,**{name:b"changed"}),baseline)

    def test_wrong_original(self):
        with patch.object(n.q,"records") as records:
            with self.assertRaises(ValueError):n.accepted(b"wrong",n.ORIGINAL_REV)
            records.assert_not_called()

    def test_exact_binding_and_linked_tables(self):
        p,o,w=self.fixture()
        h,m,d=n.package_header(p,o,w)
        self.assertEqual(d,n.binding_digest(m))
        self.assertEqual((m["schema"],m["hidden"],m["lanes"],m["window"]),("NBO1_BOOT_BINDING_V1",32,16,1048576))
        self.assertFalse(m["physical_authorized"])
        self.assertIn(b"struct nbo_binding app_binding",h)
        self.assertNotIn(b"struct nps_binding",h)
        desc=bytes.fromhex(d)+struct.pack("<IIIIQQ",32,16,1,1048576,0x7fe00000,1048576)
        table=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4) for r in m["boot"])
        self.assertEqual(n.linked_tables(desc+table,m),dict(descriptor_offset=0,boot_table_offset=len(desc)))
        for raw in (desc+table+desc,desc+table[:-1],bytes(len(desc))+table):
            with self.assertRaises(ValueError):n.linked_tables(raw,m)
        for bad in (dict(p,dtb=b""),dict(p,extra=b"bad")):
            with self.assertRaises(ValueError):n.package_header(bad,o,w)
        self.assertNotEqual(n.package_header(dict(p,dtb=b"changed"),o,w)[2],d)

    def test_real_provider_lifetime(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"lifetime"
            subprocess.run(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic",
                "-I",str(ROOT/n.FW),str(ROOT/n.C_TEST),"-o",str(exe)],check=True)
            r=subprocess.run([str(exe)],check=True,capture_output=True,text=True)
            self.assertIn("M08_OPTION_B_LIFETIME_PASS live=96 fault_positions=96",r.stdout)
            print(r.stdout,end="")

    def test_enabled_dt_only_owner(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)/"candidate.dtb"
            before={n.fs.b.linux.OWNER:{"status":b"disabled\0"},"/other":{"status":b"disabled\0"}}
            good={n.fs.b.linux.OWNER:{"status":b"okay\0"},"/other":{"status":b"disabled\0"}}
            for actual,ok in ((good,True),(dict(good,**{"/other":{"status":b"okay\0"}}),False)):
                import copy
                with patch.object(n.fs.b.linux,"validate_dt",return_value=([],[])), \
                     patch.object(n.fs.b,"parse",side_effect=[(copy.deepcopy(before),[],0),(actual,[],0)]), \
                     patch.object(n.subprocess,"run"):
                    if ok:self.assertEqual(n.enabled_dt(b"dt",dst)[0],b"dt")
                    else:
                        with self.assertRaises(ValueError):n.enabled_dt(b"dt",dst)
                dst.unlink()
    def test_guarded_scope_and_provider(self):
        scope=n.guarded_scope()
        self.assertEqual(scope["secure_descriptor_abi"],0x10000)
        self.assertEqual(scope["normal_application_abi"],0x20000)
        self.assertEqual(scope["frames"]*scope["frame_bytes"],scope["capture_bytes"])
        self.assertEqual(scope["capture_bytes"],352256)
        self.assertEqual((scope["trace_cap"],scope["trace_mode"]), (1,0))
        self.assertEqual(scope["exchanges_per_live"],96)
        self.assertFalse(scope["physical_authorized"])
        files={n.PKG+"/"+name:(ROOT/n.FW/name).read_bytes()
               for name in ("m08_option_b_provider.h",n.SERVICE)}
        self.assertEqual(n.overlay_scope(files)["secure_descriptor_abi"],"0x00010000")
        for name,raw in files.items():
            with self.assertRaises(ValueError):
                n.overlay_scope(dict(files,**{name:raw+b"\n"}))

    def test_optional_guarded_original_and_binding(self):
        path=os.environ.get("M08_GUARDED_PROTECTED_ARCHIVE")
        if not path:self.skipTest("owner-local accepted protected FSBL required")
        raw=Path(path).read_bytes()
        d,bit,base=n.accepted(raw,n.q.current_revision())
        self.assertEqual(n.review_abi(base),n.guarded_scope())
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)/"application_candidate.dtb"
            bound,header,binding,digest,plan=n.generate_binding(dict(d,Image=base["Image"]),bit,dst)
            self.assertEqual(binding["outer_sha256"],dict(bitstream=n.fs.b.BIT_SHA,
                pmu=n.fs.prior.PMU_SHA,fsbl=n.FSBL_SHA))
            self.assertEqual(binding["workload_header_sha256"],n.q.sha(d["m08_option_b_workload.h"]))
            self.assertEqual(binding["trace"],1)
            self.assertEqual(plan["plan"]["image_size"],6356992)
            self.assertEqual(n.fs.b.parse(bound["application_candidate.dtb"])[0][n.fs.b.linux.OWNER]["status"],b"okay\0")
            for row in binding["boot"]:
                self.assertEqual(row["sha256"],n.q.sha(bound[n.PAYLOADS[row["name"]]]))
            self.assertEqual(digest,n.binding_digest(binding))
            self.assertIn(b"struct nbo_binding app_binding",header)
            self.assertFalse(binding["physical_authorized"])
        with self.assertRaises(ValueError):n.accepted(raw[:-1],n.ORIGINAL_REV)
        print("M08_OPTION_B_GUARDED_TFA_ORIGINALS_PASS")


if __name__=="__main__":unittest.main()
