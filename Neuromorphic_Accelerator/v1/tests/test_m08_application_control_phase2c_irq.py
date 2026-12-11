"""Source transform and adversarial checks; actual vendor capture is owner-local."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_control_phase2c_irq as p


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


if __name__ == "__main__":
    unittest.main()
