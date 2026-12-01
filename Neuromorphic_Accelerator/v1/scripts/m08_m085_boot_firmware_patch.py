"""Exact-source firmware changes for M08.5, native build review only."""
import struct
from m08_m085_boot_integration_review import sha, git_blob

CONFIG_SHA = "3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4"
PINS = {
    "pm_core.c": "827a9942db68fbff93c16f3bdab0811be23741d0",
    "pm_binding.c": "035767bea5d38ae5ad410c588c2f7e34a321a427",
    "xpfw_config.h": "e782d54cf3a14d66bf24d7347c14e5aa70066305",
    "xpfw_mod_overtemp.c": "617845d073f1d408a06048be223d1a74edcaa1a8",
    "xfsbl_handoff.c": "c7e35c1de82f1e1896488d4432c89a2bd82a96ec",
}


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError("source anchor missing or ambiguous: " + old[:80])
    return s.replace(old, new, 1)


def pinned(name, data):
    if git_blob(data) != PINS[name]:
        raise ValueError("source not pinned: " + name)
    return data.decode()


def config_bytes(elf):
    """Extract the unique defined file-backed object symbol from actual ELF64."""
    if len(elf) < 64 or elf[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<HH", elf, 16) != (2, 183):
        raise ValueError("expected AArch64 executable")
    off = struct.unpack_from("<Q", elf, 40)[0]
    entsize, count = struct.unpack_from("<HH", elf, 58)
    if entsize != 64 or off + entsize * count > len(elf):
        raise ValueError("bad ELF sections")
    sections = [struct.unpack_from("<IIQQQQIIQQ", elf, off + 64 * i) for i in range(count)]
    found = set()
    for sec in sections:
        if sec[1] != 2:
            continue
        pos, size, link, stride = sec[4], sec[5], sec[6], sec[9]
        if stride != 24 or link >= count or pos + size > len(elf) or size % stride:
            raise ValueError("bad symbol table")
        strings = sections[link]
        if strings[4] + strings[5] > len(elf):
            raise ValueError("bad strings")
        names = elf[strings[4]:strings[4] + strings[5]]
        for i in range(pos, pos + size, stride):
            name, _, _, idx, addr, length = struct.unpack_from("<IBBHQQ", elf, i)
            if name >= len(names):
                raise ValueError("bad symbol name")
            if names[name:].split(b"\0", 1)[0] != b"XPm_ConfigObject" or idx == 0:
                continue
            if idx >= count or length != 1772 or addr & 3 or not 0xfffc0000 <= addr <= 0xfffe9e00 - length:
                raise ValueError("unexpected config symbol")
            target = sections[idx]
            delta = addr - target[3]
            start = target[4] + delta
            if target[1] == 8 or delta < 0 or delta + length > target[5] or start + length > len(elf):
                raise ValueError("config outside file-backed section")
            found.add((addr, elf[start:start + length]))
    if len(found) != 1:
        raise ValueError("unique config symbol not established")
    addr, data = next(iter(found))
    if sha(data) != CONFIG_SHA:
        raise ValueError("linked config differs from reviewed console object")
    return addr, data


def config_header(data):
    if len(data) != 1772 or sha(data) != CONFIG_SHA:
        raise ValueError("expected exact reviewed configuration bytes")
    words = struct.unpack("<443I", data)
    return ("/* Generated only from the independently reviewed console FSBL ELF. */\n"
            "#include <stdint.h>\n"
            "static const uint32_t m085ReviewedConfig[443] = {\n" +
            "\n".join("    " + ", ".join("0x%08xU" % w for w in words[i:i+8]) + ","
                      for i in range(0, len(words), 8)) + "\n};\n").encode()


def patch_core(data):
    s = pinned("pm_core.c", data)
    s = once(s, '#include "xpfw_mod_wdt.h"\n#endif\n',
        '#include "xpfw_mod_wdt.h"\n#endif\n#include "m085_pm_config_match.h"\n'
        '#include "m085_reviewed_config.h"\n'
        'extern u32 M085EmReady;\nextern u32 M085OvertempReady(void);\n'
        'static uint32_t m085ReadConfigWord(uint32_t a) { return XPfw_Read32(a); }\n')
    # Keep vendor address-range check, remap, saved caller, and reply semantics.
    # Never pass mutable external memory to the variable-length vendor parser.
    s = once(s, "\tstatus = PmConfigLoadObject(configAddr, callerIpiMask);", r"""	/* M08.5: exact cold config, immutable local parser input.
	 * Require independent EM and thermal initialization before handoff.
	 */
	if (callerIpiMask != 1U || master->remapAddr != NULL ||
	    M085EmReady != 1U || M085OvertempReady() != 1U ||
	    !m085_config_match(configAddr, m085ReviewedConfig, m085ReadConfigWord)) {
		status = XST_PM_NO_ACCESS;
	} else {
		status = PmConfigLoadObject((u32)(uintptr_t)m085ReviewedConfig, callerIpiMask);
		if (status == XST_SUCCESS && M085OvertempReady() != 1U)
			status = XST_PM_NO_ACCESS;
	}""")
    return s.encode()


def patch_binding(data):
    s = pinned("pm_binding.c", data)
    return once(s, "\tPmProcessRequest(master, Payload);", r"""	if ((Payload[0] & 0xFFU) == PM_API(PM_SET_CONFIGURATION)) {
		if (IsrMask != IPI_PMU_0_IER_APU_MASK || IsrMask != 1U ||
		    Len < 7U || Payload[0] != PM_API(PM_SET_CONFIGURATION) ||
		    Payload[2] || Payload[3] || Payload[4] || Payload[5] || Payload[6]) {
			status = XST_INVALID_PARAM;
			goto done;
		}
	}
	PmProcessRequest(master, Payload);""").encode()


def patch_safety_config(data):
    s = pinned("xpfw_config.h", data)
    # Exact subset of AMD's K26 SOM safety defaults; no runtime temperature
    # mutation, blanket K26 macro, multiboot changes or recovery enabling.
    anchor = "/************* User Configurable Options ***************/"
    return once(s, anchor, anchor + r"""

/* M08.5: independent fixed K26 thermal/error safety, build review only. */
#ifndef K26_SOM
#define ENABLE_EM
#define ENABLE_MOD_OVERTEMP
#define BOARD_SHUTDOWN_PIN 2
#define BOARD_SHUTDOWN_PIN_STATE 0
#define OVERTEMP_DEGC 90.0f
#endif
""").encode()


def patch_em_ready(data):
    # Native runner verifies full accepted source tree before patching.
    s = data.decode()
    s = once(s, "#ifdef ENABLE_EM\n", "#ifdef ENABLE_EM\n"
             "u32 M085EmReady;\nstatic u32 m085EmRegistered;\n")
    s = once(s, "\tu32 ErrId = 0U;", "\tu32 ErrId = 0U;\n\tu32 m085Ok = 1U;")
    for a in ('\t\t\t\tXPFW_EV_ERROR_1);\n', '\t\t\t\tXPFW_EV_ERROR_2);\n',
              '\t\t\t\tXPfw_Printf(DEBUG_DETAILED,"EM: Set action failed\\r\\n");\n'):
        s = once(s, a, a + ("\t\t\t\tm085Ok = 0U;\n" if "Set action" in a else "\t\tm085Ok = 0U;\n"))
    s = once(s, "\tXPfw_XpuIntrInit();", "\tXPfw_XpuIntrInit();\n"
             "\tM085EmReady = m085Ok && m085EmRegistered;")
    a = '\t\tXPfw_Printf(DEBUG_DETAILED,"EM: Set IPI handler failed\\r\\n");\n\t}\n}'
    return once(s, a, a[:-2] + ' else {\n\t\tm085EmRegistered = 1U;\n\t}\n}').encode()


def patch_overtemp(data):
    s = pinned("xpfw_mod_overtemp.c", data)
    a = "#ifndef ENABLE_RUNTIME_OVERTEMP\nstatic void InitOverTempAlarm(void)"
    s = once(s, a, r"""#ifndef ENABLE_RUNTIME_OVERTEMP
static u32 m085OtRegistered;
u32 M085OvertempReady(void)
{
	return m085OtRegistered &&
	    ((XPfw_Read32(AMS_PSSYSMON_CONFIG_REG1) & AMS_CONFIG_REG1_OT_DIS_MASK) == 0U) &&
	    ((XPfw_Read32(AMS_PSSYSMON_ALARM_OT_UPPER) & 0xFFFFU) == OT_REG_VAL) &&
	    ((XPfw_Read32(AMS_PSSYSMON_ALARM_OT_LOWER) & 0xFFFFU) == 1U);
}
static void InitOverTempAlarm(void)""")
    a = s.index("static void OverTempCfgInit(const XPfw_Module_t")
    b = s.index("\nvoid ModOverTempInit(void)", a)
    part = s[a:b]
    for msg in ("FPD", "LPD"):
        key = '\t\tXPfw_Printf(DEBUG_DETAILED,"Over-Temp: Failed to register ' + msg + ' OT Handler\\r\\n");'
        part = once(part, key, key + "\n\t\treturn;")
    part = once(part, "\tInitOverTempAlarm();", "\tInitOverTempAlarm();\n\tm085OtRegistered = 1U;")
    return (s[:a] + part + s[b:]).encode()


def patch_handoff(data):
    s = pinned("xfsbl_handoff.c", data)
    a = "\tif (XFSBL_MASTER_ONLY_RESET != FsblInstancePtr->ResetReason) {\n\n\tStatus = XFsbl_PmInit();"
    return once(s, a, "\tif (XFSBL_MASTER_ONLY_RESET == FsblInstancePtr->ResetReason) {\n"
                "\t\tStatus = XFSBL_ERROR_PM_INIT;\n\t\tgoto END;\n\t}\n" + a).encode()
