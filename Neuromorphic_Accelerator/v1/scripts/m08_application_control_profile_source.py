#!/usr/bin/env python3
"""Generate a distinct, offline EL3/PM-IPI diagnostic source candidate.
No build, loader, PMU change, SMC interface, board access or release authority.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

ROOT=Path(__file__).resolve().parents[1]
PACKAGE_SHA="c8f097e552e6fed499eff1f2af13ed514d423b1c24203af60e85139358729ba2"
SERVICE="plat/xilinx/zynqmp/nps1_application/m08_application_custom_svc.c"
IPI="plat/xilinx/common/pm_service/pm_ipi.c"
HEADER="m08_application_control_profile.h"
PINS={SERVICE:"94621fabe4d869420ce0336da60e16283da3c68ae5233d40df4883c898d96c7a",
      IPI:"810b08e7386b334b9b1acded8bd833d311c9578c8687b9d0c9acb90b8f8f1b9b"}
PASS="M08_CONTROL_PROFILE_SOURCE_CANDIDATE_ONLY"


def sha(b):return hashlib.sha256(b).hexdigest()


def once(s,a,b):
    if s.count(a)!=1:raise ValueError("control diagnostic anchor: "+a)
    return s.replace(a,b,1)


def service(raw):
    s=raw.decode("ascii")
    s=once(s,'#include "m08_application_provider.h"',
           '#include "m08_application_provider.h"\n#include "'+HEADER+'"\nstruct ncp_stats nps_control_stats;')
    s=once(s,'    return m085_test3_exchange_fixed(req,res);',
           '    int rc;\n    ncp_enter(&nps_control_stats,NCP_EXCHANGE,read_cntpct_el0());\n'
           '    rc=m085_test3_exchange_fixed(req,res);\n'
           '    ncp_leave(&nps_control_stats,NCP_EXCHANGE,read_cntpct_el0(),rc!=0);\n    return rc;')
    a='    rc=nps_call(&service,&ops,NULL,&app_binding,1,fid,(unsigned)x1,x2,x3,x4);'
    s=once(s,a,'    if(x1==NPS_LIVE)ncp_enter(&nps_control_stats,NCP_LIVE,read_cntpct_el0());\n'+a+
           '\n    if(x1==NPS_LIVE)ncp_leave(&nps_control_stats,NCP_LIVE,read_cntpct_el0(),rc!=1);')
    return s.encode("ascii")


def transport(raw):
    s=raw.decode("ascii")
    # Explicit relative include avoids changing accepted TF-A include paths.
    s=once(s,'#include "pm_ipi.h"','#include "pm_ipi.h"\n'
           '#include "../../zynqmp/nps1_application/'+HEADER+'"\n'
           'extern struct ncp_stats nps_control_stats;')
    a='    start=read_cntpct_el0();\n    while(ipi_mb_enquire_status(IPI_ID_APU,IPI_ID_PMU0)&IPI_MB_STATUS_SEND_PENDING){'
    s=once(s,a,'    start=read_cntpct_el0();\n'
           '    ncp_enter(&nps_control_stats,NCP_PENDING,start);\n'
           '    while(ipi_mb_enquire_status(IPI_ID_APU,IPI_ID_PMU0)&IPI_MB_STATUS_SEND_PENDING){')
    a='    dsbsy();\n    res[0]=(uint32_t)pm_ipi_buff_read(proc,res+1,6U);'
    s=once(s,a,'    ncp_leave(&nps_control_stats,NCP_PENDING,read_cntpct_el0(),0);\n'+a)
    return s.encode("ascii")


def candidate(archive):
    if sha(archive.read_bytes())!=PACKAGE_SHA:raise ValueError("not accepted profile package")
    with tarfile.open(archive,"r:gz") as t:
        names=t.getnames()
        files={}
        for n,pin in PINS.items():
            name="receipt/effective/"+n
            if names.count(name)!=1:raise ValueError("source member identity")
            m=t.getmember(name)
            if not m.isfile():raise ValueError("source member type")
            raw=t.extractfile(m).read()
            if sha(raw)!=pin:raise ValueError("effective source drift "+n)
            files[n]=raw
    result={SERVICE:service(files[SERVICE]),IPI:transport(files[IPI]),
            str(Path(SERVICE).with_name(HEADER)):(ROOT/"firmware/tfa2025_2"/HEADER).read_bytes()}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    files=candidate(a.archive)
    a.out.mkdir()  # exclusively new source-only directory
    for n,b in files.items():
        dst=a.out/n;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
    manifest={"status":PASS,"accepted_package_sha256":PACKAGE_SHA,
              "source_sha256":{n:sha(b) for n,b in files.items()},
              "native_built":False,"physical_authorized":False,"summary_interface":False}
    (a.out/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(PASS)


if __name__=="__main__":main()
