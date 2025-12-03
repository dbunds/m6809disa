"""
m6809disa - Modular Motorola 6809 Disassembler Toolkit

Exposes:
  - Disassembler6809 class
  - formatters (classic, asm)
  - opcode tables
  - utility functions

This lets external tools use the library without digging.
"""

from .core import Disassembler6809
from .formatter import (
    format_classic,
    format_asm,
)
from .tables import (
    mnem,
    pag2_3,
    indexRegs,
    regs,
)
from .utils import (
    bit8hex,
    bit16hex,
    comp8bit,
    comp16bit,
)