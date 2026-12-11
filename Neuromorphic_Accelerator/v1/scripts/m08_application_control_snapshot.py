#!/usr/bin/env python3
"""Exact accepted-kernel, post-service EL3 diagnostic source and UART reviewer.
No new SMC opcode, no Linux change, no relaxed protection, no target access.
"""
import argparse
import io
import json
from pathlib import Path
import re
import tarfile

import m08_application_control_profile_source as source

ROOT=source.ROOT
HEADER="m08_application_control_snapshot.h"
SERVICE_LIVES=109*1024
TOTAL_LIVES=SERVICE_LIVES+2
EXCHANGES=96
OWNER_SHA="66be98a16823cbc326e976ab0b3e0d4574677f8eabdf05ba20c481b2dc9fb827"
NATIVE_SHA="ba0706f9859c37d9cfe144d9ac960ceaaf4004889ffb4f54aaf63781bc7e23cf"
NATIVE="receipt/accepted_original_track_a_profile_native.tar.gz"
OWNER="receipt/effective/drivers/misc/nps1_application/m08_application_static_owner.c"
PASS="M08_CONTROL_SNAPSHOT_SOURCE_CANDIDATE_ONLY"

# Only fixed scalars. No user-supplied address, buffer, format or selector.
REPORT=r'''static struct ncs_session control_snapshot;
static void control_report(const struct ncs_session *s)
{
    unsigned w,k;
    const char *const names[NCS_WINDOWS]={"first","service","tail"};
    NOTICE("NPS1_CONTROL_PROFILE v=1 freq=%u lives=%u seq=%u\n",
           s->frequency,s->ordinal,lifetime.sequence);
    for(w=0;w<NCS_WINDOWS;w++){
        uint32_t v[2*NCP_SCOPES];
        for(k=0;k<NCP_SCOPES;k++){
            v[2*k]=(uint32_t)(s->ticks[w][k]>>32);
            v[2*k+1]=(uint32_t)s->ticks[w][k];
        }
        NOTICE("NPS1_CONTROL_TICKS %s %x %x %x %x %x %x\n",names[w],
               v[0],v[1],v[2],v[3],v[4],v[5]);
    }
}
'''

def service(raw):
    s=raw.decode("ascii")
    s=source.once(s,'#include "'+source.HEADER+'"',
        '#include "'+source.HEADER+'"\n#include "'+HEADER+'"')
    s=source.once(s,'static struct m085_t3_client lifetime;',
        'static struct m085_t3_client lifetime;\n'+REPORT)
    a='    if(x1==NPS_LIVE)ncp_leave(&nps_control_stats,NCP_LIVE,read_cntpct_el0(),rc!=1);'
    s=source.once(s,a,a+'''
    if(x1==NPS_LIVE){
        uint32_t freq=ncs_boundary(control_snapshot.ordinal+1U)?
            (uint32_t)read_cntfrq_el0():0U;
        int diagnostic=ncs_after(&control_snapshot,&nps_control_stats,freq,rc);
        if(diagnostic==1)control_report(&control_snapshot);
        else if(diagnostic<0)NOTICE("NPS1_CONTROL_PROFILE_INVALID\\n");
    }''')
    return s.encode("ascii")


def member(t,n):
    if t.getnames().count(n)!=1 or not t.getmember(n).isfile():
        raise ValueError("snapshot source member "+n)
    return t.extractfile(n).read()


def candidate(archive):
    files=source.candidate(archive)
    with tarfile.open(archive,"r:gz") as t:
        native=member(t,NATIVE)
    if source.sha(native)!=NATIVE_SHA:raise ValueError("native identity")
    with tarfile.open(fileobj=io.BytesIO(native),mode="r:gz") as t:
        owner=member(t,OWNER)
    if source.sha(owner)!=OWNER_SHA:raise ValueError("static owner identity")
    # The exact owner bytes are pinned, not a general ABI promise.
    files[source.SERVICE]=service(files[source.SERVICE])
    files[str(Path(source.SERVICE).with_name(HEADER))]=(ROOT/"firmware/tfa2025_2"/HEADER).read_bytes()
    return files


def review_uart(raw,host_smc_ns):
    """Parse only the one exact post-service diagnostic record.
    Call only after the original capture, numerical and host-clock review.
    The sequence delta includes first/tail LIVE, not CLAIM/ARM. No inference
    validity is inferred merely from a diagnostic record.
    """
    if not isinstance(host_smc_ns,int) or host_smc_ns<=0 or len(raw)>524288:
        raise ValueError("snapshot host envelope")
    lines=raw.decode("ascii").replace("\r","").splitlines()
    hits=[i for i,l in enumerate(lines) if "NPS1_CONTROL_" in l]
    if len(hits)!=4 or hits!=list(range(hits[0],hits[0]+4)):
        raise ValueError("snapshot count/order/invalid marker")
    i=hits[0]
    head=re.fullmatch(r"NOTICE: +NPS1_CONTROL_PROFILE v=1 freq=([0-9]{1,9}) lives=([0-9]{1,6}) seq=([0-9]{1,10})",lines[i])
    if not head:raise ValueError("snapshot header")
    freq,lives,seq=map(int,head.groups())
    arms=[(j,int(m[1])) for j,l in enumerate(lines)
          if (m:=re.fullmatch(r"NOTICE: +NPS1 op=3 rc=0 state=3 seq=([0-9]+)",l))]
    terminal=[j for j,l in enumerate(lines) if "M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1" in l]
    begin=[j for j,l in enumerate(lines) if l=="M08_APPLICATION_CAPTURE_BEGIN"]
    end=[j for j,l in enumerate(lines) if l=="M08_APPLICATION_CAPTURE_END"]
    if (len(arms)!=1 or len(terminal)!=1 or len(begin)!=1 or len(end)!=1 or
        not arms[0][0]<i<i+3<terminal[0]<begin[0]<end[0] or
        not 297<=arms[0][1]<=549 or (arms[0][1]-297)%4 or
        lives!=TOTAL_LIVES or seq!=arms[0][1]+TOTAL_LIVES*EXCHANGES or
        not 1000000<=freq<=500000000):
        raise ValueError("snapshot boundary/sequence")
    timer=[m[1] for l in lines if (m:=re.fullmatch(r"arch_timer: cp15 timer\(s\) running at ([0-9]+\.[0-9]{2})MHz \(phys\)\.",l))]
    if len(timer)!=1 or timer[0]!="%d.%02d"%(freq//1000000,(freq//10000)%100):
        raise ValueError("snapshot frequency disagrees with Linux physical timer")
    groups={}
    for j,(name,calls) in enumerate((("first",1),("service",SERVICE_LIVES),("tail",1)),1):
        m=re.fullmatch(r"NOTICE: +NPS1_CONTROL_TICKS "+name+r"((?: [0-9a-f]{1,8}){6})",lines[i+j])
        if not m:raise ValueError("snapshot tick record "+name)
        words=[int(v,16) for v in m[1].split()]
        live,exchange,pending=[(words[k]<<32)|words[k+1] for k in (0,2,4)]
        if not 0<pending<=exchange<=live:raise ValueError("snapshot nesting "+name)
        groups[name]={"lives":calls,"exchanges":calls*EXCHANGES,
            "inclusive_ticks":{"live":live,"exchange":exchange,"pending":pending},
            "exclusive_ticks":{"provider_other":live-exchange,
                "transport_other":exchange-pending,"pending":pending}}
    total=groups["service"]["inclusive_ticks"]["live"]
    # Linux raw conversion/rounding may differ slightly. Require the two
    # scopes to be compatible, never turn a negative residual into zero.
    live_ns=total*1000000000/freq
    if live_ns>host_smc_ns:
        raise ValueError("EL3 inclusive exceeds Linux outer SMC interval")
    parts={k:v*1000000000/freq for k,v in groups["service"]["exclusive_ticks"].items()}
    parts["linux_outer_minus_provider"]=host_smc_ns-live_ns
    return {"frequency_hz":freq,"arm_sequence":arms[0][1],"final_sequence":seq,
        "windows":groups,"host_smc_ns":host_smc_ns,"service_exclusive_ns":parts,
        "service_exclusive_fraction":{k:v/host_smc_ns for k,v in parts.items()},
        "pending_includes_remote_service_and_polling":True,
        "profiler_overhead_measured":False,"physical_acceptance":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    files=candidate(a.archive)
    a.out.mkdir()
    for n,b in files.items():
        dst=a.out/n;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
    (a.out/"manifest.json").write_text(json.dumps({"status":PASS,
        "source_sha256":{n:source.sha(v) for n,v in files.items()},
        "native_built":False,"physical_authorized":False,"new_smc_opcode":False,
        "owner_sha256":OWNER_SHA,"service_lives":SERVICE_LIVES,
        "total_lives":TOTAL_LIVES},indent=2,sort_keys=True)+"\n")
    print(PASS)


if __name__=="__main__":main()
