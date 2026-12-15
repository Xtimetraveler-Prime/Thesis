"""Offline scheduled recovery native package regression."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_population_recovery_native as n


class RecoveryNativeTests(unittest.TestCase):
    def test_exact_archive_refusal(self):
        with patch.object(n.q,"records") as records:
            with self.assertRaisesRegex(ValueError,"accepted recovery Linux original"):
                n.linux_records(b"bad","rev",{}, {})
            records.assert_not_called()

    def test_timing_and_yield_relocations(self):
        good="  2408: R_AARCH64_CALL26\tktime_get_raw\n  27e8: R_AARCH64_CALL26\tktime_get_raw\n  2878: R_AARCH64_CALL26\t__cond_resched\n"
        n.check_calls(good)
        for bad in (good.replace("2878","2000"),good.replace("__cond_resched","other"),
                    good+good,good.replace("27e8","2408")):
            with self.assertRaises(ValueError):n.check_calls(bad)

    def test_only_image_and_rx_may_change(self):
        sizes={"bl31_load0.bin":57344,"bl31_load1.bin":126976,"bl33_load0.bin":152,
               "linux_Image.bin":6160384,"linux.dtb":46312,"initramfs.cpio":3332}
        old={name:bytes(sizes.get(name,4)) for name in n.pack.NAMES}
        rows=[]
        for name,data in old.items():
            row={"name":name,"bytes":len(data),"sha256":n.q.sha(data)}
            if n.pack.ADDR[name] is not None:row["address"]=n.pack.ADDR[name]
            rows.append(row)
        runner=("# M08.5 distinct NPS1 Track A full1024 compact timed candidate, XSDB 2025.2.\n"+n.previous.gate()+
            "\n".join("%s %d %s"%(r["name"],r["bytes"],r["sha256"]) for r in rows)+
            "\nmwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n    nps1_wait $uart\n").encode()
        values=dict(old,**{"linux_Image.bin":b"x"*6160384,"bl31_load0.bin":b"y"*57344})
        with patch.object(n.prior,"RUNNER_SHA",n.q.sha(runner)):
            result,manifest=n.derive({n.q.RUNNER:runner},{"payloads":rows},values)
            self.assertIn(n.recovery.recovery_gate().encode(),result)
            self.assertEqual(sum(r["bytes"] for r in manifest if "address" in r),6394500)
            self.assertEqual(result.count(b"mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"),1)
            self.assertEqual({r["name"] for r,s in zip(manifest,rows) if r!=s},{"linux_Image.bin","bl31_load0.bin"})
            for bad in (dict(values,**{"linux.dtb":b"z"*46312}),
                        dict(values,**{"linux_Image.bin":bytes(6160380)}),
                        dict(values,**{"bl31_load1.bin":b"z"*126976})):
                with self.assertRaises(ValueError):n.derive({n.q.RUNNER:runner},{"payloads":rows},bad)


if __name__=="__main__":unittest.main()
