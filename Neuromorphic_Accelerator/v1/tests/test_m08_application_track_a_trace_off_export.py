"""Synthetic tests of exact trace-off export admission; no Vivado or hardware."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
import json

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_trace_off_export as e


class TraceOffExportTests(unittest.TestCase):
    def test_exact_archive_refusal(self):
        with patch.object(e.q,"records") as records:
            with self.assertRaises(ValueError):
                e.verify_receipts(b"wrong",b"unused","rev")
            records.assert_not_called()

    def test_tcl_delta(self):
        raw=(e.ROOT/e.ex.TCL).read_bytes()
        t=e.export_tcl(raw)
        self.assertEqual(t.replace(b"13070",b"15664").replace(b"expected {1.597 0.018}",b"expected {1.219 0.015}"),raw)
        for x in (b"launch_runs",b"route_design",b"open_hw_manager",b"program_hw_devices"):
            self.assertNotIn(x,t)
        with self.assertRaises(ValueError):e.export_tcl(raw+b"\n")

    def test_hwh_comparison(self):
        old=b'<EDKSYSTEM TIMESTAMP="a"><MODULE INSTANCE="ps"><PARAMETER NAME="clock" VALUE="100"/></MODULE></EDKSYSTEM>'
        new=old.replace(b'TIMESTAMP="a"',b'TIMESTAMP="b"').replace(b'><',b'>\n  <')
        self.assertEqual(e.hwh_semantics(old),e.hwh_semantics(new))
        self.assertNotEqual(e.hwh_semantics(old),e.hwh_semantics(new.replace(b'100',b'101')))
        self.assertNotEqual(e.hwh_semantics(old),e.hwh_semantics(new.replace(b'INSTANCE="ps"',b'INSTANCE="accel"')))
        with self.assertRaises(ValueError):e.hwh_semantics(b'<invalid/>')

    def test_snapshot_and_dcp_pins(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"original";root.mkdir()
            work=Path(tmp)/"copy";work.mkdir()
            d={"project/example.bd":b"bd","project/example.hwh":b"hwh","fan.xdc":b"fan","generated_wrapper.v":b"wrapper"}
            files=dict(d)
            for name in e.n.route.SOURCES:
                leaf=Path(name).name
                d["route_snapshot/"+leaf]=("live:"+leaf).encode()
                files["rtl_snapshot/"+leaf]=d["route_snapshot/"+leaf]
            files.update({e.ex.DCP:b"dcp",e.ex.XPR:b"xpr"})
            for name,raw in files.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
            with patch.multiple(e,DCP_SHA=e.q.sha(b"dcp"),DCP_BYTES=3):
                e.copy_project(root,work,d)
                for name in (e.ex.DCP,"project/example.hwh","rtl_snapshot/"+Path(e.n.profile.TOP).name):
                    p=work/name;raw=p.read_bytes();p.write_bytes(b"bad")
                    with self.assertRaises(ValueError):e.verify_project(work,d)
                    p.write_bytes(raw)
                self.assertEqual((root/e.ex.DCP).read_bytes(),b"dcp")

    def test_binding_delta_and_wrong_bit(self):
        native=e.prior.native
        prep=native.native.prep
        fsbl,pmu,dt,init,bl33,image,header,bit=(b"fsbl",b"pmu",b"d"*46310,b"init",b"bl33",b"i"*6160384,b"header",b"new bit")
        _,old_binding,old_sha=prep.package_header(prep.fmt.Layout(32,8,True),
            {"image":b"o"*6160384,"dtb":dt,"initrd":init,"bl33":bl33},
            {"bitstream":e.boot.BIT_SHA,"fsbl":e.q.sha(fsbl),"pmu":e.q.sha(pmu)},e.q.sha(b"old header"))
        old={"bound_linux.dtb":dt,"payloads/linux.dtb":dt+b"\0\0","payloads/pmufw.elf":pmu,
             "payloads/fsbl.elf":fsbl,"payloads/initramfs.cpio":init,"payloads/bl33_load0.bin":bl33,
             "binding/binding.json":json.dumps({"binding":old_binding,"binding_sha256":old_sha}).encode()}
        ld={"candidate/"+e.n.HEADER:header,"retained/initramfs.cpio":init,
            "retained/bl33.bin":bl33,"linux_Image_padded.bin":image}
        with patch.multiple(e,HEADER_SHA=e.q.sha(header),IMAGE_SHA=e.q.sha(image)), patch.multiple(
            native,DT_SHA=e.q.sha(dt),BINDING_SHA=old_sha),patch.object(native.native,"FSBL_SHA",e.q.sha(fsbl)),patch.object(
            native.native.fs.prior,"PMU_SHA",e.q.sha(pmu)):
            text,new=e.binding_inputs(ld,old,bit)
            self.assertEqual(new["binding"]["trace"],0)
            self.assertNotEqual(new["binding_sha256"],old_sha)
            self.assertIn(b",32U,8U,0U,4608U,",text)
            bad=dict(ld);bad["retained/bl33.bin"]=b"changed"
            with self.assertRaises(ValueError):e.binding_inputs(bad,old,bit)
            with patch.object(e.boot,"BIT_SHA",e.q.sha(bit)):
                with self.assertRaises(ValueError):e.binding_inputs(ld,old,bit)


if __name__=="__main__":
    unittest.main()
