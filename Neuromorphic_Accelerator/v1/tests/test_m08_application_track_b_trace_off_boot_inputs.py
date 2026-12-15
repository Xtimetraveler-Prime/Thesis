"""Offline NPS1 boot-input gate tests. Synthetic FDT/XSA, no Vitis or board."""
import io
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_trace_off_boot_inputs as b
from test_m08_application_track_b_clock_review import fixture


class BootInputsTests(unittest.TestCase):
    def test_unaccepted_export_stops_before_route(self):
        with patch.object(b.ex, "verify_receipts") as verify:
            with self.assertRaisesRegex(ValueError, "^not accepted exact successful Track B trace-off export$"):
                b.verify_export(b"wrong", b"route", b"linux", b.EXPORT_REVS[0])
            verify.assert_not_called()

    def test_clock_topology_and_coverage(self):
        d=fixture()
        d["clock_interaction.rpt"]=d["clock_interaction.rpt"].replace(b"0.37",b"1.67").replace(b"55203",b"32209")
        d["route_timing.rpt"]="\n".join(f"{i+1}. checking {n} (0)" for i,n in enumerate(b.clock.REQUIRED_CHECKS)).encode()
        result=b.clock_review(d)
        self.assertEqual(result["timed_endpoints"],32209)
        self.assertTrue(result["zero_reported_check_counts"])
        self.assertFalse(result["cdc_full_coverage_proven"])
        for name,old,new in (("clock_interaction.rpt",b"32209",b"55203"),
                             ("validated_interfaces.txt",b"CONFIG.DATA_WIDTH=128",b"CONFIG.DATA_WIDTH=64"),
                             ("route_cdc.rpt",b"CDC Report\n",b"CDC Report\nunsafe\n"),
                             ("route_timing.rpt",b"no_clock (0)",b"no_clock (1)")):
            bad=dict(d,**{name:d[name].replace(old,new,1)})
            with self.subTest(name=name),self.assertRaises(ValueError):
                b.clock_review(bad)

    def test_reopened_checkpoint_reports(self):
        d={"export_drc.rpt":b"Checks found: 0\n","export_methodology.rpt":b"Checks found: 0\n",
           "export_route_status.rpt":b"# of logical nets... : 24166 :\n# of routable nets... : 13587 :\n# of fully routed nets... : 13587 :\n# of nets with routing errors... : 0 :\n",
           "export_timing.rpt":b" 1.672 0.000 0 32209 0.015 0.000 0 32209 3.500 0.000 0 9679\n"}
        with patch.object(b,"clock_review",return_value={"scope":"fixture"}) as review:
            self.assertEqual(b.check_export_reports(d,{}),{"scope":"fixture"})
            for name,old,new in (("export_drc.rpt",b"0",b"1"),("export_methodology.rpt",b"0",b"1"),
                                 ("export_route_status.rpt",b"13587",b"13586"),
                                 ("export_timing.rpt",b"3.500",b"-3.500"),
                                 ("export_timing.rpt",b"32209",b"55203")):
                with self.subTest(name=name),self.assertRaises(ValueError):
                    b.check_export_reports(dict(d,**{name:d[name].replace(old,new)}),{})
            self.assertEqual(review.call_count,1)

    def test_hardware_metadata_and_init(self):
        root = ET.Element("EDKSYSTEM")
        ps = ET.SubElement(root, "MODULE", INSTANCE="ps", MODTYPE="zynq_ultra_ps_e")
        params = ET.SubElement(ps, "PARAMETERS")
        expected = {"PSU__UART1__PERIPHERAL__ENABLE": "1", "PSU__UART1__PERIPHERAL__IO": "MIO 36 .. 37",
                    "PSU__PMU__GPO3__ENABLE": "1", "PSU__PMU__GPO4__ENABLE": "0",
                    "PSU__PMU__GPO5__ENABLE": "0", "PSU__USE__M_AXI_GP0": "1",
                    "PSU__USE__S_AXI_GP2": "1", "C_MAXIGP0_DATA_WIDTH": "128",
                    "C_SAXIGP2_DATA_WIDTH": "128", "PSU__CRL_APB__UART1_REF_CTRL__ACT_FREQMHZ": "99.999001",
                    "PSU__CRL_APB__LPD_LSBUS_CTRL__ACT_FREQMHZ": "99.999001",
                    "PSU__CRL_APB__PL0_REF_CTRL__ACT_FREQMHZ": "99.999001"}
        for k, v in expected.items():
            ET.SubElement(params, "PARAMETER", NAME=k, VALUE=v)
        init = {n: n.encode() for n in b.PS_INIT}
        def make(hwh, values):
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w") as z:
                z.writestr(b.HWH, hwh)
                for n, v in values.items():
                    z.writestr(n, v)
            return buffer.getvalue()
        hwh = ET.tostring(root)
        with patch.multiple(b, HWH_SHA=b.q.sha(hwh), PS_INIT={n:b.q.sha(v) for n,v in init.items()}):
            self.assertEqual(b.hardware(make(hwh, init)), (init, (99999001, 99999001)))
            with self.assertRaises(ValueError):
                b.hardware(make(hwh, dict(init, **{"psu_init.c": b"other"})))
            with self.assertRaises(ValueError):
                b.hardware(make(b"wrong", init))
        for p in params:
            original = p.get("VALUE")
            p.set("VALUE", "wrong")
            bad = ET.tostring(root)
            with patch.multiple(b, HWH_SHA=b.q.sha(bad), PS_INIT={n:b.q.sha(v) for n,v in init.items()}):
                with self.assertRaisesRegex(ValueError, "PS console"):
                    b.hardware(make(bad, init))
            p.set("VALUE", original)

    def test_native_return_is_not_link_evidence(self):
        good = "Vitis v2025.2\nLinking C executable fsbl.elf\nM085_VITIS_BASELINE_BUILD_RETURNED\nexit=0\n"
        self.assertTrue(b.baseline_success(good))
        for bad in (good.replace("Linking C executable fsbl.elf\n", ""),
                    good.replace("2025.2", "2024.2"), good + "FAILED: fsbl.elf\n",
                    good + "error: missing source\n", good + "M085_VITIS_BASELINE_BUILD_RETURNED\n"):
            self.assertFalse(b.baseline_success(bad))

    def test_exact_bsp_wrapper_and_pm_config(self):
        init={n:n.encode() for n in ("psu_init.c","psu_init.h")}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            prefix=root/b.protected.PREFIX.removeprefix("vitis_workspace/")
            for name,data in init.items():
                for i in range(5):
                    p=root/str(i)/name
                    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
                p=prefix/name;p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(b.protected.WRAPPED+data if name.endswith(".h") else data)
            with patch.object(b.protected,"HEADER_SHA",b.q.sha(b.protected.WRAPPED+init["psu_init.h"])):
                self.assertEqual(len(b.verify_bsp_init(root,init)),12)
                p=root/"0/psu_init.h";p.write_bytes(b.protected.WRAPPED+init["psu_init.h"])
                with self.assertRaises(ValueError):b.verify_bsp_init(root,init)
        self.assertEqual(b.pm_config_matches(b"config",b"config"),b.q.sha(b"config"))
        for changed in (b"",b"other"):
            with self.assertRaises(ValueError):b.pm_config_matches(changed,b"config")

    def test_actual_dtb_semantic_delta(self):
        for tool in ("dtc", "fdtput"):
            self.assertIsNotNone(shutil.which(tool), "install device-tree-compiler")
        source = r'''
/dts-v1/;
/ {
    compatible = "xlnx,zynqmp-sk-kv260-rev2";
    #address-cells = <2>; #size-cells = <2>;
    aliases { serial1 = "/axi/serial@ff010000"; };
    chosen {};
    memory@0 { device_type = "memory"; reg = <0 0 0 0x80000000>; };
    reserved-memory {
        #address-cells = <2>; #size-cells = <2>; ranges;
        nps1-ddr@7fe00000 { compatible = "shared-dma-pool"; reg = <0 0x7fe00000 0 0x100000>; no-map; phandle = <1>; };
        nps1-bl31@0 { reg = <0 0 0 0x200000>; no-map; };
    };
    cpus { cpu@1 { status = "disabled"; }; cpu@2 { status = "disabled"; }; cpu@3 { status = "disabled"; }; };
    firmware { zynqmp-firmware { status = "disabled"; }; };
    pwm-fan { compatible = "pwm-fan"; status = "okay"; };
    axi {
        #address-cells = <2>; #size-cells = <2>;
        npc1@a4000000 { compatible = "thesis,m08-npc1-static-owner"; reg = <0 0xa4000000 0 0x1000>; memory-region = <1>; status = "disabled"; };
        serial@ff010000 { reg = <0 0xff010000 0 0x1000>; status = "disabled"; assigned-clock-rates = <100>; };
    };
};
'''
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p/"base.dts").write_text(source)
            subprocess.run(["dtc", "-I", "dts", "-O", "dtb", "-o", p/"base.dtb", p/"base.dts"],
                           check=True, capture_output=True)
            original = (p/"base.dtb").read_bytes()
            final, memory, reserved = b.final_dt(original, p/"candidate.dtb", b"initrd", (99999001,99999001))
            nodes, _, _ = b.parse(final)
            old, _, _ = b.parse(original)
            self.assertEqual(nodes[b.linux.OWNER]["status"], b"okay\0")
            self.assertEqual(nodes[b.FAN]["status"], b"disabled\0")
            self.assertEqual(nodes[b.UART]["clocks"], struct.pack(">II",2,3))
            self.assertNotIn("assigned-clock-rates", nodes[b.UART])
            self.assertEqual(nodes["/chosen"]["linux,initrd-end"], struct.pack(">Q",0x06200006))
            self.assertEqual(nodes[b.linux.POOL], old[b.linux.POOL])
            for n in b.linux.DENY:
                self.assertEqual(nodes[n], old[n])
            self.assertEqual(memory, [(0,0x80000000)])
            self.assertIn(b.linux.WINDOW, reserved)
            self.assertEqual((p/"base.dtb").read_bytes(), original)
            for initrd, rates in ((b"", (99999001,99999001)), (b"x", (1,2))):
                with self.assertRaises(ValueError):
                    b.final_dt(original, p/"bad.dtb", initrd, rates)
            with self.assertRaises(ValueError):
                b.final_dt(final, p/"bad.dtb", b"initrd", (99999001,99999001))


if __name__ == "__main__":
    unittest.main()
