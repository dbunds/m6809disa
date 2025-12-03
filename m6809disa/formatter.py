# m6809disa/formatter.py

from .utils import bit16hex
from .core import Instruction

def format_classic(inst: Instruction) -> str:
    addr = bit16hex(inst.addr)[1:]
    opbytes = " ".join(f"{b:02X}" for b in inst.opcode_bytes)
    label = f"{inst.label}:" if inst.label else ""
    op = inst.mnemonic or ""
    operand = inst.operand_str or ""
    return f"{addr}\t{opbytes:<10}\t{label:8s}\t{op:<6s}\t{operand}"

def format_asm(inst: Instruction) -> str:
    label = (inst.label + ":") if inst.label else ""
    op = inst.mnemonic or ""
    operand = inst.operand_str or ""
    if label:
        return f"{label:<8s} {op:<6s} {operand}"
    return f"        {op:<6s} {operand}"