"""Source transform and adversarial checks; actual vendor capture is owner-local."""
import sys
import json
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_control_phase2c_irq as p
import m08_application_control_phase2c_irq_native as n


class Phase2CIrq(unittest.TestCase):
    def test_exact_capture_and_source_refuse_drift(self):
        with self.assertRaisesRegex(ValueError, "source capture"):
            p.read_capture(b"not accepted")
        with self.assertRaisesRegex(ValueError, "IRQ source"):
            p.specialize(b"not accepted")

    def test_unique_anchor_and_no_original_deletion(self):
        old = "before\n"+p.ANCHOR+"\nafter"
        new = p.insert_fast_path(old)
        self.assertEqual(new.replace(p.PATCH, "", 1), old)
        self.assertIn("l_IrqReg == PMU_IOMODULE_IRQ_PENDING_IPI0_MASK", new)
        self.assertNotIn("l_IrqReg &", p.PATCH)
        self.assertEqual(p.PATCH.count("XPfw_Ipi0Handler();"), 1)
        self.assertEqual(p.PATCH.count("XPfw_PulseErrorInt();"), 1)
        for bad in ("none", old+old):
            with self.assertRaisesRegex(ValueError, "anchor"):
                p.insert_fast_path(bad)

    def test_actual_shape_synthetic_table_refuses_duplicate_mask(self):
        names = ["PMU_IOMODULE_IRQ_PENDING_X%d_MASK" % i for i in range(22)]
        names[1] = "PMU_IOMODULE_IRQ_PENDING_IPI0_MASK"
        rows = ["{%s, &%s}" % (n, "XPfw_Ipi0Handler" if i == 1 else "Handler")
                for i,n in enumerate(names)]
        source = "static struct HandlerTable g_TopLevelInterruptTable[] = {\n"+",\n".join(rows)+"\n};\nvoid XPfw_InterruptInit"
        header = "\n".join("#define %s ((u32)0X%XU)" % (n, 1 << i)
                           for i,n in enumerate(names))
        self.assertEqual(len(p.table_and_masks(source, header)[1]), 22)
        with self.assertRaisesRegex(ValueError, "geometry"):
            p.table_and_masks(source, header.replace("0X2U)", "0X1U)"))

    def test_native_log_requires_real_changed_object_and_link(self):
        log = ("Vitis v2025.2\nBuilding C object xpfw_interrupts.c.obj\n"
               "Linking C executable m085_pmu_app.elf\nBuild Finished successfully\n"
               "M085_EXISTING_PATCHED_PMU_BUILD_RETURNED\nexit=0")
        self.assertTrue(n.build_log_ok(log))
        for bad in (log.replace("xpfw_interrupts.c.obj","xpfw_mod_pm.c.obj"),
                    log.replace("Linking C executable","Skipped"),
                    log+"\nexit=1",log.replace("exit=0","FAILED: object\nexit=0")):
            self.assertFalse(n.build_log_ok(bad))

    def test_native_capture_requires_exact_accepted_manifest_and_build_inputs(self):
        manifest = {p.SOURCE:p.OLD_SHA, **{"src/f%d.c"%i:"a"*64 for i in range(154)}}
        capture = {"candidate_app_hashes.json":json.dumps(manifest).encode(),
                   "build_inputs/compile_commands.json":b"db",
                   "build_inputs/CMakeCache.txt":b"cache"}
        self.assertEqual(n.source_admission(capture,dict(capture)),manifest)
        for key in capture:
            with self.assertRaisesRegex(ValueError,"differs"):
                n.source_admission(capture,dict(capture,**{key:b"changed"}))


if __name__ == "__main__":
    unittest.main()
