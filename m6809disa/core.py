# m6809disa/core.py

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple

from .tables import mnem, pag2_3, indexRegs, regs, pshpulx
from .utils import (
    byte_chop, comp8bit, comp16bit, bit8hex, bit16hex,
    read_u8, read_u16_be,
)

@dataclass
class Instruction:
    addr: int
    size: int
    opcode_bytes: bytes
    mnemonic: str
    operand_str: str = ""
    hex_operand: str = ""
    comment: str = ""
    label: Optional[str] = None
    is_data: bool = False     # for future data/code detection

class Disassembler6809:
    def __init__(self, data: bytes, origin: int = 0x0000, profile=None):
        self.data = data
        self.origin = origin
        self.labels: Dict[int, str] = {}
        self.instructions: List[Instruction] = []
        self.profile = profile   # e.g. edtasm_profile module or None

    # ---------- core decode ----------

    def _decode_indexed_operand(self, postbyte: int, pc: int, addr: int) -> Tuple[str, str, int]:
        """
        Decode indexed addressing postbyte.
        Returns: (operand_str, hex_operand, extra_bytes_consumed)
        """
        xreg = indexRegs[(postbyte & 0x60) >> 5]
        is_indirect = bool(postbyte & 0x10)
        mode = postbyte & 0x0F

        operand = ""
        hexop = ""
        extra = 0

        def wrap_ind(op: str) -> str:
            return f"[{op}]" if is_indirect else op

        if not (postbyte & 0x80):
            # 5-bit signed offset
            offset = postbyte & 0x1F
            if offset > 0x0F:
                offset -= 0x20
            operand = f"{offset},{xreg}"
            return wrap_ind(operand), hexop, extra

        # 8x modes with extra bytes
        if mode == 0x0:   # ,R+
            operand = f",{xreg}+"
        elif mode == 0x1: # ,R++
            operand = f",{xreg}++"
        elif mode == 0x2: # ,-R
            operand = f",-{xreg}"
        elif mode == 0x3: # ,--R
            operand = f",--{xreg}"
        elif mode == 0x4: # ,R
            operand = f",{xreg}"
        elif mode == 0x5: # B,R
            operand = f"B,{xreg}"
        elif mode == 0x6: # A,R
            operand = f"A,{xreg}"
        elif mode == 0x7: # illegal
            operand = "illegal"
        elif mode == 0x8: # 8-bit offset,R
            ofs = read_u8(self.data, pc)
            extra = 1
            hexop = bit8hex(ofs)[1:]
            operand = f"{comp8bit(ofs)},{xreg}"
        elif mode == 0x9: # 16-bit offset,R
            ofs16 = read_u16_be(self.data, pc)
            extra = 2
            hexop = bit16hex(ofs16)[1:]
            operand = f"{comp16bit(ofs16)},{xreg}"
        elif mode == 0xB: # D,R
            operand = f"D,{xreg}"
        elif mode == 0xC: # 8-bit PC-relative
            ofs = read_u8(self.data, pc)
            extra = 1
            hexop = bit8hex(ofs)[1:]
            tgt = addr + 2 + comp8bit(ofs)
            operand = f"{comp8bit(ofs)},PC({bit16hex(tgt)})"
        elif mode == 0xD: # 16-bit PC-relative
            ofs16 = read_u16_be(self.data, pc)
            extra = 2
            hexop = bit16hex(ofs16)[1:]
            tgt = addr + 3 + comp16bit(ofs16)
            operand = f"{comp16bit(ofs16)},PC({bit16hex(tgt)})"
        elif mode == 0xF: # [extended]
            ofs16 = read_u16_be(self.data, pc)
            extra = 2
            hexop = bit16hex(ofs16)[1:]
            operand = bit16hex(ofs16)
        else:
            operand = "illegal"

        return wrap_ind(operand), hexop, extra

    def _decode_one(self, pc: int) -> Instruction:
        data = self.data
        addr = self.origin + pc
        byteVal = read_u8(data, pc)
        prfx = 0
        opcode = ""
        mode = 0
        postbytes = 0
        hexopcode = ""

        # Page 2/3 opcodes
        if byteVal in (0x10, 0x11):
            prfx = byteVal
            op2 = read_u8(data, pc + 1)
            idx_key = bit16hex((prfx << 8) | op2)
            opcode, mode, total_bytes = pag2_3[idx_key]
            hexopcode = idx_key[1:]
            postbytes = total_bytes - 2
            inst_addr = addr  # prefix address
            start_pc = pc + 2
            op_bytes = data[pc: pc + total_bytes]
        else:
            high = byte_chop(byteVal, True)
            low  = byte_chop(byteVal, False)
            opcode, mode, total = mnem[high][low]
            hexopcode = f"{hex(byteVal)[2:].upper():0>2}"
            postbytes = total - 1
            inst_addr = addr
            start_pc = pc + 1
            op_bytes = data[pc: pc + total]

        operand = ""
        hexoperand = ""
        pc2 = start_pc

        if postbytes == 0:
            pass  # inherent
        elif postbytes == 1:
            val = read_u8(data, pc2)
            pc2 += 1
            operand = bit8hex(val)
            hexoperand = operand[1:]

            if mode == 1:  # immediate
                operand = "#" + operand

            # EXG/TFR
            if opcode in ("EXG", "TFR"):
                hi = byte_chop(val, True)
                lo = byte_chop(val, False)
                operand = f"{regs[hi]},{regs[lo]}"

            # PSH/PUL
            if opcode in ("PSHS", "PULS", "PSHU", "PULU"):
                operand = ""
                idx = {"PSHS": 0, "PULS": 1, "PSHU": 2, "PULU": 3}[opcode]
                # reverse or normal
                if opcode in ("PSHS", "PSHU"):
                    order = range(7, -1, -1)
                else:
                    order = range(0, 8)
                for bit in order:
                    if val & (1 << bit):
                        operand += pshpulx[idx][bit]
                operand = operand.rstrip(",")

            if mode == 2:  # direct
                operand = "<" + operand

            if mode == 3:  # relative 8 bit
                rel = comp8bit(val)
                tgt = (inst_addr + (pc2 - pc)) + rel
                operand = bit16hex(tgt)

            if mode == 5:  # indexed
                operand, hexoperand, extra = self._decode_indexed_operand(
                    val, pc2, inst_addr
                )
                pc2 += extra

        elif postbytes == 2:
            val16 = read_u16_be(data, pc2)
            pc2 += 2
            operand = bit16hex(val16)
            hexoperand = operand[1:]
            if mode == 1:  # immediate
                operand = "#" + operand
            if mode == 3:  # relative 16
                rel = comp16bit(val16)
                tgt = (inst_addr + (pc2 - pc)) + rel
                operand = bit16hex(tgt)

        size = pc2 - pc
        return Instruction(
            addr=inst_addr,
            size=size,
            opcode_bytes=data[pc:pc2],
            mnemonic=opcode,
            operand_str=operand,
            hex_operand=hexoperand,
        )

    # ---------- public API ----------

    def disassemble_range(self, start_addr: int, end_addr: int) -> List[Instruction]:
        pc = start_addr - self.origin
        end_pc = end_addr - self.origin
        instrs: List[Instruction] = []
        targets: set[int] = set()

        branch_mnemonics = {
            "BRA","BRN","BHI","BLS","BHS","BLO",
            "BNE","BEQ","BVC","BVS","BPL","BMI",
            "BGE","BLT","BGT","BLE","LBRA","LBSR",
            "JSR","JMP","BSR","LBNE","LBEQ",
        }

        pc_rel_mnemonics = {"LEAX", "LEAU", "LDX", "LDY"}  # EDTASM loves PC-relative LEA

        # pass 1: decode and collect branch targets
        while pc < len(self.data) and pc <= end_pc:
            inst = self._decode_one(pc)
            instrs.append(inst)

            # 1) classic branches / calls
            if inst.mnemonic in branch_mnemonics:
                op = inst.operand_str or ""
                if op.startswith("$"):
                    try:
                        tgt = int(op[1:], 16)
                        targets.add(tgt)
                    except ValueError:
                        pass

            # 2) PC-relative LEA / LD* that embed targets like "8,PC($C0A6)"
            if inst.mnemonic in pc_rel_mnemonics and "PC($" in (inst.operand_str or ""):
                op = inst.operand_str
                # find the substring inside the parentheses: PC($C0A6)
                try:
                    start = op.index("PC($") + 4
                    end = op.index(")", start)
                    hex_addr = op[start+1:end]  # skip leading '$'
                    tgt = int(hex_addr, 16)
                    targets.add(tgt)
                except (ValueError, IndexError):
                    pass

            pc += inst.size

        # 3) If we have an EDTASM profile, add its known labels to targets
        if self.profile is not None and hasattr(self.profile, "KNOWN_LABELS"):
            for addr in self.profile.KNOWN_LABELS.keys():
                targets.add(addr)

        # assign auto labels
        for tgt in sorted(targets):
            self.labels[tgt] = f"L{tgt:04X}"

        # overlay profile label names if available
        if self.profile is not None and hasattr(self.profile, "KNOWN_LABELS"):
            for addr, name in self.profile.KNOWN_LABELS.items():
                self.labels[addr] = name

        # pass 2: apply labels to instructions
        for inst in instrs:
            # attach label to instruction where applicable
            if inst.addr in self.labels:
                inst.label = self.labels[inst.addr]

            # rewrite operands for control flow instructions to use labels
            if inst.mnemonic in branch_mnemonics:
                op = inst.operand_str or ""
                if op.startswith("$"):
                    try:
                        tgt = int(op[1:], 16)
                        if tgt in self.labels:
                            inst.operand_str = self.labels[tgt]
                    except ValueError:
                        pass

            # optional: tag subsystem in comment if using EDTASM profile
            if self.profile is not None and hasattr(self.profile, "get_subsystem_for"):
                subsys = self.profile.get_subsystem_for(inst.addr)
                if subsys:
                    prefix = f"[{subsys}] "
                    if inst.comment:
                        inst.comment = prefix + inst.comment
                    else:
                        inst.comment = prefix

        self.instructions = instrs
        return instrs
