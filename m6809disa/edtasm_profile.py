# m6809disa/edtasm_profile.py

"""
EDTASM+ (CoCo) profile: known labels and subsystem ranges.

Addresses assume ROM is mapped at $C000.
"""

# Known important entry points (hybrid: some “real-ish”, some generic)
KNOWN_LABELS = {
    0xC000: "RESET_ENTRY",
    0xC014: "INIT_MEM_AND_BANNER",
    0xC0A6: "TRAMP_TARGET",       # target of LEAU 149,PC at C00E
    0xC220: "PRINT",
    0xC259: "ERRTAB",
    0xC387: "DBG_ENTRY",          # debugger / monitor entry
    0xC389: "CHROUT",             # char out (from your old comments)
    0xC3FC: "CHKKEY",             # keyboard test
    0xC4F8: "TAPE_DISABLE",
    0xC51B: "EDIT_MAIN",          # editor mainloop
    0xC709: "ASM_MAIN",           # assembler front-end
    # add more as we discover them:
    # 0xC6FA: "INIT_BREAK_TABLE",
    # 0xCAEA: "CMD_LOOP",
}

# Subsystem ranges (from our earlier breakdown)
SUBSYSTEMS = [
    (0xC387, 0xC4F8, "DEBUGGER"),
    (0xC51B, 0xC709, "EDITOR"),
    (0xC709, 0xDD84, "ASSEMBLER"),
]

def get_subsystem_for(addr: int) -> str | None:
    for start, end, name in SUBSYSTEMS:
        if start <= addr < end:
            return name
    return None