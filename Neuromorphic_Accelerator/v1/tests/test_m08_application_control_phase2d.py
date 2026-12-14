"""Phase 2D source transform and ordered polling differential."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_control_phase2d as s


class Phase2D(unittest.TestCase):
    def test_source_delta_only_two_calls(self):
        before=b"generic caller\n"+s.ANCHOR+b"if("+s.CALL+b"){};\nwhile("+s.CALL+b"){};\n"
        with patch.object(s,"ORIGINAL_SHA",s.q.sha(before)):
            after=s.specialize(before)
            self.assertEqual(after.replace(s.HELPER,b"").replace(b"m085_test3_pending_fixed()",s.CALL),before)
            with self.assertRaises(ValueError):s.specialize(before+b"x")
        bad=before.replace(s.CALL,b"x",1)
        with patch.object(s,"ORIGINAL_SHA",s.q.sha(bad)):
            with self.assertRaises(ValueError):s.specialize(bad)

    def test_route_pin_refusal(self):
        with self.assertRaises(ValueError):
            s.route_sources({"upstream/"+s.VENDOR_IPI:b"wrong"})

    def test_ordered_actual_helper(self):
        # Synthetic generic fixture tests the differential harness in CI.
        # The native/source CLI compiles the exact pinned vendor function.
        old=b"""uint32_t ipi_mb_enquire_status(uint32_t local, uint32_t remote)
{
    uint32_t r=0;
    if(mmio_read_32(IPI_REG_BASE(local)+IPI_OBR_OFFSET)&IPI_BIT_MASK(remote))r|=1;
    if(mmio_read_32(IPI_REG_BASE(local)+IPI_ISR_OFFSET)&IPI_BIT_MASK(remote))r|=2;
    return r;
}
"""
        with patch.dict(s.PINS,{s.VENDOR_IPI:s.q.sha(old)}):
            self.assertIn(b"cases=69634 ordered_reads=2",s.differential(old,s.HELPER))
            with self.assertRaises(ValueError):
                s.differential(old,s.HELPER.replace(b"0xff300010U",b"0xff300014U"))

    def test_wrong_physical_original(self):
        with self.assertRaises(ValueError):
            s.physical_receipt(b"not accepted")


if __name__=="__main__":unittest.main()
