"""Native Linux source admission, exact owner extents and distinct service."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_stage_native as stage
import m08_option_b_prepare_package as pkg
import m08_option_b_build_linux as build


class NativeLinuxSourceTests(unittest.TestCase):
    def test_pilot_overlay_reconstructs_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);pool=d/"pixels";pool.write_bytes(bytes(1024*784))
            pins=[]
            for layer in pkg.m.plan(32)["layers"]:
                raw=pkg.w.encode([[0]*layer["sources"] for _ in range(layer["destinations"])])
                (d/("track_a_"+layer["name"]+".nwb")).write_bytes(raw);pins.append(pkg.sha(raw))
            with patch.dict(pkg.m.PINS,{32:tuple(pins)}),patch.object(pkg,"POOL_SHA",pkg.sha(pool.read_bytes())):
                out=d/"pilot";pkg.prepare(d,pool,32,1,0,1,out)
                files,meta=stage.kernel_overlay(out,d,pool,{"drivers/misc/Makefile":b"# vendor\n"})
                self.assertEqual(meta["capture_bytes"],26276)
                self.assertFalse(meta["owner_enabled"])
                self.assertIn(b"nbo1_option_b/",files["drivers/misc/Makefile"])
                self.assertIn(b'status = "disabled"',files["review/m08_option_b_review.dtso"])
                h=out/"m08_option_b_workload.h";h.write_bytes(h.read_bytes()+b"/* altered */")
                with self.assertRaises(ValueError):stage.check_workload(out,d,pool)

    def test_linked_extents(self):
        for hidden,weight in ((32,26112),(1000,806656)):
            sizes={"app_weight_image":weight,"app_pixels":784,
                   "capture":68+26*(hidden+10)*24,"trace_rows":26*(hidden+10)*24}
            text="\n".join(f"{i}: 00000000 {size} OBJECT LOCAL DEFAULT 1 {name}"
                           for i,(name,size) in enumerate(sizes.items()))
            self.assertEqual(stage.check_symbols(text,hidden),sizes)
            with self.assertRaises(ValueError):stage.check_symbols(text+"\n"+text,hidden)

    def test_service_binding_preserved(self):
        fw=ROOT/"firmware/tfa2025_2"
        old=(fw/"m08_application_custom_svc.c").read_text()
        new=(fw/"m08_option_b_custom_svc.c").read_text()
        self.assertIn("fid!=NBO_FID",new)
        self.assertIn("nbo_call(&service",new)
        self.assertIn("nps_boot_verify(app_boot,boot_map,NULL)",new)
        for a,b in (("static int app_exchange","static int binding_matches"),
                    ("static uint32_t probe_read","uint64_t custom_smc_handler")):
            self.assertEqual(old[old.index(a):old.index(b)],new[new.index(a):new.index(b)])
        with patch.object(stage.prior,"app_sip",return_value=b"\tcase 0xc2002001U:"):
            self.assertEqual(stage.app_sip(b""),b"\tcase 0xc2002002U:")
        self.assertEqual(build.POOL,"/reserved-memory/nbo1-ddr@7fe00000")
        self.assertEqual(build.OWNER,"/axi/nbc1@a4000000")


if __name__=="__main__":unittest.main()
