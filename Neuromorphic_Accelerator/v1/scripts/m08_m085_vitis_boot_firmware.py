"""Native incremental firmware build inside Vitis environment; no board use."""
import os
from pathlib import Path
import subprocess
import vitis

build = Path(os.environ["M085_FSBL_BUILD"]).resolve(strict=True)
cache = (build/"CMakeCache.txt").read_text()
ninja = [l.split("=", 1)[1] for l in cache.splitlines()
         if l.startswith("CMAKE_MAKE_PROGRAM:FILEPATH=")]
if len(ninja) != 1 or not Path(ninja[0]).is_absolute() or not os.access(ninja[0], os.X_OK):
    raise RuntimeError("exact generated Ninja executable unavailable")
subprocess.run([ninja[0], "-C", str(build), "-j2", "-v", "fsbl.elf"], check=True)
print("M085_FSBL_CHANGED_BUILD_RETURNED", flush=True)
workspace = Path(os.environ["M085_PMU_EXISTING_WORKSPACE"]).resolve(strict=True)
client = vitis.create_client()
try:
    client.set_workspace(path=str(workspace))
    app = client.get_component(name="m085_pmu_app")
    app.build()
    print("M085_PMU_CHANGED_BUILD_RETURNED", flush=True)
finally:
    vitis.dispose()
