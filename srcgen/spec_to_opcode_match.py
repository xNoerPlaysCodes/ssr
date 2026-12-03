#!/usr/bin/env python3
"""Generate opcode tables from the NORMAL instruction table in spec/SPEC.md.

    python srcgen/spec_to_opcode_match.py            # print include/ssr/hardware/instruction/list.h
    python srcgen/spec_to_opcode_match.py --python   # print the OPCODES dict for the assembler
    python srcgen/spec_to_opcode_match.py --check    # exit 1 if list.h is out of date
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec" / "SPEC.md"
LIST_H = ROOT / "include" / "ssr" / "hardware" / "instruction" / "list.h"

ROW_RE = re.compile(r"^\|(?P<mnemonic>[^|]+)\|[^|]*\|[^|]*\|x(?P<opcode>[0-9A-Fa-f]{2})\|$")

HEADER = """\
// X-macro list of every NORMAL instruction, ordered by opcode.
// X(name, opcode, flags)
//   flags: SSR_F_NONE, SSR_F_PRIV (requires PLB unset), SSR_F_64 (requires WDSZ == 64)
// Keep in sync with the opcode table in spec/SPEC.md (see srcgen/spec_to_opcode_match.py).
"""


def parse_spec() -> list[tuple[str, int, bool, bool]]:
    """Return (name, opcode, privileged, only_64) for each row of the NORMAL table."""
    rows = []
    reserved = 0
    for line in SPEC.read_text(encoding="utf-8").splitlines():
        match = ROW_RE.match(line.strip())
        if not match:
            continue
        raw = match.group("mnemonic").strip()
        opcode = int(match.group("opcode"), 16)
        if raw == "(RESERVED)":
            reserved += 1
            rows.append((f"reserved{reserved}", opcode, False, False))
            continue
        rows.append((raw.strip("*^"), opcode, "*" in raw, "^" in raw))
    return rows


def render_list_h(rows) -> str:
    lines = [HEADER]
    width = max(len(name) for name, *_ in rows) + 1
    for name, opcode, privileged, only_64 in rows:
        flags = " | ".join(f for f, on in (("SSR_F_PRIV", privileged), ("SSR_F_64", only_64)) if on) or "SSR_F_NONE"
        lines.append(f"X({(name + ',').ljust(width)} 0x{opcode:02X}, {flags})\n")
    return "".join(lines)


def render_python(rows) -> str:
    body = "".join(f'    "{name}": 0x{opcode:02X},\n' for name, opcode, *_ in rows if not name.startswith("reserved"))
    return "OPCODES = {\n" + body + "}\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--python", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    rows = parse_spec()
    if args.check:
        if LIST_H.read_text(encoding="utf-8") != render_list_h(rows):
            print(f"{LIST_H} is out of date with {SPEC}", file=sys.stderr)
            return 1
        return 0
    sys.stdout.write(render_python(rows) if args.python else render_list_h(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
