"""Packed-live exact export admission; synthetic fixtures, no Vivado/board."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_packed_live_export as e


class PackedExportTests(unittest.TestCase):
    def test_wrong_archive_before_decode(self):
        with patch.object(e.q,"records") as records:
            with self.assertRaises(ValueError):e.verify_receipts(b"wrong",b"unused","rev")
            records.assert_not_called()

    def test_tcl_delta(self):
        raw=(e.ROOT/e.ex.TCL).read_bytes()
        t=e.export_tcl(raw)
        self.assertEqual(t.replace(b"17702",b"15664").replace(b"expected {1.091 0.013}",b"expected {1.219 0.015}"),raw)
        for x in (b"launch_runs",b"route_design",b"open_hw_manager",b"program_hw_devices"):
            self.assertNotIn(x,t)
        with self.assertRaises(ValueError):e.export_tcl(raw+b"\n")

    def test_hwh_and_ps_compatibility(self):
        old=b'<EDKSYSTEM TIMESTAMP="a"><MODULE INSTANCE="ps"><PARAMETER NAME="clock" VALUE="100"/></MODULE></EDKSYSTEM>'
        new=old.replace(b'TIMESTAMP="a"',b'TIMESTAMP="b"')
        ps={name:b"ps:"+name.encode() for name in e.boot.PS_INIT}
        def fixture(h):
            return {"project/"+name:v for name,v in {**ps,e.boot.HWH:h}.items()}
        with patch.object(e.boot,"PS_INIT",{name:e.q.sha(v) for name,v in ps.items()}),patch.object(e.previous,"HWH_SHA",e.q.sha(old)),patch.object(e,"HWH_SHA",e.q.sha(new)):
            self.assertEqual(e.compatible_hardware(fixture(new),fixture(old))["hwh_sha256"],e.q.sha(new))
            bad=fixture(new);bad["project/psu_init.c"]=b"bad"
            with self.assertRaises(ValueError):e.compatible_hardware(bad,fixture(old))
            different=new.replace(b'100',b'101')
            with patch.object(e,"HWH_SHA",e.q.sha(different)):
                with self.assertRaises(ValueError):e.compatible_hardware(fixture(different),fixture(old))

    def test_snapshot_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"original";root.mkdir()
            work=Path(tmp)/"copy";work.mkdir()
            d={"project/example.bd":b"bd","project/example.hwh":b"hwh","fan.xdc":b"fan","generated_wrapper.v":b"wrapper"}
            files=dict(d)
            for name in e.n.route.SOURCES:
                leaf=Path(name).name
                d["route_snapshot/"+leaf]=("packed:"+leaf).encode()
                files["rtl_snapshot/"+leaf]=d["route_snapshot/"+leaf]
            files.update({e.ex.DCP:b"dcp",e.ex.XPR:b"xpr"})
            for name,raw in files.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
            with patch.multiple(e,DCP_SHA=e.q.sha(b"dcp"),DCP_BYTES=3):
                e.copy_project(root,work,d)
                for name in (e.ex.DCP,"project/example.hwh","rtl_snapshot/"+Path(e.packed.opt.BULK).name):
                    p=work/name;raw=p.read_bytes();p.write_bytes(b"bad")
                    with self.assertRaises(ValueError):e.verify_project(work,d)
                    p.write_bytes(raw)
                self.assertEqual((root/e.ex.DCP).read_bytes(),b"dcp")

    def test_binding_only_two_hashes_and_old_bit_refusal(self):
        native=e.prior.native
        prep=native.native.prep
        fsbl,pmu,dt,init,bl33,image,header,bit=(b"fsbl",b"pmu",b"d"*46310,b"init",b"bl33",b"i"*6160384,b"header",b"new bit")
        old_image=b"o"*6160384
        _,old_binding,old_sha=prep.package_header(prep.fmt.Layout(32,8,False),
            {"image":old_image,"dtb":dt,"initrd":init,"bl33":bl33},
            {"bitstream":e.live.candidate.BIT_SHA,"fsbl":e.q.sha(fsbl),"pmu":e.q.sha(pmu)},e.q.sha(header))
        old={"bound_linux.dtb":dt,"payloads/linux.dtb":dt+b"\0\0","payloads/pmufw.elf":pmu,
             "payloads/fsbl.elf":fsbl,"payloads/initramfs.cpio":init,"payloads/bl33_load0.bin":bl33,
             "payloads/linux_Image.bin":old_image,"m08_application_workload.h":header,
             "binding/binding.json":json.dumps({"binding":old_binding,"binding_sha256":old_sha}).encode()}
        ld={"candidate/"+e.n.HEADER:header,"retained/initramfs.cpio":init,
            "retained/bl33.bin":bl33,"linux_Image_padded.bin":image}
        with patch.multiple(e,HEADER_SHA=e.q.sha(header),IMAGE_SHA=e.q.sha(image)),patch.object(
            e.previous,"IMAGE_SHA",e.q.sha(old_image)),patch.object(e.live.candidate,"BINDING_SHA",old_sha),patch.object(
            native,"DT_SHA",e.q.sha(dt)),patch.object(native.native,"FSBL_SHA",e.q.sha(fsbl)),patch.object(
            native.native.fs.prior,"PMU_SHA",e.q.sha(pmu)):
            text,new=e.binding_inputs(ld,old,bit)
            self.assertIn(b",32U,8U,0U,4608U,",text)
            self.assertNotEqual(new["binding_sha256"],old_sha)
            restored=new["binding"];restored["outer_sha256"]["bitstream"]=e.live.candidate.BIT_SHA
            for row in restored["boot"]:
                if row["name"]=="image":row["sha256"]=e.q.sha(old_image)
            self.assertEqual(restored,old_binding)
            with self.assertRaises(ValueError):e.binding_inputs(dict(ld,**{"retained/bl33.bin":b"bad"}),old,bit)
            with patch.object(e.live.candidate,"BIT_SHA",e.q.sha(bit)):
                with self.assertRaises(ValueError):e.binding_inputs(ld,old,bit)


if __name__=="__main__":
    unittest.main()
