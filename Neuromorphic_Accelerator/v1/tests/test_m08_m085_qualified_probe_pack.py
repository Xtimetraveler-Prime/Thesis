"""Source-only qualification acceptance, exact payload and real Tcl regressions."""
import io
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
import m08_m085_qualified_probe_pack as pack
import m08_m085_qualified_uart_review as uart
from m08_m085_boot_integration_review import sha
from test_m08_m085_diagnostic_export import transcript, make_bit


def qualified_transcript():
    def read(a, v):
        return ["M085_CSR_READ_BEGIN %08x" % a, "M085_CSR_READ_VALUE %08x %08x" % (a, v)]
    def policy():
        rows = [(a, e) for a, m, e in uart.ps_expected()]
        rows += [(0xffd80048, 0), (0xffca3010, 8), (0xfd030000, 8),
                 (0xfd03000c, 0x100000), (0xfd030020, 1), (0xfd030010, 0),
                 (0xfd030100, 0x7fe), (0xfd030104, 0x7fe),
                 (0xfd030108, 0x03ff0280), (0xfd03010c, 7)]
        rows += [(0xfd03010c+16*i, 0) for i in range(1, 16)]
        return [line for a, v in rows for line in read(a, v)]
    lines = ["M085_STARTUP_QUALIFY BEGIN; ARM disabled"] + policy()
    lines += read(0xa4001010, 0x40) + read(0xa40010f0, 0x4d080000) + read(0xa40010e0, 0x4d090001)
    lines += ["M085_STARTUP_QUALIFY WRITE a40010e0 4d085101"] + read(0xa40010e0, 0x4d090003)
    lines += policy() + ["M085_STARTUP_QUALIFY PASS; ARM disabled"]
    for phase in ("EL3_BOOT", "LINUX_CLAIM"):
        lines += ["M085_CSR_PROBE "+phase+" BEGIN; ARM disabled"] + policy()
        lines += read(0xa4001010, 0x40) + read(0xa40010f0, 0x4d08c000) + policy()
        lines += read(0xa40010e0, 0x4d090003)
        lines += ["M085_CSR_PROBE "+phase+" PASS status=00000040; ARM disabled"]
    return transcript().replace(uart.INIT.encode(), ("\r\n".join("NOTICE:  "+x for x in lines)+"\r\n"+uart.INIT).encode())


def bad_transcripts(log):
    write = b"M085_STARTUP_QUALIFY WRITE a40010e0 4d085101"
    return [
        log.replace(write, b"", 1),
        log.replace(write, write+b"\r\n"+write, 1),
        log.replace(b"4d090001", b"4d090003", 1),
        log.replace(b"4d080000", b"4d086408", 1),
        log.replace(b"4d08c000", b"4d080000", 1),
        log.replace(b"M085_CSR_READ_BEGIN a4001010", b"M085_CSR_READ_BEGIN a40010f0", 1),
        log.replace(b"M085_CSR_PROBE LINUX_CLAIM BEGIN; ARM disabled",
                    b"M085_CSR_PROBE LINUX_CLAIM BEGIN; ARM disabled\r\n"+write, 1),
        log.replace(b"M085_STARTUP_QUALIFY PASS", b"M085_STARTUP_QUALIFY FAILED", 1),
        log.replace(b"M085_CSR_READ_VALUE a40010e0 4d090003", b"M085_CSR_READ_VALUE a40010e0 4d090003 extra", 1),
        log.replace(b"LINUX_CLAIM", b"EL3_BOOT"),
        log+b"\r\nPANIC in EL3\r\n",
        log+b"\r\nUnhandled SError\r\n",
        log+b"\r\nM085_CSR_READ_BEGIN a4001000\r\n",
        log.replace(b"M085_RESEARCH_INIT", b"M085_RESEARCH_INIT\r\nM085_RESEARCH_INIT"),
    ]


class QualifiedTests(unittest.TestCase):
    def test_complete_transcript(self):
        r = uart.review(qualified_transcript())
        self.assertEqual(r["status"], uart.PASS, r)
        self.assertEqual(len(r["observations"]), 10)
        self.assertEqual(len(r["qualifier_writes"]), 1)
        self.assertEqual(r["callback_reads_verified"], 210)
        self.assertFalse(r["arm_enabled"])
        self.assertFalse(r["boot_authorized"])
        self.assertFalse(r["physical_release"])

    def test_transcript_adversarial(self):
        log = qualified_transcript()
        for i, bad in enumerate(bad_transcripts(log) + [
            log.replace(b"M085_CSR_READ_VALUE fd030020 00000001", b"M085_CSR_READ_VALUE fd030020 00000000", 1),
            log.replace(b"M085_CSR_READ_VALUE fd0301fc 00000000", b"M085_CSR_READ_VALUE fd0301fc 00000001", 1),
            log.replace(b"M085_CSR_READ_BEGIN ffd80048", b"M085_CSR_READ_BEGIN ffd80049", 1),
            log.replace(b"M085_CSR_READ_VALUE ff5e0078 01010a00", b"M085_CSR_READ_VALUE ff5e0078 00000000", 1),
            log+b"\x00", transcript(),
        ]):
            with self.subTest(case=i):
                self.assertEqual(uart.review(bad)["status"], "INCOMPLETE_OR_FAILED")

    def test_failed_diagnostic_retained(self):
        log = b"M085_CSR_READ_VALUE a40010f0 4d086408\r\nM085_CSR_READ_VALUE a40010e0 4d090001\r\nPANIC\r\n"
        r = uart.review(log)
        self.assertEqual(r["observations"][0]["diagnostic"]["first_edge_context"], ["reset_loss", "operational_seen"])
        self.assertEqual(r["observations"][1]["gate"], {"signature_valid": True, "ready": True, "committed": False})
        self.assertEqual(r["status"], "INCOMPLETE_OR_FAILED")

    @unittest.skipUnless(shutil.which("tclsh"), "real Tcl interpreter required")
    def test_actual_tcl_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp)/"test.tcl"
            script.write_text((ROOT/pack.GATE).read_text()+
                              "\nset f [open [lindex $argv 0] r]\nset text [read $f]\nclose $f\n"
                              "if {[catch {m085_qualified_accept $text} why]} {puts stderr $why; exit 1}\n"
                              "puts QUALIFIED_TCL_PASS\n")
            for i, log in enumerate([qualified_transcript()]+bad_transcripts(qualified_transcript())):
                path = Path(tmp)/"uart.log"
                path.write_bytes(log)
                proc = subprocess.run(["tclsh", str(script), str(path)], capture_output=True, text=True)
                with self.subTest(case=i):
                    self.assertEqual(proc.returncode, int(i != 0), proc.stderr)
                    if i == 0:
                        self.assertIn("QUALIFIED_TCL_PASS", proc.stdout)

    def test_export_exact_route_count(self):
        s = pack.export_tcl((ROOT/pack.TCL).read_text())
        self.assertIn("{# of fully routed nets} 19626", s)
        self.assertNotIn("19583", s)
        for bad in ("", s):
            with self.assertRaises(ValueError):
                pack.export_tcl(bad)

    def test_payload_exact_ranges_and_mutations(self):
        self.assertEqual(sum(n for a, n, _ in pack.UNCHANGED.values() if a is not None)
                         +sum(row[1] for row in pack.LOADS), 5423868)
        self.assertEqual(pack.LOADS[0][0]+pack.LOADS[0][1], pack.LOADS[1][0])
        self.assertEqual(pack.LOADS[1][0], 0xe000)
        expected = dict(pack.UNCHANGED)
        expected.update({"bl31_load%d.bin" % i: (a, n, h) for i, (a,n,_,_,h) in enumerate(pack.LOADS)})
        payloads = {k: bytes(n) for k, (a,n,h) in expected.items()}
        addresses = {k: a for k, (a,n,h) in expected.items()}
        loads = tuple((a,n,f,fs,sha(bytes(n))) for a,n,f,fs,_ in pack.LOADS)
        unchanged = {k: (a,n,sha(bytes(n))) for k,(a,n,h) in pack.UNCHANGED.items()}
        with patch.object(pack,"LOADS",loads), patch.object(pack,"UNCHANGED",unchanged):
            self.assertEqual(len(pack.payload_rows(payloads,addresses)),8)
            for bad in (dict(addresses, **{"bl31_load1.bin":0xd000}), dict(addresses, **{"bl31_load0.bin":0x2000})):
                with self.assertRaises(ValueError):
                    pack.payload_rows(payloads,bad)
            for bad in (dict(payloads, **{"bl31_load0.bin":b"x"}), dict(payloads, **{"linux.dtb":b"x"*46472}), dict(payloads, extra=b"x")):
                with self.assertRaises(ValueError):
                    pack.payload_rows(bad,addresses)

    def test_exact_elf_reject_stale(self):
        with self.assertRaises(ValueError):
            pack.validated_loads(b"not an ELF")
        self.assertNotEqual(pack.OLD_ELF, pack.ELF_SHA)
        self.assertNotEqual(pack.LOADS[0][0]+pack.OLD_LAYOUT[0][1], pack.LOADS[1][0])

    def test_runner_pinned_and_new_address(self):
        old = {"bl31_load0.bin": b"old", "bl31_load1.bin": b"old1"}
        new = {"bl31_load0.bin": b"new", "bl31_load1.bin": b"new1"}
        addresses = {"bl31_load0.bin": 0x1000, "bl31_load1.bin": 0xd000}
        changed = dict(addresses, **{"bl31_load1.bin":0xe000})
        s = "m085_check_file $bit 7797837 "+pack.OLD_BIT+"\n"
        for k,d in old.items():
            s += "%s %d %s\n%s 0x%08x\n" % (k,len(d),sha(d),k,addresses[k])
        s += "M085_CSR_PROBE [A-Z0-9_]+ FAILED|PANIC in EL3|Unhandled SError\n"
        s += "5419772\n            foreach marker {{M085_CSR_PROBE EL3_BOOT PASS\nproc m085_run {} {\n"
        raw = s.encode()
        gate = (ROOT/pack.GATE).read_text()
        with self.assertRaises(ValueError):
            pack.update_runner(raw,old,addresses,7797837,new,changed,make_bit(),gate)
        with patch.object(pack,"OLD_RUNNER",sha(raw)):
            updated = pack.update_runner(raw,old,addresses,7797837,new,changed,make_bit(),gate).decode()
            self.assertIn("bl31_load1.bin 0x0000e000",updated)
            self.assertNotIn("bl31_load1.bin 0x0000d000",updated)
            self.assertIn("5423868",updated)
            self.assertIn("M085_STARTUP_QUALIFY FAILED",updated)
            self.assertIn("m085_qualified_accept $text",updated)
            self.assertNotIn(pack.OLD_BIT,updated)
            with self.assertRaises(ValueError):
                pack.update_runner(raw,old,addresses,1,new,changed,make_bit(),gate)

    def test_archive_digest_and_full_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            path = base/"archive.tar.gz"
            def create(ledger, extra=False):
                with tarfile.open(path,"w:gz") as ar:
                    rows = {"receipt/a":b"a", "receipt/SHA256SUMS":ledger}
                    if extra:
                        rows["receipt/unlisted"] = b"x"
                    for name,data in rows.items():
                        m = tarfile.TarInfo(name)
                        m.size = len(data)
                        ar.addfile(m,io.BytesIO(data))
            create((sha(b"a")+"  a\n").encode())
            identity = (path.name,sha(path.read_bytes()),path.stat().st_size)
            self.assertEqual(pack.archive(base,identity)[1],{"receipt/a":b"a"})
            create((sha(b"a")+"  a\n").encode(),True)
            with self.assertRaises(ValueError):
                pack.archive(base,identity)
            with self.assertRaises(ValueError):
                pack.archive(base,(path.name,sha(path.read_bytes()),path.stat().st_size))

    def test_native_sources_exact_revision_and_worktree(self):
        names = ("a","b")
        records = {"receipt/owner_revision.txt":pack.OWNER_REV.encode(),
                   "receipt/inputs/a":b"a","receipt/inputs/b":b"b"}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in names:
                (root/name).write_bytes(name.encode())
            with patch.object(pack,"ROOT",root), patch.object(pack,"git_bytes",side_effect=lambda rev,name:name.encode()):
                pack.verify_sources(records,names,"new",2)
                (root/"a").write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    pack.verify_sources(records,names,"new",2)
            with patch.object(pack,"ROOT",root), patch.object(pack,"git_bytes",side_effect=lambda rev,name: b"changed" if rev=="new" else name.encode()):
                with self.assertRaises(ValueError):
                    pack.verify_sources(records,names,"new",2)

    def test_failure_receipt_does_not_authorize(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with patch.object(pack,"snapshot_inputs",side_effect=ValueError("fixture rejected")):
                self.assertEqual(pack.pack(out,out),1)
            r = json.loads((out/"receipt/result.json").read_text())
            self.assertEqual(r["status"],"INCOMPLETE")
            self.assertFalse(r["arm_enabled"])
            self.assertFalse(r["physical_release"])
            self.assertFalse(r["boot_authorized"])
            ar=out/"original_qualified_probe_pack.tar.gz"
            self.assertIn("receipt/result.json",pack.archive(out,(ar.name,sha(ar.read_bytes()),ar.stat().st_size))[1])
