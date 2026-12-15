"""Read-only capture of the exact optimized PMU application sources.

No Vitis, build, board access, or modification to the retained workspace.
Only the new output directory is written. Capture is evidence for review,
not authorization to omit observations.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_bytes(app, expected):
    """Require the exact manifest and collect immutable bytes for review."""
    if not isinstance(expected, dict) or not expected:
        raise ValueError("empty source manifest")
    root = app / "src"
    if root.is_symlink() or not root.is_dir():
        raise ValueError("source root")
    files = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("source symlink: " + str(path))
        if path.is_file() and (path.suffix in (".c", ".h", ".S", ".ld", ".cmake")
                               or path.name in ("CMakeLists.txt", "Makefile")):
            files[path.relative_to(app).as_posix()] = path.read_bytes()
    if {name: sha(data) for name, data in files.items()} != expected:
        raise ValueError("optimized PMU source manifest mismatch")
    return files


def seal(out, files):
    if out.is_symlink() or not out.is_dir() or any(out.iterdir()):
        raise ValueError("fresh output directory required")
    for name in files:
        p = PurePosixPath(name)
        if p.is_absolute() or ".." in p.parts or p.as_posix() != name or name == "SHA256SUMS":
            raise ValueError("unsafe member")
    ledger = "".join(sha(v) + "  " + n + "\n" for n, v in sorted(files.items())).encode()
    archive = out / "phase2c_pmu_source_capture.tar.gz"
    with tarfile.open(archive, "x:gz") as t:
        for name, data in sorted(dict(files, SHA256SUMS=ledger).items()):
            item = tarfile.TarInfo(name)
            item.size = len(data)
            item.mode = 0o600
            t.addfile(item, io.BytesIO(data))
    (out / "archive.sha256").write_text(sha(archive.read_bytes()) + "  " + archive.name + "\n")
    return archive


def capture(base, out):
    # Use the same exact native admission as the accepted bound-package builder.
    from m08_application_control_phase2_pmu_pack import (
        pmu_original, PMU_ARCHIVE_SHA, PMU_SHA)
    from m08_m085_boot_integration_review import ARCHIVES, find_archive
    from m08_m085_pmu_review import identify_app

    base = base.resolve()
    if (out.is_symlink() or out.resolve().parent != base or
            not out.name.startswith("m08_control_phase2c_source_") or
            not out.is_dir() or any(out.iterdir())):
        raise ValueError("new exclusive output under evidence base required")
    original = find_archive(base, "original_control_phase2_pmu_native.tar.gz", PMU_ARCHIVE_SHA)
    receipt, accepted_elf = pmu_original(original.read_bytes())
    expected = json.loads(receipt["candidate_app_hashes.json"])
    if len(expected) != 155 or "src/pm_config.c" not in expected:
        raise ValueError("expected full application source manifest including pm_config.c")
    workspace = find_archive(base, *ARCHIVES["pmu_base"]).parent / "vitis_workspace"
    core, elf, db = identify_app(workspace)
    app = core.parent.parent
    if elf.read_bytes() != accepted_elf:
        raise ValueError("retained workspace executable drift")
    source = source_bytes(app, expected)
    build = {}
    for name in ("compile_commands.json", "CMakeCache.txt"):
        data = (db.parent / name).read_bytes()
        if data != receipt["build_inputs/" + name]:
            raise ValueError("retained workspace build input drift: " + name)
        build["build_inputs/" + name] = data
    # Second snapshot excludes drift during capture. No claim of an atomic
    # workspace read; the owner must leave the native workspace idle.
    if source != source_bytes(app, expected) or elf.read_bytes() != accepted_elf:
        raise ValueError("workspace changed during capture")
    record = dict(status="M08_PHASE2C_PMU_SOURCE_CAPTURE_ONLY",
                  native_original_sha256=PMU_ARCHIVE_SHA, pmu_sha256=PMU_SHA,
                  source_files=len(source), physical_authorized=False,
                  continuous_protection_proved=False)
    files = dict(source, **build)
    files["candidate_app_hashes.json"] = receipt["candidate_app_hashes.json"]
    files["capture.json"] = (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()
    return seal(out, files)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", type=Path, default=Path.home() / "Thesis_Evidence/M08")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    archive = capture(args.base, args.out)
    print("M08_PHASE2C_PMU_SOURCE_CAPTURE_ONLY", archive)


if __name__ == "__main__":
    main()
