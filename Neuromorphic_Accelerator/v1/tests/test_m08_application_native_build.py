"""Test offline native build helpers without claiming a vendor build."""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import m08_application_build_linux as build
import m08_application_stage_native as stage


class NativeBuildHelpers(unittest.TestCase):
    def test_dispatch(self):
        raw = (
            "#include <custom_svc.h>\n"
            "if (is_pm_fid(smc_fid)) {\n"
            "if (is_ipi_fid(smc_fid)) {\n"
            "return ipi_smc_handler(smc_fid, x1, x2, x3, x4, cookie, handle,\n"
            "\t\t\t\t      flags);\n"
            "\tcase SOC_SIP_SVC_CUSTOM:\n\tcase SOC_SIP_SVC64_CUSTOM:\n"
        ).encode("ascii")
        patched = stage.app_sip(raw)
        self.assertIn(b"0xc2002001U", patched)
        self.assertNotIn(b"case SOC_SIP_SVC_CUSTOM:", patched)
        self.assertIn(b"m085_sip_pm_allowed", patched)
        with self.assertRaises(ValueError):
            stage.app_sip(raw.replace(b"SOC_SIP_SVC64_CUSTOM", b"unexpected"))
        print("M08_APPLICATION_NATIVE_DISPATCH_PASS")

    def test_disabled_merged_dt(self):
        for tool in ("dtc", "fdtoverlay", "fdtput"):
            self.assertIsNotNone(shutil.which(tool), tool + " required")
        dts = """/dts-v1/;
/ {
  #address-cells = <2>; #size-cells = <2>;
  compatible = "xlnx,zynqmp-sk-kv260-rev2";
  memory@0 { device_type = "memory"; reg = <0 0 0 0x80000000>; };
  reserved-memory { #address-cells = <2>; #size-cells = <2>; ranges; };
  axi { #address-cells = <2>; #size-cells = <2>; ranges; };
  cpus {
    #address-cells = <1>; #size-cells = <0>;
    cpu@1 { reg = <1>; };
    cpu@2 { reg = <2>; };
    cpu@3 { reg = <3>; };
  };
  firmware { zynqmp-firmware { status = "okay"; }; };
};
"""
        with tempfile.TemporaryDirectory() as tmp:
            t = pathlib.Path(tmp)
            (t / "base.dts").write_text(dts)
            def run(*args):
                subprocess.run(args, check=True, capture_output=True)
            run("dtc", "-@", "-I", "dts", "-O", "dtb", "-o", str(t/"base.dtb"), str(t/"base.dts"))
            run("dtc", "-@", "-I", "dts", "-O", "dtb", "-o", str(t/"app.dtbo"), str(ROOT/"kernel/m08_application_review.dtso"))
            run("fdtoverlay", "-i", str(t/"base.dtb"), "-o", str(t/"merged.dtb"), str(t/"app.dtbo"))
            build.validate_dt((t/"merged.dtb").read_bytes())
            run("fdtput", "-c", str(t/"merged.dtb"), "/reserved-memory/other@7fe01000")
            run("fdtput", "-t", "x", str(t/"merged.dtb"), "/reserved-memory/other@7fe01000", "reg", "0", "7fe01000", "0", "1000")
            with self.assertRaises((ValueError, RuntimeError)):
                build.validate_dt((t/"merged.dtb").read_bytes())
        print("M08_APPLICATION_NATIVE_MERGED_DT_PASS")


if __name__ == "__main__":
    unittest.main()
