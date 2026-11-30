"""Vitis 2025.2 offline baseline boot-component generation. No board/boot image."""
import os
from pathlib import Path
import vitis

out=Path(os.environ["M085_NATIVE_REVIEW_OUT"]).resolve(strict=True)
xsa=out/"native_review.xsa"
if not xsa.is_file() or (out/"vitis_workspace").exists():
    raise RuntimeError("new XSA and fresh workspace required")
client=vitis.create_client()
try:
    client.set_workspace(path=str(out/"vitis_workspace"))
    platform=client.create_platform_component(
        name="m085_review_platform", hw_design=str(xsa), os="standalone",
        cpu="psu_cortexa53_0", domain_name="standalone_psu_cortexa53_0",
        generate_dtb=False, architecture="64-bit", compiler="gcc")
    platform.build()
    print("M085_VITIS_BASELINE_BUILD_RETURNED")
finally:
    vitis.dispose()
