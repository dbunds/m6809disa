# m6809disa/cli.py

import argparse
from pathlib import Path

from .core import Disassembler6809
from .formatter import format_classic
from .utils import bit16hex
from . import edtasm_profile   # add this

def cmd_disasm(args: argparse.Namespace) -> None:
    data = Path(args.file).read_bytes()
    origin = int(args.origin, 16)
    start = int(args.start, 16)
    end   = int(args.end, 16)

    profile = edtasm_profile if args.edtasm else None

    disa = Disassembler6809(data, origin=origin, profile=profile)
    instrs = disa.disassemble_range(start, end)

    out_lines = [format_classic(i) for i in instrs]

    if args.output:
        Path(args.output).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    else:
        for line in out_lines:
            print(line)

def cmd_dump(args: argparse.Namespace) -> None:
    data = Path(args.file).read_bytes()
    origin = int(args.origin, 16)
    start = int(args.start, 16)
    end   = int(args.end, 16)

    ofs_start = start - origin
    ofs_end   = min(end - origin, len(data))

    addr = start
    idx  = ofs_start
    while idx < ofs_end:
        chunk = data[idx: idx+16]
        hexs = " ".join(f"{b:02X}" for b in chunk)
        print(f"{bit16hex(addr)[1:]}  {hexs}")
        addr += 16
        idx  += 16

def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="m6809disa")
    sub = p.add_subparsers(dest="cmd", required=True)

    # disasm
    p_dis = sub.add_parser("disasm", help="disassemble a binary")
    p_dis.add_argument("file")
    p_dis.add_argument("--origin", default="C000", help="base load address (hex)")
    p_dis.add_argument("--start",  default="C000", help="start disassembly at (hex)")
    p_dis.add_argument("--end",    default="CFFF", help="end disassembly at (hex)")
    p_dis.add_argument(
        "--edtasm",
        action="store_true",
        help="Use EDTASM+ aware labeling/profile",
    )
    p_dis.add_argument("-o", "--output", help="write listing to file")
    p_dis.set_defaults(func=cmd_disasm)
    

    # dump
    p_dump = sub.add_parser("dump", help="hex dump")
    p_dump.add_argument("file")
    p_dump.add_argument("--origin", default="C000")
    p_dump.add_argument("--start",  default="C000")
    p_dump.add_argument("--end",    default="C0FF")
    p_dump.set_defaults(func=cmd_dump)

    args = p.parse_args(argv)
    args.func(args)

if __name__ == "__main__":
    main()