"""Trace-off receipt gates; synthetic records never constitute native evidence."""
import io
import json
from pathlib import Path
import struct
import sys
import tarfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
import m08_application_track_b_trace_off_review as t


def result():
    return dict(status=t.l.PASS, profile=t.PROFILE, linux_built=True,
                route_prepared=True, **dict.fromkeys(t.FALSE_FLAGS, False))


def archive(files):
    files = dict(files)
    files["SHA256SUMS"] = "".join(t.q.sha(v)+"  "+k+"\n" for k, v in files.items()).encode()
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as ar:
        for name, raw in files.items():
            info = tarfile.TarInfo("receipt/"+name)
            info.size = len(raw)
            ar.addfile(info, io.BytesIO(raw))
    return out.getvalue()


class TraceOffReviewTests(unittest.TestCase):
    def test_profile_and_authority_fail_closed(self):
        row = result()
        t.check_result(row)
        for k in row:
            for v in (None, True, False, 0, 1, "trace_on"):
                if type(v) is type(row[k]) and v == row[k]:
                    continue
                with self.subTest(k=k, v=v), self.assertRaises(ValueError):
                    t.check_result(dict(row, **{k:v}))
        with self.assertRaises(ValueError):
            t.check_result(dict(row, error="failed"))
        for marker in (t.PREFLIGHT, t.REVIEW):
            summary = t.safe_result(marker)
            for key in ("native_route_authorized", "native_acceptance", "physical_authorized", "board_access"):
                self.assertIs(summary[key], False)

    def test_archive_gate_refuses_trace_one_and_programming(self):
        for files in ({"result.json":json.dumps(dict(result(), profile="trace_on")).encode()},
                      {"result.json":json.dumps(result()).encode(), "candidate.bit":b"synthetic"}):
            raw = archive(files)
            with patch.object(t, "verify_source") as source:
                with self.assertRaises(ValueError):
                    t.review_archive(raw, t.q.sha(raw), "0"*40, "unused-")
                source.assert_not_called()
        raw = archive({"result.json":json.dumps(result()).encode()})
        with self.assertRaises(ValueError):
            t.review_archive(raw, "0"*64, "0"*40, "unused-")

    def test_review_composes_all_stages_without_authority(self):
        # Synthetic orchestration test; actual ELF/DT checks are not replaced in production.
        files = {"result.json":json.dumps(result()).encode(), "Image":b"i",
                 "application_disabled.dtb":b"d", "initramfs.cpio":b"r",
                 "bl33.bin":b"b", "route_only.tcl":b"t"}
        raw = archive(files)
        with patch.object(t, "verify_source", return_value=("1"*40, {}, {})) as source, \
             patch.object(t, "verify_logs", return_value={"capture":252}) as logs, \
             patch.object(t, "verify_layout", return_value={}) as layout, \
             patch.object(t, "verify_linked") as linked:
            row = t.review_archive(raw, t.q.sha(raw), "2"*40, "unused-")
            for mock in (source, logs, layout, linked):
                mock.assert_called_once()
            self.assertEqual(row["status"], t.REVIEW)
            self.assertEqual(row["symbol_bytes"]["capture"], 252)
            self.assertFalse(row["native_route_authorized"])
            linked.side_effect = ValueError("replay mismatch")
            with self.assertRaisesRegex(ValueError, "replay mismatch"):
                t.review_archive(raw, t.q.sha(raw), "2"*40, "unused-")

    def test_three_frame_logs_and_symbol_extent(self):
        sizes = dict(app_input_weights=3136000, app_output_weights=40000,
                     app_records=32320, app_pixels=2352, capture=252)
        report = "\n".join(f"{i}: 00000000 {n} OBJECT LOCAL DEFAULT 3 {k}"
                           for i,(k,n) in enumerate(sizes.items()))
        d = {name+".txt":b"fixture\nexit=0\n" for name in t.LOGS}
        d["kernel_build.txt"] = b" CC drivers/misc/nps1_application/m08_application_static_owner.o\n LD vmlinux\nexit=0\n"
        d["owner_disassembly.txt"] = b"__cond_resched\nexit=0\n"
        d["owner_readelf.txt"] = report.encode()+b"\nexit=0\n"
        self.assertEqual(t.verify_logs(d), sizes)
        for k,v in (("kernel_build.txt", b"exit=0\n"), ("owner_disassembly.txt", b"exit=0\n"),
                    ("image_replay.txt", b"fixture\nexit=1\n"),
                    ("owner_readelf.txt", d["owner_readelf.txt"].replace(b"252 OBJECT", b"315204 OBJECT"))):
            with self.subTest(k=k), self.assertRaises(ValueError):
                t.verify_logs(dict(d, **{k:v}))

    def test_layout_uses_actual_extent_not_trace_one_size(self):
        # Synthetic ARM64/DT headers with the DT semantic helper mocked.
        image = bytearray(128)
        image[56:60] = b"ARM\x64"
        struct.pack_into("<QQQ", image, 8, 0, 4096, 10)
        dt = bytearray(40)
        dt[:4] = b"\xd0\x0d\xfe\xed"
        struct.pack_into(">I", dt, 4, 40)
        d = {"Image":bytes(image), "application_disabled.dtb":bytes(dt),
             "init.elf":b"fixture", "initramfs.cpio":b"initrd", "bl33.bin":b"stub"}
        sizes = {"capture":252}
        plan = t.prior.layout(d["Image"], d["application_disabled.dtb"], d["initramfs.cpio"])
        plan["dma_reserved"] = [t.l.n.BASE, t.l.n.BASE+t.l.n.RESERVATION]
        extent = [0x02000000, 0x02001000]
        row = dict(boot_spans=dict(kernel=extent, dt=plan["dt"], initrd=plan["initrd"], bl33=plan["bl33"]))
        d.update({"owner_memory.json":json.dumps(dict(symbol_bytes=sizes, image_bytes=128, image_runtime_extent=extent)).encode(),
                  "boot_layout.json":json.dumps(plan).encode(),
                  "linux_Image_padded.bin":d["Image"]+bytes(4096-128)})
        with patch.object(t.l.old_build, "validate_dt", return_value=([(0,0x80000000)], [(0,0x200000),(t.l.n.BASE,t.l.n.BASE+t.l.n.RESERVATION)])), \
             patch.object(t.l.console, "cpio", return_value=b"initrd"):
            self.assertEqual(t.verify_layout(d, row, sizes), plan)
            with self.assertRaises(ValueError):
                t.verify_layout(dict(d, **{"linux_Image_padded.bin":b"bad"}), row, sizes)
            with self.assertRaises(ValueError):
                t.verify_layout(d, dict(row, boot_spans=dict(row["boot_spans"], kernel=[0,4096])), sizes)


if __name__ == "__main__":
    unittest.main()
