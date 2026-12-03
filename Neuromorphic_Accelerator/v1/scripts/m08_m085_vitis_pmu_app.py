"""Explicit native PMU application (not platform QEMU resource). Build only."""
import os
from pathlib import Path
import vitis

out=Path(os.environ["M085_PMU_REVIEW_OUT"]).resolve(strict=True)
xsa=out/"accepted_native_review.xsa"
ws=out/"vitis_workspace"
if not xsa.is_file() or ws.exists():
    raise RuntimeError("verified XSA and fresh workspace required")
client=vitis.create_client()
try:
    client.set_workspace(path=str(ws))
    # Unlike the A53 platform's automatic boot generation, select the
    # actual PMU MicroBlaze processor and explicit vendor application.
    templates=client.get_templates(type="EMBD_APP")
    print("M085_EMBD_APP_TEMPLATES",repr(templates),flush=True)
    platform=client.create_platform_component(
        name="m085_pmu_platform",hw_design=str(xsa),os="standalone",
        cpu="psu_pmu_0",domain_name="m085_pmu_domain",
        generate_dtb=False,compiler="gcc",no_boot_bsp=True)
    domains=platform.list_domains()
    print("M085_PMU_DOMAINS",repr(domains),flush=True)
    if not any(d.get("domain_name")=="m085_pmu_domain" and d.get("processor")=="psu_pmu_0" for d in domains):
        raise RuntimeError("explicit PMU domain not created")
    platform.build()
    xpfm=ws/"m085_pmu_platform/export/m085_pmu_platform/m085_pmu_platform.xpfm"
    if not xpfm.is_file():
        raise RuntimeError("PMU platform did not export expected XPFM")
    app=client.create_app_component(name="m085_pmu_app",platform=str(xpfm),
        domain="m085_pmu_domain",template="zynqmp_pmufw")
    app.build()
    print("M085_EXPLICIT_PMU_APP_BUILD_RETURNED",flush=True)
finally:
    vitis.dispose()
