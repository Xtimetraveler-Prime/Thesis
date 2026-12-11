"""Actual full powered adapter, C/RTL trace, independent capture oracle."""
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_full_capture as full
import m08_paged_m06_lif_fixture as fixture
import test_m08_m085_inference_session as prior

def trace(directory):
    exe=directory/"full_adapter"
    subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-I",str(ROOT/"kernel"),
                    str(ROOT/"tests/m08_m085_full_adapter_test.c"),"-o",str(exe)],check=True)
    result=subprocess.run([str(exe)],check=True,capture_output=True,text=True,timeout=30)
    if len(result.stdout.splitlines())!=231:raise AssertionError("full adapter trace count")
    path=directory/"full_trace.hex";path.write_text(result.stdout)
    return path

class FullProfileTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"host C required")
    def test_real_full_adapter_and_all_accepted_write_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            actual=trace(d)
            expected=prior.c_trace(d)
            self.assertEqual(actual.read_bytes(),expected.read_bytes())

    @unittest.skipUnless(shutil.which("cc") and shutil.which("iverilog") and shutil.which("vvp"),
                         "real C and RTL required")
    def test_full_adapter_trace_actual_rtl(self):
        # Execute existing independent RTL replay with the *powered full
        # adapter* trace rather than the bare portable session trace.
        # Also capture the actual RTL saved pages via the original oracle.
        observed=[]
        real=prior.capture.review
        def check(data):
            result=real(data)
            observed.append(data)
            return result
        with patch.object(prior,"c_trace",side_effect=trace),patch.object(prior.capture,"review",side_effect=check):
            prior.InferenceSessionTests("test_c_write_trace_and_actual_rtl_saved_pages").test_c_write_trace_and_actual_rtl_saved_pages()
        data=observed[0]
        final=data[19*256:25*256]+data[:256]+full.input_image()[1792:]
        # Tail supplied by test fixture, not a physical sentinel observation.
        combined=data+final
        result=full.review(combined)
        self.assertEqual(result["comparisons"],512)
        self.assertEqual(result["sentinel_bytes_verified"],63744)
        for offset in (0,256,25*256,25*256+1536,25*256+1792,len(combined)-1):
            bad=bytearray(combined);bad[offset]^=1
            with self.subTest(offset=offset),self.assertRaises(ValueError):full.review(bytes(bad))

    def test_distinct_static_profile_and_input(self):
        source=(ROOT/"kernel/m08_m085_full_static_owner.c").read_text()
        self.assertIn('.name="inference_capture",.mode=0400',source)
        self.assertIn("M085_FULL owner counters commands=%u captures=%u",source)
        self.assertIn("m085_static_attempted",source)
        self.assertIn(".suppress_bind_attrs=true",source)
        init=(ROOT/"kernel/m085_full_console_init.c").read_text()
        self.assertIn("CAPTURE_BYTES 71936U",init)
        self.assertIn("/inference_capture",init)
        self.assertIn("M085_CAPTURE_BEGIN bytes=71936",init)
        self.assertEqual(full.OUTPUT,71936)
        self.assertEqual(full.input_image()[:1792],prior.capture.input_image()[:1792])
        for slot in range(6):
            self.assertTrue(fixture.audit_page(struct.unpack_from("<64I",full.input_image(),slot*256),slot,0))
        self.assertNotEqual(full.input_image()[1792:],bytes(63744))
        with self.assertRaises(ValueError):full.review(bytes(full.OUTPUT))
