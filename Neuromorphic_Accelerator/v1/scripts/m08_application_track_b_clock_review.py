#!/usr/bin/env python3
"""Read-only clock/constraint audit of exact scaled route receipt; no Vivado."""
import argparse
import json
from pathlib import Path
import re

import m08_application_track_b_native_export as ex

q=ex.route.q
SELF="scripts/m08_application_track_b_clock_review.py"
TEST="tests/test_m08_application_track_b_clock_review.py"
INPUTS=tuple(dict.fromkeys((*ex.INPUTS,SELF,TEST)))
ARCHIVE="original_application_track_b_clock_review.tar.gz"
PASS="M08_TRACK_B_CLOCK_TOPOLOGY_REVIEW_ONLY"
DOMAIN="nps1_application_route_ps_0_pl_clk0"
CLOCK_NET="/ps/pl_clk0 /ps/maxihpm0_fpd_aclk /ps/saxihp0_fpd_aclk /accel/clk /fabric_por/clk /reset_observer/clk"
NETS={
    "/ps_pl_clk0":CLOCK_NET,
    "/accel_M_AXI":"/accel/M_AXI /ps/S_AXI_HP0_FPD",
    "/ps_M_AXI_HPM0_FPD":"/ps/M_AXI_HPM0_FPD /accel/S_AXI",
    "/fabric_por_aresetn":"/fabric_por/aresetn /accel/retention_resetn /reset_observer/retention_resetn",
    "/ps_pl_resetn0":"/ps/pl_resetn0 /reset_observer/ps_resetn",
    "/reset_observer_operational_resetn":"/reset_observer/operational_resetn /accel/operational_ok",
    "/reset_observer_startup_ready":"/reset_observer/startup_ready /accel/startup_ready",
    "/accel_startup_qualify":"/accel/startup_qualify /reset_observer/startup_qualify",
}
INTERFACES={
    "/ps/M_AXI_HPM0_FPD":("Master",40,16,16,256),
    "/accel/S_AXI":("Slave",40,16,16,256),
    "/ps/S_AXI_HP0_FPD":("Slave",49,6,1,16),
    "/accel/M_AXI":("Master",49,6,1,16),
}
REQUIRED_CHECKS=("no_clock","constant_clock","pulse_width_clock","unconstrained_internal_endpoints",
                 "no_input_delay","no_output_delay","multiple_clock","generated_clocks","loops",
                 "partial_input_delay","partial_output_delay","latch_loops")


def require(ok,why):
    if not ok:raise ValueError(why)


def block_properties(text,kind):
    matches=list(re.finditer(r"^(INTERFACE|PIN|NET|VALIDATION_RC=)[^\n]*$",text,re.M))
    result={}
    for i,m in enumerate(matches):
        line=m.group()
        if not line.startswith(kind+" "):continue
        name=line.split()[1]
        require(name not in result,"duplicate "+name)
        stop=matches[i+1].start() if i+1<len(matches) else len(text)
        props={}
        for row in text[m.end():stop].splitlines():
            if "=" in row:
                k,v=row.split("=",1)
                require(k not in props,"duplicate property "+k)
                props[k]=v
        result[name]=props
    return result


def topology(d):
    clocks=d["route_clocks.rpt"].decode("ascii")
    rows=re.findall(r"^(clk_\S+)\s+(\d+\.\d+)\s+\{0\.000 5\.000\}\s+P\s+\{([^}]+)\}\s*$",clocks,re.M)
    require(rows==[("clk_pl_0","10.000","nps1_application_route_i/ps/inst/PS8_i/PLCLK[0]"),
                   ("clk_pl_1","10.000","nps1_application_route_i/ps/inst/PS8_i/PLCLK[1]")],"clock declaration identity")
    # Reject any additional clock table row, even if it uses a different format.
    table=clocks.split("Attributes  Sources",1)
    require(len(table)==2,"clock table absent")
    body=table[1].split("====",1)[0]
    require(len([x for x in body.splitlines() if x.strip()])==2,"unexpected clock table rows")
    interaction=d["clock_interaction.rpt"].decode("ascii")
    rows=re.findall(r"^\s*(clk_\S+)\s+(clk_\S+)\s+rise - rise\s+(\S+)\s+(\S+)\s+(\d+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s*$",interaction,re.M)
    require(rows==[("clk_pl_0","clk_pl_0","0.37","0.00","0","55203","10.00","Clean","Timed")],"clock interaction identity")
    require(len(re.findall(r"^\s*clk_\S+\s+clk_\S+",interaction,re.M))==1,"extra clock interaction")
    text=d["validated_interfaces.txt"].decode("ascii")
    require(text.splitlines().count("VALIDATION_RC=0")==1,"BD validation")
    ports=block_properties(text,"INTERFACE")
    require(set(ports)==set(INTERFACES),"interface set")
    for name,(mode,addr,ident,user,burst) in INTERFACES.items():
        want={"MODE":mode,"CONFIG.ADDR_WIDTH":str(addr),"CONFIG.ID_WIDTH":str(ident),
              "CONFIG.ARUSER_WIDTH":str(user),"CONFIG.AWUSER_WIDTH":str(user),
              "CONFIG.MAX_BURST_LENGTH":str(burst),"CONFIG.DATA_WIDTH":"128",
              "CONFIG.CLK_DOMAIN":DOMAIN,"CONFIG.FREQ_HZ":"99999001","CONFIG.PROTOCOL":"AXI4"}
        require(all(ports[name].get(k)==v for k,v in want.items()),"interface "+name)
    nets={}
    for row in text.splitlines():
        if row.startswith("NET "):
            _,name,*pins=row.split()
            require(name not in nets,"duplicate net "+name)
            nets[name]=pins
    for name,pins in NETS.items():
        require(nets.get(name)==pins.split(),"net "+name)
    require(not any("/ps/pl_clk1" in pins for pins in nets.values()),"unexpected PL1 BD connection")
    pins=block_properties(text,"PIN")
    for name in ("/ps/pl_clk0","/accel/clk"):
        require(pins[name].get("CONFIG.CLK_DOMAIN")==DOMAIN and
                pins[name].get("CONFIG.FREQ_HZ")=="99999001","clock pin "+name)
    require(pins["/accel/clk"].get("CONFIG.ASSOCIATED_BUSIF")=="S_AXI:M_AXI" and
            pins["/accel/clk"].get("CONFIG.ASSOCIATED_RESET")=="retention_resetn","clock metadata")
    for name in ("/accel/retention_resetn","/accel/operational_ok"):
        require(pins[name].get("CONFIG.POLARITY")=="ACTIVE_LOW","reset polarity")
    cdc=d["route_cdc.rpt"].decode("ascii")
    require(cdc.count("\nCDC Report")==1 and not cdc.split("\nCDC Report",1)[1].strip(),"CDC report body differs")
    log=d["vivado_stdout.txt"].decode("ascii",errors="replace")
    require("The report_cdc command only analyzes and reports clock domain crossing paths where clocks have been defined" in log,"CDC scope message absent")
    return dict(declared_clocks=["clk_pl_0","clk_pl_1"],timed_clock_pairs=[["clk_pl_0","clk_pl_0"]],
                timed_endpoints=55203,failing_endpoints=0,axi_width=128,frequency_hz=99999001,
                retention_and_operational_reset_distinct=True,cdc_header_only=True,
                cdc_full_coverage_proven=False)


def timing_coverage(raw):
    text=raw.decode("ascii",errors="replace")
    rows={}
    for name,count in re.findall(r"^\s*\d+\.\s*checking\s+([a-z_]+)\s*\((\d+)\)\s*$",text,re.M|re.I):
        name=name.lower()
        rows.setdefault(name,set()).add(int(count))
    require(all(len(v)==1 for v in rows.values()),"contradictory check_timing counts")
    counts={n:next(iter(v)) for n,v in sorted(rows.items())}
    missing=[n for n in REQUIRED_CHECKS if n not in counts]
    nonzero={n:v for n,v in counts.items() if v}
    # This does not adjudicate intentional exceptions or reset paths.
    return dict(check_timing_counts=counts,missing_categories=missing,nonzero_categories=nonzero,
                zero_reported_check_counts=not missing and not nonzero,
                full_timing_coverage_accepted=False)


def review(raw,linux,rev):
    d,prior=ex.verify_receipts(raw,linux,rev)
    result=topology(d)
    result.update(timing_coverage(d["route_timing.rpt"]))
    result.update(route_sha256=ex.ROUTE_SHA,checkpoint_sha256=ex.DCP_SHA,
                  report_sha256={n:q.sha(d[n]) for n in ("route_clocks.rpt","clock_interaction.rpt",
                  "validated_interfaces.txt","route_cdc.rpt","route_timing.rpt","vivado_stdout.txt")})
    return result,d


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("route","linux","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.is_dir() or any(out.iterdir()) or not out.name.startswith("m08_track_b_clock_review_"):
        p.error("fresh M08 clock review directory required")
    for path,name in ((a.route,ex.route.ARCHIVE),(a.linux,ex.route.l.ARCHIVE)):
        if path.is_symlink() or not path.is_file() or path.resolve().parent.parent!=base or path.name!=name:
            p.error("original M08 archive required: "+name)
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",physical_authorized=False,board_access=False,vivado_run=False,
                reroute=False,boot_authorized=False,arm_authorized=False)
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            v=(q.ROOT/name).read_bytes()
            require(v==q.git_bytes(rev,name),"uncommitted source "+name)
            q.write(receipt,"inputs/"+name,v)
        r,d=review(a.route.read_bytes(),a.linux.read_bytes(),rev)
        for name in r["report_sha256"]:q.write(receipt,name,d[name])
        result.update(r,status=PASS)
    except (Exception,KeyboardInterrupt) as err:
        result["error"]=str(err) or type(err).__name__
    finally:
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


if __name__=="__main__":raise SystemExit(main())
