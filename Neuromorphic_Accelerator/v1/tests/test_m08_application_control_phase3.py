"""Phase 3A source-only tests. No physical producer or atomic-cut claim."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_control_phase3 as p


class Phase3Tests(unittest.TestCase):
    def test_inventory_and_exact_sources(self):
        rows=p.audit_sources()
        self.assertEqual(len(rows),91)
        self.assertEqual(sum(r["kind"]=="pmu_predicate" for r in rows),43)
        self.assertEqual(sum(r["kind"]=="live_action" for r in rows),48)
        self.assertTrue(all(r["retain"] for r in rows))
        self.assertTrue(all(r["pl_visibility"]=="not established" for r in rows if r["kind"]=="pmu_predicate"))
        self.assertEqual({r["name"] for r in rows if r["pl_visibility"]=="not substitutable"},
                         {"pre_pl_barrier","post_pl_barrier"})

    def test_every_omission_differential(self):
        self.assertEqual(p.differential(),dict(baseline_detects=2021,ordered_delivered_denies=2021,
                         ordered_pending_denies=2021,invisible_transient_admits=2021))

    def test_producer_faults_reset_clock_and_delivery(self):
        for source in sorted(p.PRODUCERS):
            for sample in (p.CutSample(1,1,0),p.CutSample(1,1,1),p.CutSample(1,0,1),
                           p.CutSample(2,0,0),p.CutSample(1,0,0,clock_ok=False),
                           p.CutSample(1,0,0,reset_ok=False),p.CutSample(1,0,0,valid=False),
                           p.CutSample(1,-1,0),p.CutSample(1,p.MAX+1,0)):
                w=p.qualified();samples=p.clean_samples();samples[source]=sample
                self.assertFalse(p.next_boundary(w,samples,"dma"))
                first=w.first_fault
                self.assertTrue(first.startswith(source))
                self.assertFalse(p.next_boundary(w,p.clean_samples(),"publish"))
                self.assertEqual(w.first_fault,first)
            w=p.qualified();samples=p.clean_samples();del samples[source]
            self.assertFalse(p.next_boundary(w,samples,"dma"))

    def test_boundary_requirements_and_order(self):
        for key in ("atomic_cut","owner","bounds","token","deadline","protocol","publication"):
            w=p.qualified()
            self.assertFalse(p.next_boundary(w,p.clean_samples(),"dma",**{key:False}))
            self.assertFalse(p.next_boundary(w,p.clean_samples(),"dma"))
        w=p.qualified()
        self.assertFalse(p.next_boundary(w,p.clean_samples(),"result"))
        w=p.qualified()
        for op in p.OPERATIONS:
            self.assertTrue(p.next_boundary(w,p.clean_samples(),op))
        self.assertEqual(w.sequence,5)
        self.assertFalse(w.boundary("dma",1,5,p.clean_samples(),atomic_cut=True,owner=True,
                         bounds=True,token=True,deadline=True,protocol=True,publication=True))

    def test_no_requalification_or_late_event_retroactivity(self):
        w=p.qualified()
        self.assertTrue(p.next_boundary(w,p.clean_samples(),"publish"))
        samples=p.clean_samples();samples["pmu"]=p.CutSample(1,1,0)
        self.assertFalse(p.next_boundary(w,samples,"result"))
        self.assertTrue(w.published) # cannot undo already completed publication
        first=w.first_fault
        self.assertFalse(w.qualify(2,dict.fromkeys(p.prior.FIELDS,True),p.clean_samples(2),
                         atomic_cut=True,owner=True,binding=True,cold=True))
        self.assertEqual(w.first_fault,first)

    def test_initial_admission(self):
        fields=dict.fromkeys(p.prior.FIELDS,True)
        for kwargs in (dict(atomic_cut=False),dict(owner=False),dict(binding=False),dict(cold=False)):
            args=dict(atomic_cut=True,owner=True,binding=True,cold=True);args.update(kwargs)
            w=p.OrderedCutStudy()
            self.assertFalse(w.qualify(1,fields,p.clean_samples(),**args))
        w=p.OrderedCutStudy()
        bad=dict(fields);bad["ams_upper"]=False
        self.assertFalse(w.qualify(1,bad,p.clean_samples(),atomic_cut=True,owner=True,binding=True,cold=True))

if __name__=="__main__":unittest.main()
