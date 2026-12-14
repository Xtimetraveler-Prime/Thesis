"""Synthetic fixtures for the exact-route read-only review."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_clock_review as c


def fixture():
    clocks="Attributes  Sources\n"
    for i in range(2):
        clocks+=f"clk_pl_{i}  10.000  {{0.000 5.000}} P {{nps1_application_route_i/ps/inst/PS8_i/PLCLK[{i}]}}\n"
    text=""
    for n,(mode,addr,ident,user,burst) in c.INTERFACES.items():
        text+=f"INTERFACE {n}\nMODE={mode}\nCONFIG.ADDR_WIDTH={addr}\nCONFIG.ID_WIDTH={ident}\nCONFIG.ARUSER_WIDTH={user}\nCONFIG.AWUSER_WIDTH={user}\nCONFIG.MAX_BURST_LENGTH={burst}\nCONFIG.DATA_WIDTH=128\nCONFIG.CLK_DOMAIN={c.DOMAIN}\nCONFIG.FREQ_HZ=99999001\nCONFIG.PROTOCOL=AXI4\n"
    for n,pins in c.NETS.items():text+=f"NET {n} {pins}\n"
    text+="VALIDATION_RC=0\n"
    for n in ("/ps/pl_clk0","/accel/clk"):
        text+=f"PIN {n}\nCONFIG.CLK_DOMAIN={c.DOMAIN}\nCONFIG.FREQ_HZ=99999001\n"
    text+="CONFIG.ASSOCIATED_BUSIF=S_AXI:M_AXI\nCONFIG.ASSOCIATED_RESET=retention_resetn\n"
    for n in ("/accel/retention_resetn","/accel/operational_ok"):
        text+=f"PIN {n}\nCONFIG.POLARITY=ACTIVE_LOW\n"
    return {"route_clocks.rpt":(clocks+"====\n").encode(),"validated_interfaces.txt":text.encode(),
            "clock_interaction.rpt":b"clk_pl_0 clk_pl_0 rise - rise 0.37 0.00 0 55203 10.00 Clean Timed\n",
            "route_cdc.rpt":b"\nCDC Report\n",
            "vivado_stdout.txt":b"The report_cdc command only analyzes and reports clock domain crossing paths where clocks have been defined\n"}


class ClockTests(unittest.TestCase):
    def test_topology(self):
        self.assertEqual(c.topology(fixture())["timed_endpoints"],55203)
        self.assertFalse(c.topology(fixture())["cdc_full_coverage_proven"])

    def test_topology_mutations(self):
        for name,old,new in (
            ("route_clocks.rpt",b"10.000",b"11.000"),
            ("clock_interaction.rpt",b"Clean",b"Unsafe"),
            ("validated_interfaces.txt",b"CONFIG.DATA_WIDTH=128",b"CONFIG.DATA_WIDTH=64"),
            ("validated_interfaces.txt",b"/accel/clk /fabric_por/clk",b"/accel/clk /ps/pl_clk1"),
            ("validated_interfaces.txt",b"ASSOCIATED_RESET=retention_resetn",b"ASSOCIATED_RESET=operational_ok"),
            ("route_cdc.rpt",b"CDC Report\n",b"CDC Report\nUnsafe\n")):
            d=fixture();d[name]=d[name].replace(old,new,1)
            with self.subTest(name=name),self.assertRaises(ValueError):c.topology(d)

    def test_timing_coverage(self):
        raw="\n".join(f"{i+1}. checking {n} (0)" for i,n in enumerate(c.REQUIRED_CHECKS)).encode()
        self.assertTrue(c.timing_coverage(raw)["zero_reported_check_counts"])
        self.assertFalse(c.timing_coverage(raw)["full_timing_coverage_accepted"])
        bad=raw.replace(b"no_clock (0)",b"no_clock (1)")
        self.assertEqual(c.timing_coverage(bad)["nonzero_categories"],{"no_clock":1})
        self.assertFalse(c.timing_coverage(b"")["zero_reported_check_counts"])
        with self.assertRaises(ValueError):c.timing_coverage(raw+b"\n1. checking no_clock (2)\n")

    def test_wrong_archive(self):
        with patch.object(c.ex,"records") as records:
            with self.assertRaises(ValueError):c.review(b"bad",b"bad","bad")
            records.assert_not_called()


if __name__=="__main__":unittest.main()
