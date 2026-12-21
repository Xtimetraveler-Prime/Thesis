"""Offline NBO1 boot-input gate tests. Synthetic FDT/XSA and optional exact originals, no Vitis or board."""
import io
import os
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
import m08_option_b_guarded_boot_inputs as b


class BootInputsTests(unittest.TestCase):
    def test_unaccepted_export_stops_before_route(self):
        with patch.object(b.ex, "verify_receipts") as verify:
            with self.assertRaisesRegex(ValueError, "accepted guarded NBO1 export"):
                b.verify_export(b"wrong", b"linux", b.EXPORT_REV)
            verify.assert_not_called()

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

    def test_reopened_reports_and_config(self):
        d = {"export_route_status.rpt": b"# of routable nets... : 18546 :\n# of fully routed nets... : 18546 :\n# of nets with routing errors... : 0 :\n",
             "export_drc.rpt": b"Checks found: 0\n", "export_methodology.rpt": b"Checks found: 0\n",
             "export_timing.rpt": b"0.973 0.000 0 38720 0.011 0.000 0 38720 3.500 0.000 0 11786\n",
             "export_checks.txt": b"max=0.973\nmin=0.011\nfan=GND_OBUF_A12\nphysical_release=NO\n"}
        self.assertEqual(b.check_export_reports(d)["routed_nets"], 18546)
        for name, old, new in (("export_timing.rpt", b"38720", b"38721"),
                               ("export_drc.rpt", b"0", b"1"),
                               ("export_checks.txt", b"NO", b"YES")):
            with self.assertRaises(ValueError):
                b.check_export_reports(dict(d, **{name: d[name].replace(old, new)}))
        self.assertEqual(b.pm_config_matches(b"config", b"config"), b.q.sha(b"config"))
        for actual, expected in ((b"", b""), (b"a", b"b")):
            with self.assertRaises(ValueError):
                b.pm_config_matches(actual, expected)

    def test_native_return_is_not_link_evidence(self):
        good = "Vitis v2025.2\nLinking C executable fsbl.elf\nM085_VITIS_BASELINE_BUILD_RETURNED\nexit=0\n"
        self.assertTrue(b.baseline_success(good))
        for bad in (good.replace("Linking C executable fsbl.elf\n", ""),
                    good.replace("2025.2", "2024.2"), good + "FAILED: fsbl.elf\n",
                    good + "error: missing source\n", good + "M085_VITIS_BASELINE_BUILD_RETURNED\n"):
            self.assertFalse(b.baseline_success(bad))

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
        nbo1-ddr@7fe00000 { compatible = "shared-dma-pool"; reg = <0 0x7fe00000 0 0x100000>; no-map; phandle = <1>; };
        nbo1-bl31@0 { reg = <0 0 0 0x200000>; no-map; };
    };
    cpus { cpu@1 { status = "disabled"; }; cpu@2 { status = "disabled"; }; cpu@3 { status = "disabled"; }; };
    firmware { zynqmp-firmware { status = "disabled"; }; };
    pwm-fan { compatible = "pwm-fan"; status = "okay"; };
    axi {
        #address-cells = <2>; #size-cells = <2>;
        nbc1@a4000000 { compatible = "thesis,m08-nbc1-static-owner"; reg = <0 0xa4000000 0 0x1000>; memory-region = <1>; status = "disabled"; };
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
            self.assertEqual(nodes[b.linux.OWNER]["status"], b"disabled\0")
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

    def test_optional_accepted_originals(self):
        export = os.environ.get("M08_GUARDED_EXPORT_ARCHIVE")
        linux = os.environ.get("M08_GUARDED_LINUX_ARCHIVE")
        if not export and not linux:
            self.skipTest("owner-local accepted originals required")
        self.assertTrue(export and linux, "both original archive paths required")
        raw, lr = Path(export).read_bytes(), Path(linux).read_bytes()
        d, ld, init, rates = b.verify_export(raw, lr, b.q.current_revision())
        self.assertEqual(rates, (99999001,99999001))
        self.assertEqual({k:b.q.sha(v) for k,v in init.items()}, b.PS_INIT)
        self.assertEqual(b.q.sha(d["nbo1_option_b.bit"]), b.BIT_SHA)
        self.assertEqual(len(ld["linux_Image_padded.bin"]),6356992)
        with tempfile.TemporaryDirectory() as tmp:
            final,memory,reserved = b.final_dt(ld["application_disabled.dtb"],
                Path(tmp)/"candidate.dtb",ld["initramfs.cpio"],rates)
            self.assertEqual(b.parse(final)[0][b.linux.OWNER]["status"],b"disabled\0")
            self.assertIn(b.linux.WINDOW,reserved)
            plan=b.layout(ld["Image"],final,ld["initramfs.cpio"])
            self.assertEqual(plan["image_size"],6356992)
            self.assertEqual(tuple(plan["initrd"]),(0x06200000,0x06200000+3340))
        with self.assertRaises(ValueError):
            b.verify_export(raw[:-1],lr,b.EXPORT_REV)
        with self.assertRaises(ValueError):
            b.verify_export(raw,lr[:-1],b.EXPORT_REV)
        print("M08_OPTION_B_GUARDED_BOOT_INPUTS_ORIGINALS_PASS")


if __name__ == "__main__":
    unittest.main()
