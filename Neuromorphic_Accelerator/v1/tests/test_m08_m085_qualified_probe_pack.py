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
        log+b"\r\nM085_CSR_WRITE a4001000 00000001\r\n",
        log.replace(b"M085_CSR_READ_VALUE fd030020 00000001", b"M085_CSR_READ_VALUE fd030020 00000000", 1),
        log.replace(b"M085_CSR_READ_VALUE fd0301fc 00000000", b"M085_CSR_READ_VALUE fd0301fc 00000001", 1),
        log.replace(b"M085_CSR_READ_BEGIN ffd80048", b"M085_CSR_READ_BEGIN ffd80049", 1),
        log.replace(b"M085_CSR_READ_VALUE ff5e0078 01010a00", b"M085_CSR_READ_VALUE ff5e0078 00000000", 1),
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
        for i, bad in enumerate(bad_transcripts(log) + [log+b"\x00", transcript()]):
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

    def test_actual_elf_headers_memory_and_zero_fill(self):
        elf = bytearray(633496)
        elf[:6] = b"\x7fELF\x02\x01"
        struct.pack_into("<HHI", elf, 16, 2, 183, 1)
        struct.pack_into("<QQ", elf, 24, 0x1000, 64)
        struct.pack_into("<HH", elf, 54, 56, 2)
        fixture_loads = []
        for i, (a,n,f,fs,_) in enumerate(pack.LOADS):
            struct.pack_into("<II6Q", elf, 64+56*i, 1,f,a,a,a,fs,n,0x1000)
            elf[a:a+fs] = bytes([i+1])*fs
            data = bytes(elf[a:a+fs])+bytes(n-fs)
            fixture_loads.append((a,n,f,fs,sha(data)))
        with patch.object(pack, "ELF_SHA", sha(elf)), patch.object(pack, "LOADS", tuple(fixture_loads)):
            segments = pack.validated_loads(bytes(elf))
            self.assertEqual([(a,len(d),f) for a,d,f in segments], [(0x1000,53248,5),(0xe000,77824,6)])
            self.assertEqual(segments[1][1][13595:], bytes(77824-13595))
        # Even under a fixture-specific whole-ELF digest, wrong layout or
        # changed payload bytes may not pass the independent LOAD contract.
        for offset, form, value in ((64+56+24,"<Q",0xd000), (64+56+40,"<Q",65536),
                                    (64+56+4,"<I",7), (64+56+32,"<Q",13596),
                                    (0x1000,"<B",0xff)):
            bad = bytearray(elf)
            struct.pack_into(form,bad,offset,value)
            with patch.object(pack,"ELF_SHA",sha(bad)), patch.object(pack,"LOADS",tuple(fixture_loads)):
                with self.assertRaises(ValueError):
                    pack.validated_loads(bytes(bad))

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

    def test_archive_unsafe_members_even_with_matching_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            ar = base/"archive.tar.gz"
            for member, kind in (("receipt/../escape",tarfile.REGTYPE),
                                 ("/receipt/absolute",tarfile.REGTYPE),
                                 ("receipt/a",tarfile.SYMTYPE),
                                 ("receipt/a",tarfile.LNKTYPE),
                                 ("receipt/a",tarfile.REGTYPE)):
                with self.subTest(member=member,kind=kind):
                    with tarfile.open(ar,"w:gz") as out:
                        m=tarfile.TarInfo("receipt/a")
                        m.size=1
                        out.addfile(m,io.BytesIO(b"a"))
                        m=tarfile.TarInfo(member)
                        m.type=kind
                        if kind==tarfile.REGTYPE:
                            m.size=1
                            out.addfile(m,io.BytesIO(b"x"))
                        else:
                            m.linkname="receipt/a"
                            out.addfile(m)
                        data=(sha(b"a")+"  a\n").encode()
                        m=tarfile.TarInfo("receipt/SHA256SUMS")
                        m.size=len(data)
                        out.addfile(m,io.BytesIO(data))
                    with self.assertRaises(ValueError):
                        pack.archive(base,(ar.name,sha(ar.read_bytes()),ar.stat().st_size))

    def test_pack_orchestration_and_postexport_failure_receipts(self):
        # Native artifact I/O seams are synthetic. Actual orchestration,
        # exact substitutions, payload validation, manifest and tar ledger run.
        old = {name: bytes(n) for name,(a,n,h) in pack.UNCHANGED.items()}
        old.update({"bl31_load0.bin":b"a"*49152,"bl31_load1.bin":b"b"*77824})
        old_addr = {name:a for name,(a,n,h) in pack.UNCHANGED.items()}
        old_addr.update({"bl31_load0.bin":0x1000,"bl31_load1.bin":0xd000})
        unchanged={name:(a,n,sha(old[name])) for name,(a,n,_) in pack.UNCHANGED.items()}
        segments = [(0x1000,b"c"*53248,5),(0xe000,b"d"*13595+bytes(77824-13595),6)]
        loads = tuple((a,len(data),f,pack.LOADS[i][3],sha(data)) for i,(a,data,f) in enumerate(segments))
        source = "m085_check_file $bit 7797837 "+pack.OLD_BIT+"\n"
        for name in ("bl31_load0.bin","bl31_load1.bin"):
            data=old[name]
            source += "%s %d %s\n%s 0x%08x\n"%(name,len(data),sha(data),name,old_addr[name])
        source += "M085_CSR_PROBE [A-Z0-9_]+ FAILED|PANIC in EL3|Unhandled SError\n"
        source += "5419772\n            foreach marker {{M085_CSR_PROBE EL3_BOOT PASS\nproc m085_run {} {\n"
        raw=source.encode()
        prior={"receipt/"+pack.RUNNER:raw,"receipt/manifest.json":b"fixture prior manifest"}
        bit=make_bit()
        def snapshot(receipt,inputs):
            pack.write(receipt,"inputs/"+pack.GATE,(ROOT/pack.GATE).read_bytes())
            return "fixture-rev"
        def export(out,receipt,dcp):
            pack.write(receipt,pack.BIT,bit)
            pack.write(receipt,"vivado_stdout.txt",b"synthetic export seam\n")
            return bit
        update=pack.update_runner
        for fail in (False,True):
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as tmp:
                base=Path(tmp)
                out=base/"out"
                out.mkdir()
                def patch_runner(*args):
                    if fail and args[-2]==bit:
                        raise ValueError("synthetic postexport failure")
                    return update(*args)
                with patch.object(pack,"snapshot_inputs",side_effect=snapshot), \
                     patch.object(pack,"route_checkpoint",return_value=base/"dcp"), \
                     patch.object(pack,"archive",return_value=(base/"prior",prior)), \
                     patch.object(pack,"prior_payloads",return_value=(old,old_addr,7797837)), \
                     patch.object(pack,"new_bl31",return_value=(b"fixture ELF",segments)), \
                     patch.object(pack,"export_bit",side_effect=export), \
                     patch.object(pack,"OLD_RUNNER",sha(raw)), patch.object(pack,"LOADS",loads), \
                     patch.object(pack,"UNCHANGED",unchanged), patch.object(pack,"update_runner",side_effect=patch_runner):
                    self.assertEqual(pack.pack(base,out),int(fail))
                ar=out/"original_qualified_probe_pack.tar.gz"
                _, records=pack.archive(out,(ar.name,sha(ar.read_bytes()),ar.stat().st_size))
                result=json.loads(records["receipt/result.json"])
                self.assertEqual(result["status"],"INCOMPLETE" if fail else pack.PASS)
                self.assertTrue(result["bitstream_created"])
                self.assertEqual(records["receipt/"+pack.BIT],bit)
                self.assertEqual(records["receipt/original_"+pack.RUNNER],raw)
                for k in ("physical_release","arm_enabled","boot_authorized"):
                    self.assertIs(result[k],False)
                if fail:
                    self.assertNotIn("receipt/manifest.json",records)
                else:
                    manifest=json.loads(records["receipt/manifest.json"])
                    self.assertEqual(manifest["debugger_staging_bytes"],5423868)
                    self.assertEqual(manifest["runner_sha256"],sha(records["receipt/"+pack.RUNNER]))
                    self.assertEqual(manifest["bitstream_sha256"],sha(bit))
                    for name,data in old.items():
                        if name in unchanged:
                            self.assertEqual(records["receipt/payloads/"+name],data)


    def test_realized_startup_net_multiline_literal_endpoints(self):
        params = ("set_property -dict [list CONFIG.EXPLICIT_STARTUP_QUALIFY {1}] $accel\n"
                  "set_property -dict [list CONFIG.EXPLICIT_STARTUP_QUALIFY {1}] $reset_observer\n")
        # Synthetic representation of generated write_bd_tcl formatting,
        # not a copy of the owner's original native BD.
        multiline = (
            "  connect_bd_net -net accel_startup_qualify \\\n"
            "    [get_bd_pins accel/startup_qualify] \\\n"
            "    [get_bd_pins reset_observer/startup_qualify]\n"
            "  connect_bd_net -net {startup_ready} [get_bd_pins {/reset_observer/startup_ready}] \\\n"
            "    [get_bd_pins -quiet \"accel/startup_ready\"]\n"
            "  connect_bd_net -net operational [get_bd_pins {reset_observer/operational_resetn accel/operational_ok}]\n"
            "  connect_bd_net -net ps_reset [get_bd_pins ps/pl_resetn0] [get_bd_pins reset_observer/ps_resetn]\n"
            "  connect_bd_net -net retention \\\n"
            "    [get_bd_pins fabric_por/aresetn] \\\n"
            "    [get_bd_pins accel/retention_resetn] [get_bd_pins reset_observer/retention_resetn]\n")
        good = params + multiline
        self.assertEqual(pack.realized_startup_nets(good), [sorted(net) for net in pack.STARTUP_NETS])
        self.assertEqual(pack.realized_startup_nets(good.replace("\n","\r\n")),
                         pack.realized_startup_nets(good))
        self.assertEqual(pack.realized_startup_nets(good.replace("\\\n","")),
                         pack.realized_startup_nets(good))
        for bad in (
                good.replace("CONFIG.EXPLICIT_STARTUP_QUALIFY {1}", "CONFIG.EXPLICIT_STARTUP_QUALIFY {0}", 1),
                good.replace("[get_bd_pins reset_observer/startup_qualify]", "[get_bd_pins reset_observer/startup_qualify_extra]"),
                good.replace("[get_bd_pins reset_observer/startup_qualify]", "[get_bd_pins reset_observer/startup_qualify] [get_bd_pins foreign/pin]"),
                good.replace("[get_bd_pins reset_observer/startup_qualify]", "[get_bd_ports reset_observer/startup_qualify]"),
                good.replace("connect_bd_net -net accel_startup_qualify", "# connect_bd_net -net accel_startup_qualify"),
                good.replace("[get_bd_pins reset_observer/startup_qualify]", "\nconnect_bd_net -net unrelated [get_bd_pins reset_observer/startup_qualify]"),
                good.replace("[get_bd_pins reset_observer/startup_qualify]", "[get_bd_pins accel/startup_qualify]"),
                good.replace("[get_bd_pins accel/retention_resetn]", "[get_bd_pins accel/operational_ok]"),
                good+"connect_bd_net -net extra [get_bd_pins accel/startup_qualify] [get_bd_pins foreign/pin]\n",
                good.replace("[get_bd_pins reset_observer/startup_qualify]", "[get_bd_pins foreign/pin]")+"# reset_observer/startup_qualify\n",
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    pack.realized_startup_nets(bad)

    def test_route_parser_failure_preserves_exact_native_bd(self):
        # Route archive I/O and source identity seams are synthetic; verify
        # failure retains the native Tcl and result before any export.
        native = {"status":"DIRECT_ROUTE_DIAGNOSTIC_COMPLETE", "profile":"CONSOLE_FIXED_FAN",
                  "route_observed":True, "physical_release":False,
                  "arm_authorized":False, "bitstream_created":False}
        bd = b"set_property CONFIG.EXPLICIT_STARTUP_QUALIFY {1} $accel\n"
        rows = {"receipt/result.json":json.dumps(native).encode(),
                "receipt/routed_checkpoints.json":json.dumps(
                    [{"path":pack.DCP_REL,"bytes":pack.DCP_BYTES,"sha256":pack.DCP_SHA}]).encode(),
                "receipt/realized_bd.tcl":bd}
        for name in pack.PS:
            rows["receipt/"+name]=name.encode()
        for i in range(90-len(rows)):
            rows["receipt/fixture%d"%i]=b""
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(pack,"archive",return_value=(root/"route.tar.gz",rows)), \
                 patch.object(pack,"verify_sources"), \
                 patch.object(pack,"PS",{name:(len(name),sha(name.encode())) for name in pack.PS}):
                with self.assertRaisesRegex(ValueError,"qualification parameters"):
                    pack.route_checkpoint(root,"fixture",root)
            self.assertEqual((root/"native_route_realized_bd.tcl").read_bytes(),bd)
            self.assertEqual((root/"native_route_result.json").read_bytes(),rows["receipt/result.json"])
            self.assertFalse((root/"native_route_startup_nets.json").exists())


    def test_export_marker_echo_is_not_a_second_completion(self):
        marker = pack.EXPORT_MARKER
        log = '# puts "'+marker+'"\n'+marker+'\nINFO: Exiting Vivado\nexit=0\n'
        pack.verify_export_stdout(log)
        for bad in (log.replace(marker+"\n", "", 1),
                    log.replace("exit=0","exit=1"), log.replace("exit=0\n",""),
                    log.replace("INFO: Exiting Vivado",marker),
                    log+"exit=0\n", log+"unexpected trailer\n",
                    log.replace(marker+"\n", " "+marker+"\n", 1),
                    '# puts "'+marker+'"\nexit=0\n'):
            with self.subTest(log=bad):
                with self.assertRaises(ValueError):
                    pack.verify_export_stdout(bad)

    def test_recover_exact_export_without_vivado(self):
        # Native archive / Git access mocked; literal echo, report and
        # checkpoint verification, byte reuse and provenance are real.
        bit = make_bit()
        source = (ROOT/pack.TCL).read_bytes()
        marker = pack.EXPORT_MARKER
        log = ('# puts "'+marker+'"\n'+marker+'\n'
               'Bitgen Completed Successfully.\nwrite_bitstream completed successfully\n')
        result = {"status":"INCOMPLETE","profile":pack.PROFILE,"arm_enabled":False,
                  "physical_release":False,"boot_authorized":False,"bitstream_created":True,
                  "stage":"OFFLINE_EXPORT","error":"native export incomplete"}
        evidence = {"receipt/result.json":json.dumps(result).encode(),
                    "receipt/owner_revision.txt":pack.RECOVERY_REV.encode()}
        for name in pack.INPUTS:
            evidence["receipt/inputs/"+name] = (ROOT/name).read_bytes()
        for name in ("native_route_realized_bd.tcl","native_route_result.json",
                     "native_route_startup_nets.json","original_"+pack.RUNNER,"prior_manifest.json"):
            evidence["receipt/"+name] = name.encode()
        identity = {"bytes":pack.DCP_BYTES,"sha256":pack.DCP_SHA}
        export = {name:b"fixture" for name in pack.EXPORT_FILES}
        for when in ("before","after"):
            export["checkpoint_"+when+".json"] = json.dumps(
                {label+"_"+when:identity for label in ("original","copy")}).encode()
        export.update({"qualified_export.tcl":pack.export_tcl(source.decode()).encode(),
                       "export_checks.txt":b"fan=GND_OBUF_A12\nphysical_release=NO\narm_enabled=NO\npart=xck26-sfvc784-2LV-c\npl0_period_ns=10\nmax_slack_ns=0.643\nmin_slack_ns=0.010\n",
                       "export_drc.rpt":b"Checks found: 0\n","export_methodology.rpt":b"Checks found: 0\n",
                       "export_route_status.rpt":b"# of routable nets : 19626 :\n# of fully routed nets : 19626 :\n# of nets with routing errors : 0 :\n",
                       "vivado_stdout.txt":(log+"exit=0\n").encode(),"vivado.log":log.encode(),
                       pack.BIT:bit})
        evidence.update({"receipt/"+k:v for k,v in export.items()})
        self.assertEqual(len(evidence),76)
        for mutation in (None,"bit","stdout","checkpoint","native","source","evidence","stage"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as tmp:
                base=Path(tmp)
                receipt=base/"receipt"
                receipt.mkdir()
                for key,data in evidence.items():
                    if key.startswith("receipt/inputs/") or key.removeprefix("receipt/") in (
                        "native_route_realized_bd.tcl","native_route_result.json","native_route_startup_nets.json","original_"+pack.RUNNER,"prior_manifest.json"):
                        pack.write(receipt,key.removeprefix("receipt/"),data)
                records=dict(evidence)
                if mutation=="bit":
                    records["receipt/"+pack.BIT]=bit+b"x"
                elif mutation=="stdout":
                    records["receipt/vivado_stdout.txt"]=b"exit=1\n"
                elif mutation=="checkpoint":
                    records["receipt/checkpoint_after.json"]=b"{}"
                elif mutation=="native":
                    records["receipt/vivado.log"]=b""
                elif mutation=="source":
                    records["receipt/inputs/"+pack.TCL]=b"changed"
                elif mutation=="evidence":
                    records["receipt/native_route_realized_bd.tcl"]=b"changed"
                elif mutation=="stage":
                    records["receipt/result.json"]=b"{}"
                original=b"pinned archive fixture"
                ar=base/"original.tar.gz"
                ar.write_bytes(original)
                with patch.object(pack,"archive",return_value=(ar,records)), \
                     patch.object(pack,"RECOVERY",(ar.name,sha(original),len(original))), \
                     patch.object(pack,"RECOVERY_BIT_BYTES",len(bit)), \
                     patch.object(pack,"RECOVERY_BIT_SHA",sha(bit)), \
                     patch.object(pack,"git_bytes",side_effect=lambda rev,name:(ROOT/name).read_bytes()), \
                     patch.object(pack.subprocess,"run",side_effect=AssertionError("Vivado must not run")):
                    if mutation is None:
                        self.assertEqual(pack.recover_export(base,receipt,"current"),bit)
                        self.assertEqual((receipt/"reviewed_original_export.tar.gz").read_bytes(),original)
                        self.assertEqual((receipt/pack.BIT).read_bytes(),bit)
                    else:
                        with self.assertRaises(ValueError):
                            pack.recover_export(base,receipt,"current")
