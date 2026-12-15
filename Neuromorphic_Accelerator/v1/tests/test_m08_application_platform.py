"""Source boot hashing, package generation and disabled DT checks.
No vendor build or physical attestation."""
import ctypes as C
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from test_m08_application_host import network,fmt,ROOT
SPEC=importlib.util.spec_from_file_location("prepare",ROOT/"scripts/m08_application_prepare_inputs.py")
prepare=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(prepare)


class PlatformTests(unittest.TestCase):
    def test_boot_hash_and_binding(self):
        cc=shutil.which("cc");self.assertTrue(cc)
        layout=fmt.Layout(32,8,True)
        payloads={name:bytes((i*31+j)%256 for i in range(55+j*17)) for j,(name,_,_) in enumerate(prepare.BOOT)}
        header,manifest,digest=prepare.package_header(layout,payloads,{x:"ab"*32 for x in prepare.OUTER},"cd"*32)
        self.assertEqual(digest,hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":")).encode()).hexdigest())
        self.assertFalse(manifest["physical_authorized"])
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);(d/"m08_application_package.h").write_text(header)
            source=d/"test.c"
            source.write_text('#include <assert.h>\n#include "m08_application_provider.h"\n'
                '#include "m08_application_boot_hash.h"\n#include "m08_application_package.h"\n'
                'static uint8_t mem[4][128];static unsigned calls;\n'
                'static const uint8_t *map(void *ctx,uint64_t base,uint32_t bytes){'
                '(void)ctx;unsigned i;calls++;for(i=0;i<4;i++)if(app_boot[i].base==base && app_boot[i].bytes==bytes)return mem[i];return 0;}\n'
                'void hash(const uint8_t *p,size_t n,uint8_t *out){nps_sha256(p,n,out);}\n'
                'int verify(void){unsigned i,j;struct nps_boot_payload copy[4];'
                'assert(nps_binding_valid(&app_binding));'
                'for(i=0;i<4;i++)for(j=0;j<app_boot[i].bytes;j++)mem[i][j]=(uint8_t)(j*31+i);'
                'calls=0;assert(nps_boot_verify(app_boot,map,0) && calls==4);'
                'for(i=0;i<4;i++){mem[i][0]^=1;calls=0;assert(!nps_boot_verify(app_boot,map,0) && calls==i+1);mem[i][0]^=1;}'
                'for(i=0;i<4;i++)copy[i]=app_boot[i];copy[0].base++;calls=0;assert(!nps_boot_verify(copy,map,0) && !calls);'
                'copy[0]=app_boot[0];copy[2].bytes=0;assert(!nps_boot_verify(copy,map,0) && !calls);return 1;}\n')
            so=d/"verify.so"
            r=subprocess.run([cc,"-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2","-shared","-fPIC",
                "-I",str(d),"-I",str(ROOT/"firmware/tfa2025_2"),str(source),"-o",str(so)],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            lib=C.CDLL(str(so));lib.hash.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p]
            for length in (0,1,55,56,57,63,64,65,127,128,129,4096,65537):
                raw=bytes(i%251 for i in range(length));out=(C.c_uint8*32)()
                lib.hash(raw,len(raw),out);self.assertEqual(bytes(out),hashlib.sha256(raw).digest())
            self.assertEqual(lib.verify(),1)
        print("M08_APPLICATION_BOOT_HASH_PASS vectors=13 payload_mutations=6")

    def test_workload_and_disabled_dt(self):
        layout=fmt.Layout(32,8,True)
        net=network(32);raw=bytes(784)
        text=prepare.workload_header(net,layout,raw)
        self.assertIn("#define APP_HIDDEN 32U",text);self.assertIn("#define APP_FRAMES 1U",text)
        self.assertNotIn("prediction",text.replace("no golden currents, spikes or predictions",""))
        with self.assertRaises(ValueError):prepare.workload_header(net,layout,bytes(17*784))
        with self.assertRaises(ValueError):prepare.workload_header(net,layout,bytes(783))
        self.assertTrue(shutil.which("dtc"),"dtc required")
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"review.dtbo";src=ROOT/"kernel/m08_application_review.dtso"
            r=subprocess.run(["dtc","-@","-I","dts","-O","dtb","-o",str(out),str(src)],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            r=subprocess.run(["dtc","-I","dtb","-O","dts",str(out)],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertIn("nps1-ddr@7fe00000",r.stdout)
            self.assertIn("reg = <0x00 0x7fe00000 0x00 0x100000>",r.stdout)
            self.assertIn('status = "disabled"',r.stdout)
            self.assertIn("no-map;",r.stdout)
        print("M08_APPLICATION_DISABLED_DT_PASS")

    def test_distinct_native_sources(self):
        fw=ROOT/"firmware/tfa2025_2";k=ROOT/"kernel"
        svc=(fw/"m08_application_custom_svc.c").read_text()
        self.assertIn("nps_boot_verify(app_boot,boot_map,NULL)",svc)
        self.assertIn("m085_t3_client_call",svc)
        self.assertIn("mmio_write_32(NPS_COMMAND,NPS_ARM_WORD)",svc)
        self.assertEqual(svc.count("mmio_write_32("),1)
        self.assertIn("fid!=NPS_FID",svc)
        self.assertNotIn("m08_application_custom_svc",(fw/"custom_pkg.mk").read_text())
        owner=(k/"m08_application_static_owner.c").read_text()
        for token in ("dma_alloc_coherent(d,APP_BYTES,&pool_bus,GFP_KERNEL)",
                      "pool_bus!=APP_BASE","dma_wmb()","dma_rmb()",
                      "na_run(&session","suppress_bind_attrs=true","sysfs_create_bin_file"):
            self.assertIn(token,owner)
        for token in ("dma_free_coherent(","iounmap(",".remove=",".shutdown=",".mmap="):
            self.assertNotIn(token,owner)
        print("M08_APPLICATION_PLATFORM_SOURCE_PASS")
