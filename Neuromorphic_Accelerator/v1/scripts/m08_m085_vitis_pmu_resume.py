"""Rebuild the existing, previously verified PMU application in Vitis."""
import os
from pathlib import Path
import vitis

workspace=Path(os.environ["M085_PMU_EXISTING_WORKSPACE"]).resolve(strict=True)
if not (workspace/"m085_pmu_app/src/pm_core.c").is_file():
    raise RuntimeError("existing explicit PMU application required")
client=vitis.create_client()
try:
    client.set_workspace(path=str(workspace))
    app=client.get_component(name="m085_pmu_app")
    app.build()
    print("M085_EXISTING_PATCHED_PMU_BUILD_RETURNED",flush=True)
finally:
    vitis.dispose()
