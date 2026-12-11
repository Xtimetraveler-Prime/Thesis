"""Native PMU resume receipt and exact external error-policy patch tests."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_pmu_resume as resume
import m08_m085_pmu_em_patch as em

class PmuResumeTests(unittest.TestCase):
    def test_native_log_requires_both_compilations_and_link(self):
        lines=["Vitis v2025.2","[1/3] Building C object CMakeFiles/m085_pmu_app.elf.dir/pm_core.c.obj",
               "[2/3] Building C object CMakeFiles/m085_pmu_app.elf.dir/xpfw_mod_em.c.obj",
               "[3/3] Linking C executable m085_pmu_app.elf","Build Finished successfully",
               "M085_EXISTING_PATCHED_PMU_BUILD_RETURNED"]
        self.assertTrue(resume.verify_build_log("\n".join(lines)))
        for i in range(len(lines)):
            self.assertFalse(resume.verify_build_log("\n".join(lines[:i]+lines[i+1:])))
        self.assertFalse(resume.verify_build_log("\n".join(lines).replace("m085_pmu_app.elf","other.elf")))

    def test_source_manifest_rejects_additions_and_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=Path(tmp);src=app/"src";src.mkdir()
            p=src/"pm_core.c";p.write_bytes(b"patched")
            expected={"src/pm_core.c":resume.sha(b"patched")}
            resume.check_sources(resume.app_sources(app),expected)
            p.write_bytes(b"unpatched")
            with self.assertRaisesRegex(RuntimeError,"pm_core.c"):
                resume.check_sources(resume.app_sources(app),expected)
            p.write_bytes(b"patched")
            (src/"other.h").write_text("extra")
            with self.assertRaisesRegex(RuntimeError,"other.h"):
                resume.check_sources(resume.app_sources(app),expected)

    def test_vitis_resume_scope(self):
        s=(ROOT/"scripts/m08_m085_vitis_pmu_resume.py").read_text()
        self.assertIn('client.get_component(name="m085_pmu_app")',s)
        self.assertIn("app.build()",s)
        self.assertNotIn("create_platform_component",s)
        self.assertNotIn("create_app_component",s)
        r=(ROOT/"scripts/m08_m085_pmu_resume.py").read_text()
        self.assertIn("patch_em(original_em)",r)
        self.assertIn("verify_prior(prior,receipt)",r)
        self.assertIn('sha(data)==BASELINE_SHA',r)
        self.assertIn('"physical_release":False,"arm_enabled":False',r)
        self.assertNotIn('["cmake"',r)

    @unittest.skipUnless(shutil.which("cc"),"host C compiler required")
    def test_error_action_guard_actual_inserted_c(self):
        source=b"""#include <assert.h>
#include <stdint.h>
#include <stdio.h>
typedef uint32_t u32;
typedef uint8_t u8;
typedef struct {int unused;} XPfw_Module_t;
#define XST_FAILURE 1U
#define XST_SUCCESS 0U
#define PERMISSION_DENIED 2U
#define DEBUG_DETAILED 0U
#define XPfw_Printf(...) ((void)0)
#define SET_EM_ACTION 1U
#define REMOVE_EM_ACTION 2U
#define SEND_ERRORS_OCCURRED 3U
static unsigned external_mutations, internal_faults, reads, last_response;
static u32 XPfw_IpiWriteResponse(const XPfw_Module_t *m,u32 src,u32 *buf,u32 n){
    (void)m;(void)src;(void)n;last_response=buf[0];return XST_SUCCESS;
}
static void EmIpiHandler(const XPfw_Module_t *ModPtr, u32 SrcMask, u32 api)
{
	u32 RetVal = XST_FAILURE;
	u32 Buf[8]={0};
	switch(api){
		case SET_EM_ACTION:
            external_mutations++;RetVal=0;Buf[0]=RetVal;break;
		case REMOVE_EM_ACTION:
            external_mutations++;RetVal=0;Buf[0]=RetVal;break;
		case SEND_ERRORS_OCCURRED:
            reads++;Buf[0]=42;XPfw_IpiWriteResponse(ModPtr,SrcMask,Buf,1);break;
        default:break;
    }
}
/** Independent safety callback remains unchanged. */
static void internal_fault(void){internal_faults++;}
int main(void){
    XPfw_Module_t m={0};
    EmIpiHandler(&m,1,SET_EM_ACTION);assert(last_response==PERMISSION_DENIED);
    EmIpiHandler(&m,1,REMOVE_EM_ACTION);assert(last_response==PERMISSION_DENIED);
    assert(external_mutations==0);
    EmIpiHandler(&m,1,SEND_ERRORS_OCCURRED);assert(last_response==42 && reads==1);
    internal_fault();assert(internal_faults==1);
    puts("M085_EM_MUTATION_GUARD_PASS");
}
"""
        with self.assertRaises(ValueError):
            em.patch_em(source)
        digest=hashlib.sha1(b"blob "+str(len(source)).encode()+b"\0"+source).hexdigest()
        with patch.object(em,"EM_BLOB",digest):
            patched=em.patch_em(source)
        self.assertEqual(source.split(b"/** Independent")[1],patched.split(b"/** Independent")[1])
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);c=d/"test.c";c.write_bytes(patched)
            exe=d/"test"
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror",c,"-o",exe],check=True)
            self.assertIn("M085_EM_MUTATION_GUARD_PASS",subprocess.check_output([exe],text=True))
