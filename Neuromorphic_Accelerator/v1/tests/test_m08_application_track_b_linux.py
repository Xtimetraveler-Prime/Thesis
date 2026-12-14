"""Track B Linux build preparation tests, no vendor build or physical access."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_track_b_linux as l


class ScaledLinuxTests(unittest.TestCase):
    def test_exact_compiler_revision_config_review(self):
        old=(b"# fixture\n"+l.cc_config_line(l.CC_PREVIOUS)+b"\n"
             b"CONFIG_CC_IS_GCC=y\nCONFIG_GCC_VERSION=130300\n"
             b"CONFIG_CLANG_VERSION=0\nCONFIG_MODULES=n\n")
        new=old.replace(l.cc_config_line(l.CC_PREVIOUS),l.cc_config_line(l.CC_CURRENT))
        def log(version):
            return b'["aarch64-linux-gnu-gcc", "--version"]\n'+version+b"\n\nexit=0\n"
        for raw,version,classification,keys in (
            (old,l.CC_PREVIOUS,"EXACT_ACCEPTED_CONFIG",[]),
            (new,l.CC_CURRENT,"EXACT_OBSERVED_UBUNTU_GCC_PACKAGE_REVISION_ONLY",["CONFIG_CC_VERSION_TEXT"])):
            result=l.review_config(old,raw,log(version))
            self.assertEqual(result["classification"],classification)
            self.assertEqual(result["changed_config_keys"],keys)
            self.assertEqual(result["accepted_config_sha256"],l.q.sha(old))
            self.assertEqual(result["resolved_config_sha256"],l.q.sha(raw))
            self.assertTrue(result["all_other_config_bytes_identical"])
            self.assertFalse(result["compiler_binary_equivalence_claimed"])
        for mutated in (
            new.replace(b"24.04.2",b"24.04.3"),
            new.replace(b"CONFIG_GCC_VERSION=130300",b"CONFIG_GCC_VERSION=130400"),
            new.replace(b"CONFIG_MODULES=n",b"CONFIG_MODULES=y"),
            new.replace(b"# fixture",b"# changed"),
            new+b"\n",
            new+l.cc_config_line(l.CC_CURRENT)+b"\n"):
            with self.assertRaises(ValueError):
                l.review_config(old,mutated,log(l.CC_CURRENT))
        with self.assertRaises(ValueError):l.review_config(old,new,log(l.CC_PREVIOUS))
        with self.assertRaises(ValueError):l.review_config(old,old,log(l.CC_CURRENT))
        with self.assertRaises(ValueError):
            l.review_config(old,new,log(l.CC_CURRENT).replace(b"exit=0",b"exit=1"))
        with self.assertRaises(ValueError):
            l.review_config(old+b"CONFIG_CC_VERSION_TEXT=\"duplicate\"\n",new,log(l.CC_CURRENT))
        l.require_config_unchanged(new,new)
        for changed in (old,new+b"\n",new.replace(b"CONFIG_MODULES=n",b"CONFIG_MODULES=y")):
            with self.assertRaises(ValueError):l.require_config_unchanged(new,changed)

    def test_owner_reported_stage_replay_and_mutations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            profiles={}
            for name,(trace,frames) in l.PROFILES.items():
                files=l.n.source_files(trace)
                profiles[name]=dict(l.n.plan(trace,frames),files={p:l.b.sha(raw) for p,raw in files.items()})
                for p,raw in files.items():
                    target=root/name/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            record=dict(status="M08_TRACK_B_NATIVE_GEOMETRY_SOURCE_ONLY",
                original_admission_header_sha256=l.n.HEADER_SHA,original_git_blobs=l.n.PINS,
                profiles=profiles,native_route=False,firmware_binding=False,physical_authorized=False)
            meta=root/"manifest.json";meta.write_text(json.dumps(record))
            self.assertEqual(l.verify_staged(root),record)
            record["physical_authorized"]=True;meta.write_text(json.dumps(record))
            with self.assertRaises(ValueError):l.verify_staged(root)
            record["physical_authorized"]=False;meta.write_text(json.dumps(record))
            top=root/"trace_on/rtl/m08"/(l.n.top_name(True)+".v")
            top.write_bytes(top.read_bytes()+b"\n")
            with self.assertRaises(ValueError):l.verify_staged(root)

    def test_exact_pixel_selection(self):
        pixels=bytes((i*17)%256 for i in range(2352))
        hdr=("#define APP_HIDDEN 1000U\n#define APP_LANES 8U\n"
             "#define APP_FRAMES 3U\n#define APP_TRACE 0U\n"
             +l.prep.array("app_pixels","na_u8",pixels)).encode()
        # Synthetic selector test only; production workload_bytes requires original header SHA.
        with patch.object(l.n,"SELECTED_SHA",l.b.sha(pixels)):
            self.assertEqual(l.select_header(hdr,False),(hdr,pixels))
            selected,raw=l.select_header(hdr,True)
            self.assertEqual(raw,pixels[:784])
            self.assertIn(b"#define APP_FRAMES 1U\n",selected)
            self.assertIn(b"#define APP_TRACE 1U\n",selected)
            self.assertIn(l.prep.array("app_pixels","na_u8",raw).encode(),selected)
            with self.assertRaises(ValueError):l.select_header(hdr.replace(b"APP_HIDDEN 1000",b"APP_HIDDEN 32"),True)
        with self.assertRaises(ValueError):l.select_header(hdr,True)

    def test_route_only_variants(self):
        for trace in (True,False):
            text=l.route_tcl(trace).decode()
            self.assertIn("module -reference "+l.n.top_name(trace)+" accel",text)
            self.assertIn(f"geometry=1000,8,{int(trace)}",text)
            self.assertIn("window_bytes=97536",text)
            self.assertIn("physical_release=NO",text)
            self.assertIn("bitstream=NOT_CREATED",text)
            self.assertNotIn("write_bitstream",text)
            self.assertNotIn("write_hw_platform",text)
            self.assertIn("route_design",text)

    def test_actual_symbol_size_review_contract(self):
        rows={"app_input_weights":3136000,"app_output_weights":40000,"app_records":32320,
              "app_pixels":784,"capture":315204,"trace_rows":315120}
        def report(data):
            return "\n".join(f"{i}: 00000000 {size} OBJECT LOCAL DEFAULT 3 {name}"
                            for i,(name,size) in enumerate(data.items()))
        self.assertEqual(l.check_symbols(report(rows),True,1),rows)
        for name in rows:
            with self.assertRaises(ValueError):l.check_symbols(report(dict(rows,**{name:rows[name]+1})),True,1)
        with self.assertRaises(ValueError):l.check_symbols(report(rows)+"\n"+report(rows),True,1)


if __name__=="__main__":unittest.main()
