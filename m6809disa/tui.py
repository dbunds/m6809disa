# m6809disa/tui.py

import curses
from pathlib import Path
from typing import List

from .core import Disassembler6809
from .formatter import format_classic

def _run(screen, lines: List[str]) -> None:
    curses.curs_set(0)
    max_y, max_x = screen.getmaxyx()
    top = 0

    while True:
        screen.erase()
        for i in range(max_y - 1):
            li = top + i
            if 0 <= li < len(lines):
                screen.addnstr(i, 0, lines[li], max_x - 1)
        status = f"m6809disa TUI  top={top}  lines={len(lines)}  (q=quit)"
        screen.addnstr(max_y-1, 0, status.ljust(max_x-1), max_x-1)
        screen.refresh()

        ch = screen.getch()
        if ch in (ord('q'), ord('Q')):
            break
        elif ch in (curses.KEY_DOWN, ord('j')):
            if top < len(lines) - 1:
                top += 1
        elif ch in (curses.KEY_UP, ord('k')):
            if top > 0:
                top -= 1
        elif ch in (curses.KEY_NPAGE, ):
            top = min(top + (max_y - 2), len(lines) - 1)
        elif ch in (curses.KEY_PPAGE, ):
            top = max(top - (max_y - 2), 0)

def main(file: str, origin="C000", start="C000", end="CFFF") -> None:
    data = Path(file).read_bytes()
    o = int(origin, 16)
    s = int(start, 16)
    e = int(end, 16)

    disa = Disassembler6809(data, origin=o)
    instrs = disa.disassemble_range(s, e)
    lines = [format_classic(i) for i in instrs]

    curses.wrapper(_run, lines)

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python -m m6809disa.tui <file> [origin] [start] [end]")
        raise SystemExit(1)
    main(*sys.argv[1:])