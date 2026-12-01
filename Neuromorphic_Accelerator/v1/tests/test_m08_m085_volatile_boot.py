import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_volatile_fsbl_patch as f
import m08_m085_volatile_fsbl_review as r
import m08_m085_build_tfa_review as t
import m08_m085_volatile_boot_pack as pack
from m08_m085_boot_integration_review import sha

class VolatileBootTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"host C compiler required")
    def test_shared_record(self):
        source=r'''
#include <assert.h>
#include <stddef.h>
#include "m085_volatile_handoff.h"
int main(void){
    struct m085_xbl_params p;
    _Static_assert(offsetof(struct m085_xbl_params,entry[7].flags)==128,"release offset");
    m085_jtag_record(&p,'W');
    assert(m085_jtag_exact(M085_HANDOFF_ADDRESS,&p,'W',0));
    assert(!m085_jtag_handoff_valid(M085_HANDOFF_ADDRESS,&p));
    p.entry[7].flags=M085_JTAG_RELEASE;
    assert(m085_jtag_exact(M085_HANDOFF_ADDRESS,&p,'W',M085_JTAG_RELEASE));
    assert(!m085_jtag_handoff_valid(M085_HANDOFF_ADDRESS,&p));
    p.entry[3].pc=1;
    assert(!m085_jtag_exact(M085_HANDOFF_ADDRESS,&p,'W',M085_JTAG_RELEASE));
    m085_jtag_record(&p,'5');
    assert(m085_jtag_handoff_valid(M085_HANDOFF_ADDRESS,&p));
    assert(!m085_handoff_valid(M085_HANDOFF_ADDRESS,&p));
    assert(!m085_jtag_handoff_valid(0,(void *)1));
    p.entry[7].flags=M085_JTAG_RELEASE;
    assert(!m085_jtag_handoff_valid(M085_HANDOFF_ADDRESS,&p));
    m085_jtag_record(&p,'5');
    for(unsigned i=0;i<8;i++){
        p.entry[i].pc^=1;assert(!m085_jtag_handoff_valid(M085_HANDOFF_ADDRESS,&p));p.entry[i].pc^=1;
        p.entry[i].flags^=1;assert(!m085_jtag_handoff_valid(M085_HANDOFF_ADDRESS,&p));p.entry[i].flags^=1;
    }
    p.count=2;assert(!m085_jtag_handoff_valid(M085_HANDOFF_ADDRESS,&p));
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);(p/"test.c").write_text(source)
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror",
                            "-I",str(ROOT/"firmware/boot"),"-I",str(ROOT/"firmware/tfa2025_2"),
                            str(p/"test.c"),"-o",str(p/"test")],check=True)
            subprocess.run([str(p/"test")],check=True)

    def test_patch_order(self):
        src=(b'#include "xfsbl_bs.h"\n\t/* Restoring the SD card detection signal */\n'
             b'\tStatus = XFsbl_PmInit();\n\tStatus = XFsbl_ProtectionConfig();\n'
             b'\tif (FsblInstancePtr->PrimaryBootDevice ==\n\t\t\tXFSBL_JTAG_BOOT_MODE)\n{}'
             b'\n\t/**\n\t * if XIP image present\n')
        with patch.object(f,"BASE_SHA",sha(src)):
            new=f.patch_volatile(src).decode()
        order=["PMU_GLOBAL_GLOB_GEN_STORAGE6, 0U","Status = XFsbl_PmInit()",
               "Status = XFsbl_ProtectionConfig()","m085_jtag_record(p, 'W')",
               "M085_JTAG_RELEASE","XFsbl_PLCheckForDone()","m085_jtag_record(p, '5')",
               "XFsbl_HandoffExit(M085_BL31_ENTRY, XFSBL_HANDOFFEXIT)"]
        self.assertEqual([new.index(x) for x in order],sorted(new.index(x) for x in order))
        with self.assertRaises(ValueError):f.patch_volatile(src)
        self.assertIn("volatile_deny=False", (ROOT/"scripts/m08_m085_build_tfa_review.py").read_text())
        self.assertIn("PMU_GLOBAL_GEN_STORAGE6, 0U", (ROOT/"scripts/m08_m085_build_tfa_review.py").read_text())

    def test_native_log(self):
        log="Vitis v2025.2\nxfsbl_handoff.c.obj\n-o fsbl.elf\nM085_VOLATILE_FSBL_BUILD_RETURNED\n"
        self.assertTrue(r.build_success(log))
        self.assertFalse(r.build_success(log+"error: broken"))
        self.assertFalse(r.build_success(log.replace("-o fsbl.elf","unchanged")))


    def test_elf_load_zero_fill_and_reject(self):
        elf=bytearray(128)
        elf[:6]=b"\x7fELF\x02\x01"
        struct.pack_into("<HHI",elf,16,2,183,1)
        struct.pack_into("<QQ",elf,24,0x1000,64)
        struct.pack_into("<HH",elf,54,56,1)
        struct.pack_into("<II6Q",elf,64,1,5,120,0x1000,0x1000,8,16,1)
        elf[120:128]=b"abcdefgh"
        self.assertEqual(pack.load_segments(bytes(elf),0x1000,0x1000,0x2000),
                         [(0x1000,b"abcdefgh"+bytes(8),5)])
        for lo,hi in ((0x1001,0x2000),(0x1000,0x100f)):
            with self.assertRaises(ValueError):pack.load_segments(bytes(elf),0x1000,lo,hi)
        struct.pack_into("<I",elf,68,7)
        with self.assertRaises(ValueError):pack.load_segments(bytes(elf),0x1000,0x1000,0x2000)
        self.assertEqual(pack.load_segments(bytes(elf),0x1000,0x1000,0x2000,True)[0][2],7)
        struct.pack_into("<Q",elf,96,17)
        with self.assertRaises(ValueError):pack.load_segments(bytes(elf),0x1000,0x1000,0x2000,True)
