"""Phase 2C exact singleton IPI0 dispatch specialization; no target access."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import tempfile

CAPTURE_SHA = "347aa7bfaf8efadd9743169644bf93cd634c4ad885a42770cb341e66c3e360eb"
MANIFEST_SHA = "0219a83cd63519897b9c32ca8aa86959646f77b7ed6fddf74aaf7c64c1737dc3"
SOURCE = "src/xpfw_interrupts.c"
OLD_SHA = "87fac5ab29a629b4d5210646e710fe590bdc76ce4260a2a3fb46cdf2fb459323"
NEW_SHA = "e263eef7fce766df66a70736e8dc079c2bd4bbde8a572a1cd2676c52b7a07927"
NATIVE_SHA = "b4f837b1a064eb7d6f398d8faef0c883cd2e255eb6f52724bd84fa41fdc1cb42"
ELF_SHA = "c6b37f2fd0fb144dae9cb44e6d6abf0ac64d8f8835da33b93eb19ea5c3ee860b"
ANCHOR = "\t\t/* Loop through the Handler Table and handle the trigger interrupts */"
PATCH = """\t\t/* Exact singleton IPI0: same sampled IRQ, handler, ACK and pulse.
\t\t * Mixed or unknown pending bits retain the original table path. */
\t\tif (l_IrqReg == PMU_IOMODULE_IRQ_PENDING_IPI0_MASK) {
\t\t\tXPfw_Ipi0Handler();
\t\t\tXPfw_Write32(PMU_IOMODULE_IRQ_ACK,
\t\t\t\t\tPMU_IOMODULE_IRQ_PENDING_IPI0_MASK);
\t\t\tXPfw_PulseErrorInt();
\t\t\treturn;
\t\t}

"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def exact(data, digest, name):
    if sha(data) != digest:
        raise ValueError("exact " + name + " mismatch")
    return data


def read_capture(raw):
    exact(raw, CAPTURE_SHA, "source capture")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
        files = {}
        for m in t.getmembers():
            p = PurePosixPath(m.name)
            if (not m.isfile() or p.is_absolute() or ".." in p.parts or
                    p.as_posix() != m.name or m.name in files):
                raise ValueError("unsafe capture member")
            files[m.name] = t.extractfile(m).read()
    ledger = {}
    for row in files["SHA256SUMS"].decode("ascii").splitlines():
        digest, name = row.split("  ", 1)
        if name in ledger:
            raise ValueError("duplicate ledger entry")
        ledger[name] = digest
    if len(files) != 160 or ledger != {n: sha(v) for n, v in files.items() if n != "SHA256SUMS"}:
        raise ValueError("capture ledger")
    manifest = json.loads(exact(files["candidate_app_hashes.json"], MANIFEST_SHA, "manifest"))
    if len(manifest) != 155 or manifest != {n: sha(v) for n, v in files.items() if n.startswith("src/")}:
        raise ValueError("capture source inventory")
    meta = json.loads(files["capture.json"])
    if meta != dict(status="M08_PHASE2C_PMU_SOURCE_CAPTURE_ONLY",
                    native_original_sha256=NATIVE_SHA, pmu_sha256=ELF_SHA,
                    source_files=155, physical_authorized=False,
                    continuous_protection_proved=False):
        raise ValueError("capture metadata")
    return files


def insert_fast_path(source):
    if source.count(ANCHOR) != 1:
        raise ValueError("IRQ anchor")
    return source.replace(ANCHOR, PATCH + ANCHOR, 1)


def specialize(raw):
    old = exact(raw, OLD_SHA, "IRQ source").decode("ascii")
    return exact(insert_fast_path(old).encode("ascii"), NEW_SHA, "IRQ candidate")


def table_and_masks(source, header):
    a = source.index("static struct HandlerTable g_TopLevelInterruptTable[]")
    b = source.index("\nvoid XPfw_InterruptInit", a)
    table = source[a:b]
    entries = re.findall(r"\{(PMU_IOMODULE_IRQ_PENDING_\w+_MASK),\s*&?(\w+)\}", table)
    definitions = dict(re.findall(
        r"#define (PMU_IOMODULE_IRQ_PENDING_\w+_MASK)\s+\(\(u32\)(0X[0-9A-F]+U)\)", header))
    values = [int(definitions[m][:-1], 16) for m, _ in entries]
    if (len(entries) != 22 or len(set(values)) != 22 or
            any(not v or v & (v - 1) for v in values) or
            entries[1] != ("PMU_IOMODULE_IRQ_PENDING_IPI0_MASK", "XPfw_Ipi0Handler") or
            any(v & 0x00800000 for v in values)):
        raise ValueError("IRQ table geometry")
    return table, entries, definitions


def differential(source, candidate, header):
    """Compile actual extracted functions with modeled read/ACK/handler callbacks.

    Exhaust every subset of the 22 known masks, with and without a reserved
    pending bit. This proves callback trace equality for the tested snapshots,
    not asynchronous physical event timing, native compiler or device behavior.
    """
    table, entries, definitions = table_and_masks(source, header)
    def body(s, name):
        a = s.index("void XPfw_InterruptHandler(void)")
        b = s.index("\nvoid XPfw_InterruptDisable", a)
        return s[a:b].replace("XPfw_InterruptHandler", name)
    common = """#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t u32;
#define XST_SUCCESS 0
#define ARRAYSIZE(a) (sizeof(a)/sizeof((a)[0]))
#define PMU_IOMODULE_IRQ_PENDING 1U
#define PMU_IOMODULE_IRQ_ACK 2U
#define PMU_IOMODULE_IRQ_ENABLE 3U
static u32 pending, ready, count, trace[80], before[80];
static void emit(u32 v){assert(count<80);trace[count++]=v;}
static u32 XPfw_Read32(u32 a){emit(0x100+a);return pending;}
static void XPfw_Write32(u32 a,u32 v){emit(a);emit(v);}
static int XPfw_CoreIsReady(void){emit(0x200);return ready?0:1;}
static void XPfw_PulseErrorInt(void){emit(0x300);}
struct HandlerTable {u32 Mask;void (*Handler)(void);};
"""
    common += "\n".join("#define "+m+" "+definitions[m] for m, _ in entries)+"\n"
    common += "\n".join("static void "+h+"(void){emit("+str(0x400+i)+"U);}"
                       for i,h in enumerate(dict.fromkeys(h for _,h in entries)))+"\n"
    main = """int main(void){
u32 subset, v, i, n;
for(subset=0;subset<(1U<<22);subset++){
 v=0;
 for(i=0;i<22;i++)if(subset&(1U<<i))v|=g_TopLevelInterruptTable[i].Mask;
 for(u32 extra=0;extra<2;extra++){
 pending=v|(extra?0x00800000U:0U);ready=1;count=0;old_irq();n=count;
 memcpy(before,trace,n*sizeof(u32));
 count=0;new_irq();assert(n==count && memcmp(before,trace,n*sizeof(u32))==0);
 }
}
ready=0;pending=0xffffffffU;count=0;old_irq();n=count;memcpy(before,trace,n*sizeof(u32));
count=0;new_irq();assert(n==count && memcmp(before,trace,n*sizeof(u32))==0);
puts("M08_IRQ_FAST_DIFFERENTIAL_PASS ready_cases=8388608 not_ready_cases=1");return 0;}
"""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"irq.c"
        path.write_text(common+table+body(source,"old_irq")+body(candidate,"new_irq")+main)
        exe = Path(tmp)/"irq"
        subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-O2",str(path),"-o",str(exe)],
                       check=True, timeout=30)
        run = subprocess.run([str(exe)], check=True, capture_output=True, text=True, timeout=60)
        if run.stdout.strip() != "M08_IRQ_FAST_DIFFERENTIAL_PASS ready_cases=8388608 not_ready_cases=1":
            raise ValueError("IRQ differential marker")
        return run.stdout.strip()


def review(raw):
    files = read_capture(raw)
    candidate = specialize(files[SOURCE])
    marker = differential(files[SOURCE].decode("ascii"), candidate.decode("ascii"),
                          files["src/pmu_iomodule.h"].decode("ascii"))
    return files, candidate, marker


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--capture", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.out.is_symlink() or not args.out.is_dir() or any(args.out.iterdir()):
        p.error("fresh output directory required")
    files, candidate, marker = review(args.capture.read_bytes())
    (args.out/"xpfw_interrupts.c").write_bytes(candidate)
    (args.out/"result.json").write_text(json.dumps(dict(
        status="M08_PHASE2C_IRQ_SOURCE_ONLY", capture_sha256=CAPTURE_SHA,
        original_sha256=OLD_SHA, candidate_sha256=sha(candidate), differential=marker,
        exchanges_per_live=96, native_built=False, physical_authorized=False,
        continuous_protection_proved=False), indent=2)+"\n")
    print(marker)
    print("M08_PHASE2C_IRQ_SOURCE_ONLY")


if __name__ == "__main__":
    main()
