"""Offline compatibility guard tests; no vendor/board."""
import io
from pathlib import Path
import sys
import tarfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_track_b_rmw_compatibility as c


class CompatibilityTests(unittest.TestCase):
    def test_hwh_timestamp_only(self):
        raw=b'<EDKSYSTEM EDWVERSION="1.2" TIMESTAMP="old" VIVADOVERSION="2025.2"><PORT ADDRESS="a"/></EDKSYSTEM>'
        self.assertEqual(c.hwh_semantic(raw),c.hwh_semantic(raw.replace(b"old",b"new")))
        self.assertNotEqual(c.hwh_semantic(raw),c.hwh_semantic(raw.replace(b'ADDRESS="a"',b'ADDRESS="b"')))
        with self.assertRaises(ValueError):c.hwh_semantic(b"not hwh")

    def test_xci_runtime_only(self):
        raw=b'<spirit:configurableElementValue spirit:referenceId="RUNTIME_PARAM.IPCACHESYNTHRUNTIME">59</spirit:configurableElementValue><clock>100</clock>'
        self.assertEqual(c.xci_semantic(raw),c.xci_semantic(raw.replace(b">59<",b">60<")))
        self.assertNotEqual(c.xci_semantic(raw),c.xci_semantic(raw.replace(b">100<",b">99<")))

    def test_archive_fail_closed(self):
        def archive(name="receipt/value",bad=False):
            stream=io.BytesIO()
            with tarfile.open(fileobj=stream,mode="w:gz") as ar:
                for key,value in ((name,b"data"),("receipt/SHA256SUMS",(c.sha(b"bad" if bad else b"data")+"  value\n").encode())):
                    info=tarfile.TarInfo(key);info.size=len(value);ar.addfile(info,io.BytesIO(value))
            return stream.getvalue()
        self.assertEqual(c.records(archive()),{"value":b"data"})
        for raw in (archive(bad=True),archive("receipt/../value")):
            with self.assertRaises(ValueError):c.records(raw)
        with self.assertRaises(ValueError):c.records(archive(),c.EXPORT)

    def test_hardware_guard(self):
        h=b'<EDKSYSTEM EDWVERSION="1.2" TIMESTAMP="old" VIVADOVERSION="2025.2"><PORT/></EDKSYSTEM>'
        x=b'<spirit:configurableElementValue spirit:referenceId="RUNTIME_PARAM.IPCACHESYNTHRUNTIME">59</spirit:configurableElementValue>'
        a={k:b"same" for k in c.PS+("nbo1_option_b_route.bda","kv260_board.png")}
        a.update({c.HWH:h,"nbo1_option_b.bit":b"old","xsa.xml":b"old","sysdef.xml":b"old","xsa.json":b"old"})
        b=dict(a)
        for k in ("nbo1_option_b.bit","xsa.xml","sysdef.xml","xsa.json"):b[k]=b"new"
        b[c.HWH]=h.replace(b"old",b"new")
        r={c.ACC:b"old","inputs/rtl/control.v":b"same",c.XCI:x,"project/"+c.HWH:h}
        s=dict(r,**{c.ACC:b"new",c.XCI:x.replace(b">59<",b">60<"),"project/"+c.HWH:b[c.HWH]})
        self.assertTrue(c.hardware_compare(a,b,r,s)["hwh_timestamp_only"])
        for delta in ({"psu_init.c":b"changed"},{c.HWH:b[c.HWH].replace(b"<PORT/>",b"<PORT X='1'/>")}):
            with self.assertRaises(ValueError):c.hardware_compare(a,dict(b,**delta),r,s)
        with self.assertRaises(ValueError):c.hardware_compare(a,b,r,dict(s,**{"inputs/rtl/control.v":b"changed"}))

    def test_binding_change(self):
        a={"outer_sha256":{"bitstream":c.OLD_BIT}}
        b={"outer_sha256":{"bitstream":c.NEW_BIT}}
        self.assertNotEqual(c.canonical_digest(a),c.canonical_digest(b))

if __name__=="__main__":unittest.main()
