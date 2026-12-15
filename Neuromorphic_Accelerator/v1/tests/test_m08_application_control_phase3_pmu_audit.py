"""Phase 3B source-only and archive admission tests."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_control_phase3_pmu_audit as p


class PmuAuditTests(unittest.TestCase):
    def test_wrong_original_refused(self):
        with self.assertRaises(ValueError):
            p.accepted(b"not accepted")

    def test_reconstruct_full_manifest_and_two_deltas(self):
        old={p.PM:b"pm",p.irq.SOURCE:b"irq","src/pm_config.c":b"config"}
        opt=dict(old,**{p.PM:b"optimized"})
        fast=dict(opt,**{p.irq.SOURCE:b"fast"})
        def manifest(d):return {n:p.irq.sha(v) for n,v in d.items()}
        with patch.object(p,"SOURCE_COUNT",3):
            got=p.reconstruct(dict(opt,metadata=b"not source"),old[p.PM],fast[p.irq.SOURCE],
                              manifest(old),manifest(opt),manifest(fast))
            self.assertEqual(got,(old,opt,fast))
            for bad in (dict(opt,**{"src/pm_config.c":b"changed"}),{p.PM:opt[p.PM],p.irq.SOURCE:opt[p.irq.SOURCE]}):
                with self.assertRaises(ValueError):
                    p.reconstruct(bad,old[p.PM],fast[p.irq.SOURCE],manifest(old),manifest(opt),manifest(fast))
            with self.assertRaises(ValueError):
                p.reconstruct(opt,old[p.PM],b"wrong",manifest(old),manifest(opt),manifest(fast))

    def test_mixed_irq_order_and_relevance_not_proved(self):
        entries=[("MASK_%02d"%i,"handler_%02d"%i) for i in range(22)]
        entries[1]=("PMU_IOMODULE_IRQ_PENDING_IPI0_MASK","XPfw_Ipi0Handler")
        defs={n:"0X%08XU"%(1<<i) for i,(n,_) in enumerate(entries)}
        r=p.irq_order(entries,defs)
        self.assertEqual((r["earlier_callbacks"],r["later_callbacks"],len(r["pairs"])),(1,20,21))
        self.assertFalse(r["actual_event_relevance_proved"])
        self.assertFalse(r["new_event_after_snapshot_order_proved"])
        self.assertFalse(r["payload_read_failure_before_observer_covered"])
        bad=dict(defs);bad[entries[2][0]]=defs[entries[0][0]]
        with self.assertRaises(ValueError):p.irq_order(entries,bad)
        with self.assertRaises(ValueError):p.irq_order(entries[::-1],defs)

    def test_lexical_candidates_keep_line_and_groups(self):
        files={"src/z.c":b"// M085EmReady is not a lock\nXPfw_Write32(AMS_CONFIG, 1);\nreset();\n",
               "src/a.h":b"#define PM_CONFIG 0\n","src/Makefile":b"reset"}
        rows=p.lexical_index(files)
        self.assertEqual([(r["path"],r["line"]) for r in rows],
                         [("src/a.h",1),("src/z.c",1),("src/z.c",2),("src/z.c",3)])
        self.assertEqual(rows[2]["groups"],["ams_overtemp","register_write_candidates"])
        self.assertIn("not a lock",rows[1]["text"])

    def test_report_refuses_source_drift_before_archive(self):
        with patch.object(p.phase3,"audit_sources"),patch.object(p,"accepted") as accepted:
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/next(iter(p.PINS));path.parent.mkdir(parents=True)
                path.write_bytes(b"drift")
                with self.assertRaisesRegex(ValueError,"source drift"):
                    p.report(b"bad",Path(tmp))
            accepted.assert_not_called()

if __name__=="__main__":unittest.main()
