"""Exact scaled protected FSBL guards; no Vitis/board."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import m08_option_b_track_b_protected_fsbl as f


class ProtectedFsblTests(unittest.TestCase):
    def test_original_pin(self):
        with patch.object(f.q, "records") as records:
            with self.assertRaisesRegex(ValueError, "exact scaled boot-input receipt"):
                f.recover(b"wrong archive", f.BASE_REV)
            records.assert_not_called()

    def test_exact_baseline_scope(self):
        r = dict(status=f.b.PASS, baseline_fsbl_built=True, baseline_fsbl_linked=True,
                 dt_candidate_created=True, pmu_config_compatible=True, export_recovered=True,
                 physical_release=False, boot_authorized=False, arm_authorized=False,
                 board_access=False, protected_firmware_built=False, pmu_rebuilt=False,
                 physical_authorized=False, owner_enabled=False, dt_enabled=False, bl31_built=False,
                 vivado_run=False, linux_rebuilt=False, dt_sha256=f.DT_SHA,
                 baseline_fsbl_sha256=f.ELF_SHA, pm_config_sha256=f.CONFIG_SHA,
                 pm_config_address=f.BASE_CONFIG_ADDRESS, pmu_sha256=f.prior.PMU_SHA)
        f.check_result(r)
        for k, v in r.items():
            with self.subTest(k=k), self.assertRaises(ValueError):
                f.check_result(dict(r, **{k: not v}))
        with self.assertRaises(ValueError):
            f.check_result(dict(r, error="incomplete"))

    def test_workload(self):
        d = {"workload.json": json.dumps(f.b.WORKLOAD).encode(),
             "m08_option_b_workload.h": b"synthetic"}
        with patch.object(f.q, "exact", return_value=b"synthetic") as check:
            self.assertEqual(f.verify_workload(d), f.b.WORKLOAD)
            check.assert_called_once_with(b"synthetic", f.b.WORKLOAD["header_sha256"],
                                          "scaled workload header", 4071175)
            for k, v in (("hidden", 32), ("trace", 0), ("frames", 1024), ("physical_authorized", True)):
                with self.subTest(k=k), self.assertRaises(ValueError):
                    f.verify_workload(dict(d, **{"workload.json":
                        json.dumps(dict(f.b.WORKLOAD, **{k:v})).encode()}))

    def test_native_boundary(self):
        source = (f.q.ROOT / f.SELF).read_text()
        for forbidden in ('"vivado",', "open_hw", "program_hw", "write_bitstream", "route_design"):
            self.assertNotIn(forbidden, source)
        for required in ("b.verify_export(", "a.verify_init(", "a.check_workspace(",
                         "a.patch_sources(", "prior.accepted_pmu(", "b.a.final_dt(",
                         "native.build_success(", "linked != words", "ATFHandoffParams",
                         'q.write(receipt, "accepted_original_boot_inputs.tar.gz", raw)'):
            self.assertIn(required, source)
        self.assertLess(source.index("a.check_workspace("), source.index('result["workspace_modified"] = True'))
        self.assertLess(source.index("a.patch_sources("), source.index('result["workspace_modified"] = True'))


if __name__ == "__main__":
    unittest.main()
