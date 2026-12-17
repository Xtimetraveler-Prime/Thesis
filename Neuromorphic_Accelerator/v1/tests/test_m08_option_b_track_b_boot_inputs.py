"""Scaled boot-input identity guards; no Vitis or board."""
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import m08_option_b_track_b_boot_inputs as b


class BootInputsTests(unittest.TestCase):
    def test_wrong_original_stops_before_vendor(self):
        with self.assertRaisesRegex(ValueError, "accepted scaled disabled Linux"):
            b.verify_linux(b"wrong", b.LINUX_REV)
        with self.assertRaisesRegex(ValueError, "original scaled export"):
            b.verify_export(b"wrong", b"wrong", b.LINUX_REV)

    def test_scaled_metadata_and_denial(self):
        r = dict(status="M08_OPTION_B_LINUX_BUILD_ONLY_PASS", linux_built=True,
                 physical_authorized=False, board_access=False, vivado_run=False,
                 owner_enabled=False, dt_enabled=False, console_route_final=False, bl31_built=False,
                 layout=dict(capture_bytes=630308, layout=b.WORKLOAD, owner_enabled=False))
        d = {"result.json": json.dumps(r).encode(),
             "workload.json": json.dumps(b.WORKLOAD).encode(),
             "owner_symbols.json": json.dumps(b.SYMBOLS).encode()}
        b.check_linux_metadata(d)
        for key in ("physical_authorized", "owner_enabled", "dt_enabled", "board_access",
                    "vivado_run", "bl31_built", "console_route_final"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                b.check_linux_metadata(dict(d, **{"result.json": json.dumps(dict(r, **{key: True})).encode()}))
        for key, val in (("hidden", 32), ("frames", 1024), ("trace", 0), ("weight_bytes", 26112)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                b.check_linux_metadata(dict(d, **{"workload.json":
                    json.dumps(dict(b.WORKLOAD, **{key: val})).encode()}))
        with self.assertRaises(ValueError):
            b.check_linux_metadata(dict(d, **{"owner_symbols.json":
                json.dumps(dict(b.SYMBOLS, capture=26276)).encode()}))

    def test_ps_metadata(self):
        root = ET.Element("EDKSYSTEM")
        ps = ET.SubElement(root, "MODULE", INSTANCE="ps", MODTYPE="zynq_ultra_ps_e")
        params = ET.SubElement(ps, "PARAMETERS")
        expected = {"PSU__UART1__PERIPHERAL__ENABLE": "1", "PSU__UART1__PERIPHERAL__IO": "MIO 36 .. 37",
                    "PSU__PMU__GPO3__ENABLE": "1", "PSU__PMU__GPO4__ENABLE": "0",
                    "PSU__PMU__GPO5__ENABLE": "0", "PSU__USE__M_AXI_GP0": "1",
                    "PSU__USE__S_AXI_GP2": "1", "C_MAXIGP0_DATA_WIDTH": "128", "C_SAXIGP2_DATA_WIDTH": "128",
                    "PSU__CRL_APB__UART1_REF_CTRL__ACT_FREQMHZ": "99.999001",
                    "PSU__CRL_APB__LPD_LSBUS_CTRL__ACT_FREQMHZ": "99.999001",
                    "PSU__CRL_APB__PL0_REF_CTRL__ACT_FREQMHZ": "99.999001"}
        for k, v in expected.items():
            ET.SubElement(params, "PARAMETER", NAME=k, VALUE=v)
        init = {n: n.encode() for n in b.PS_INIT}
        def archive(hwh, values):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr(b.HWH, hwh)
                for n, v in values.items():
                    z.writestr(n, v)
            return buf.getvalue()
        hwh = ET.tostring(root)
        pins = {n: b.q.sha(v) for n, v in init.items()}
        with patch.multiple(b, HWH_SHA=b.q.sha(hwh), PS_INIT=pins):
            self.assertEqual(b.hardware(archive(hwh, init)), (init, (99999001, 99999001)))
            with self.assertRaises(ValueError):
                b.hardware(archive(hwh, dict(init, **{"psu_init.c": b"changed"})))
        for param in params:
            old = param.get("VALUE")
            param.set("VALUE", "wrong")
            bad = ET.tostring(root)
            with patch.multiple(b, HWH_SHA=b.q.sha(bad), PS_INIT=pins):
                with self.assertRaisesRegex(ValueError, "PS console"):
                    b.hardware(archive(bad, init))
            param.set("VALUE", old)

    def test_native_boundary_and_reuse(self):
        source = (b.route.ROOT / b.SELF).read_text()
        for forbidden in ('"vivado",', 'open_hw', 'program_hw', 'write_bitstream', 'route_design'):
            self.assertNotIn(forbidden, source)
        for required in ("recovery.verify(raw, rev)", "a.final_dt(", "pmu.accepted_pmu(",
                         "a.verify_bsp_init(", "a.pm_config_matches(", "7929856",
                         '"accepted_original_linux.tar.gz"'):
            self.assertIn(required, source)
        self.assertEqual(b.PS_INIT, b.a.PS_INIT)


if __name__ == "__main__":
    unittest.main()
