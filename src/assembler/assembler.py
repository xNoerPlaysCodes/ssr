#!/usr/bin/env python3
"""SSR-ASM: assembler for the SSR architecture (see spec/SPEC.md)."""

import argparse
import re
import sys

# Expressions are evaluated with Python's eval() and no builtins. This is NOT a
# sandbox: only assemble sources you trust.
EVAL_GLOBALS = {"__builtins__": {}}


class AssemblerError(Exception):
    pass


def error(src: str, message: str, line_number: int | None = None):
    where = f" at line {line_number}" if line_number is not None else ""
    raise AssemblerError(f"[{src}] Error{where}: {message}")


def warning(src: str, message: str, line_number: int | None = None) -> None:
    where = f" at line {line_number}" if line_number is not None else ""
    print(f"[{src}] Warning{where}: {message}", file=sys.stderr)


def try_int(v) -> int:
    try:
        return int(str(v).strip(), 0)
    except ValueError:
        error("InputValidator", f"Failed to cast '{v}' to an integer")


# NORMAL instructions; keep in sync with spec/SPEC.md and include/ssr/hardware/instruction/list.h
OPCODES: dict[str, int] = {
    "nop": 0x00,
    "swwdsz": 0x03,
    "add": 0x04, "addo": 0x05, "sub": 0x06, "subo": 0x07,
    "mul": 0x08, "mulo": 0x09, "div": 0x0A, "divo": 0x0B,
    "cpy": 0x0C, "clrcmp": 0x0D,
    "cmpeq": 0x0E, "cmpneq": 0x0F, "cmpgr": 0x10, "cmpls": 0x11, "cmpgreq": 0x12, "cmplseq": 0x13,
    "b": 0x14, "beq": 0x15, "bneq": 0x16, "bgr": 0x17, "bls": 0x18, "bgreq": 0x19, "blseq": 0x1A,
    "and": 0x1B, "or": 0x1C, "xor": 0x1D, "neg": 0x1E,
    "sll": 0x1F, "srl": 0x20, "sra": 0x21,
    "push": 0x22, "pop": 0x23,
    "bl": 0x24,
    "swpl": 0x25, "swupl": 0x26,
    "ld8": 0x27, "ld16": 0x28, "ld32": 0x29, "ld64": 0x2A,
    "sext": 0x2B, "svrg": 0x2C, "xchgsel": 0x2D, "xchg": 0x2E, "sis": 0x2F,
    "out8": 0x30, "out16": 0x31, "out32": 0x32, "out64": 0x33,
    "in8": 0x34, "in16": 0x35, "in32": 0x36, "in64": 0x37,
    "inc": 0x38, "dec": 0x39,
    "st8": 0x3A, "st16": 0x3B, "st32": 0x3C, "st64": 0x3D,
}

# Instructions that only exist in 64-bit mode
ONLY_64 = {"ld64", "st64", "out64", "in64"}

REGISTER32_ALIASES = {
    "sp": 31, "lr": 30,
    **{f"a{i}": 1 + i for i in range(16)},
    "vret": 16,
    **{f"s{i}": 17 + i for i in range(13)},
    "sysid": 28, "gp": 29,
    "s13": 32, "s14": 33, "s15": 34,
    **{f"t{i}": 35 + i for i in range(16)},
}

REGISTER64_ALIASES = {
    "sp": 31, "lr": 30,
    **{f"a{i}": 1 + i for i in range(8)},
    "vret": 8,
    **{f"s{i}": 9 + i for i in range(8)},
    **{f"t{i}": 17 + i for i in range(8)},
    "sysid": 28, "gp": 29,
}

WIDTH_SUFFIXES = {"b": 8, "w": 16, "d": 32, "q": 64}

# REGSELECT width codes per word size
WIDTH_CODES = {
    64: {64: 0, 32: 1, 16: 2, 8: 3},
    32: {32: 0, 16: 1, 8: 2},
}

REGISTER_RE = re.compile(r"^(?:r(?P<num>\d+)|(?P<alias>[a-z]+\d*))(?P<width>[bwdq])?$")


class Encoder:
    @staticmethod
    def imm_width(n: int) -> int:
        for width in (1, 2, 4, 8):
            bits = 8 * width
            if -(1 << (bits - 1)) <= n < (1 << bits):
                return width
        error("Encoder", f"Immediate {n} is out of range for any integer type")

    @staticmethod
    def encode_normal(mnemonic: str) -> list[int] | None:
        opcode = OPCODES.get(mnemonic)
        return None if opcode is None else [opcode]

    @staticmethod
    def is_normal(mnemonic: str) -> bool:
        return mnemonic in OPCODES

    @staticmethod
    def encode_special(
        word_sz: int,
        arg_number: int,
        register: int | None = None,
        regwidth: int | None = None,
        immediate: int | None = None,
        force_imm_repr_bit: bool | None = None,
        force_imm_width: int | None = None,
    ) -> list[int]:
        if word_sz not in (32, 64):
            error("Encoder", "Word Size must be 32 or 64 (set it with @WordSize)")
        if arg_number not in (0, 1):
            error("Encoder", f"sel.{arg_number} can only be sel.0/sel.1")
        if register is None and immediate is None:
            error("Encoder", f"A register or an immediate must be given to sel.{arg_number}")

        max_register = 63 if word_sz == 32 else 31
        if register is not None and not 0 <= register <= max_register:
            error("Encoder", f"Register r{register} does not exist in {word_sz}-bit mode (max r{max_register})")

        opcode = 0xFC
        if arg_number == 1:
            opcode |= 1 << 1
        if register is None:
            opcode |= 1 << 0

        if register is not None:
            if regwidth is None:
                regwidth = word_sz
            codes = WIDTH_CODES[word_sz]
            if regwidth not in codes:
                error("Encoder", f"Register width {regwidth} is not valid in {word_sz}-bit mode")
            return [opcode, (codes[regwidth] << 6) | register]

        width = force_imm_width or Encoder.imm_width(immediate)
        signed = immediate < 0 if force_imm_repr_bit is None else force_imm_repr_bit
        immwidth_byte = width | (0x80 if signed else 0)
        value = immediate & ((1 << (8 * width)) - 1)
        return [opcode, immwidth_byte, *value.to_bytes(width, byteorder="little")]


class Assembler:
    class Label:
        """A reference to a label (or an absolute address), resolved after layout.

        `off(L)` evaluates to L - A, where A is the address right after the sel instruction
        holding it (i.e. the address of the following branch instruction).
        """

        def __init__(self, offset: int, name: str | int):
            self.offset = offset
            self.name = name

        def __add__(self, x: int):
            return Assembler.Label(self.offset + x, self.name)

        __radd__ = __add__

        def __sub__(self, x: int):
            return Assembler.Label(self.offset - x, self.name)

        def __repr__(self):
            return f"Assembler.Label(offset=({self.offset}), name={self.name!r})"

    def __init__(self):
        self.macros: dict[str, str] = {}
        self.line_number = 0

    def error(self, src: str, message: str):
        error(src, message, self.line_number)

    def warning(self, src: str, message: str) -> None:
        warning(src, message, self.line_number)

    def _asm_off(self, label: str | int | None = None):
        if label is None:
            self.error("Assembler", "No arguments provided to pseudo-function 'off'")
        return Assembler.Label(0, label)

    def _asm_imm(self, imm=None):
        if imm is None:
            self.error("Assembler", "No arguments provided to pseudo-function 'imm'")
        return imm

    def _asm_abs(self, label: str | None = None):
        self.error("Assembler", "Unimplemented: Absolute Addresses")

    @staticmethod
    def clean_line(raw_line: str) -> str:
        return raw_line.split(";", 1)[0].strip()

    def evaluate(self, expression: str, names: dict | None = None):
        try:
            return eval(expression, EVAL_GLOBALS, names or {})
        except AssemblerError:
            raise
        except NameError as e:
            self.error("Assembler", f"Unknown name in expression '{expression.strip()}': {e}")
        except Exception as e:
            self.error("Assembler", f"Could not evaluate '{expression.strip()}': {e}")

    def parse_register(self, token: str) -> tuple[int, int]:
        """Parse `r<n>[w]` or `<alias>[w]`, where w is one of b/w/d/q. Returns (register, width)."""
        aliases = REGISTER64_ALIASES if self.word_size == 64 else REGISTER32_ALIASES
        match = REGISTER_RE.match(token.lower())
        name = token.lower()
        width_suffix = None
        if match:
            width_suffix = match.group("width")
            if match.group("num") is not None:
                number = int(match.group("num"))
                return number, WIDTH_SUFFIXES[width_suffix] if width_suffix else self.word_size
            name = match.group("alias")
            # The alias pattern may have swallowed a width suffix (e.g. "sysidb" -> alias "sysidb")
            if name not in aliases and name[:-1] in aliases and name[-1] in WIDTH_SUFFIXES and width_suffix is None:
                name, width_suffix = name[:-1], name[-1]
        if name not in aliases:
            self.error("Assembler", f"Unknown register '{token}' in {self.word_size}-bit mode")
        return aliases[name], WIDTH_SUFFIXES[width_suffix] if width_suffix else self.word_size

    def apply_macros(self, line: str) -> str:
        for macro, value in self.macros.items():
            line = re.sub(rf"(?<![\w.]){re.escape(macro)}(?!\w)", value, line)
        return line

    def directive(self, line: str, current_address: int) -> None:
        key, sep, value = line[1:].partition("=")
        key = key.strip()
        value = value.strip() if sep else None

        def need_value():
            if not value:
                self.error("Assembler", f"@{key} expects a value")

        if key == "WordSize":
            need_value()
            self.word_size = try_int(value)
            if self.word_size not in (32, 64):
                self.error("Assembler", "@WordSize must be 32 or 64")
        elif key == "PadForBytes":
            need_value()
            n_bytes = self.evaluate(value)
            if not isinstance(n_bytes, int) or n_bytes < 0:
                self.error("Assembler", f"@PadForBytes needs a non-negative integer, got {n_bytes!r}")
            self.output.extend([0] * n_bytes)
        elif key == "PadToAddress":
            need_value()
            final_address = self.evaluate(value)
            cur_address_abs = self.origin + current_address
            if final_address < cur_address_abs:
                self.error("Assembler", f"Target address 0x{final_address:X} is below the current address 0x{cur_address_abs:X}")
            self.output.extend([0] * (final_address - cur_address_abs))
        elif key == "Origin":
            need_value()
            self.origin = self.evaluate(value)
        elif key == "DbgLogExpression":
            need_value()
            print(f"{self.evaluate(value)}")
        elif key == "Define":
            need_value()
            name, _, expression = value.partition(" ")
            if not expression.strip():
                self.error("Assembler", "@Define expects an identifier followed by a space, then a value")
            self.macros[name] = str(self.evaluate(expression))
        else:
            self.error("Assembler", f"Unrecognized directive: @{line[1:]}")

    def assemble(self, code: str, lines: list[str] | None = None) -> list[int]:
        """Assemble source into a flat list of bytes (the image starts at @Origin)."""
        self.code_lines = lines if lines is not None else code.splitlines()
        self.output: list[int | Assembler.Label] = []
        self.word_size = 0
        self.origin = 0
        self.macros = {}
        self.line_number = 0

        label_addresses: dict[str, int] = {}
        label_names = set()

        # Label scan pass (so labels can be referenced before their definition)
        for self.line_number, raw_line in enumerate(self.code_lines, start=1):
            line = Assembler.clean_line(raw_line)
            if line.endswith(":"):
                name = line[:-1].strip()
                if name in label_names:
                    self.error("Assembler", f"Duplicate label: {name}")
                label_names.add(name)

        # Parsing pass
        for self.line_number, raw_line in enumerate(self.code_lines, start=1):
            line = Assembler.clean_line(raw_line)
            if line == "":
                continue
            current_address = len(self.output)
            line = line.replace("$$", str(self.origin))
            line = line.replace("$", str(current_address))
            line = self.apply_macros(line)

            if line.startswith("@"):
                self.directive(line, current_address)
                continue
            if line.endswith(":"):
                label_addresses[line[:-1].strip()] = current_address
                continue

            mnemonic = line.lower()
            if Encoder.is_normal(mnemonic):
                if mnemonic in ONLY_64 and self.word_size == 32:
                    self.error("Assembler", f"'{mnemonic}' is only available in 64-bit mode")
                self.output.extend(Encoder.encode_normal(mnemonic))
                continue

            if line.startswith("select."):
                self.warning("Assembler", "Proper mnemonic for select.N is sel.N")
                line = "sel." + line[len("select."):]
            if not line.startswith("sel."):
                self.error("Assembler", f"Unknown mnemonic: {line}")

            head, _, operand = line.partition(" ")
            arg_number = try_int(head[4:])
            operand = operand.strip()
            if not operand:
                self.error("Assembler", f"{head} expects an operand")

            if "(" in operand or re.fullmatch(r"-?(0[xX][0-9a-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|[0-9_]+)", operand):
                # Immediate expression
                expression = operand.replace("imm(", "self._asm_imm(").replace("off(", "self._asm_off(").replace("abs(", "self._asm_abs(")
                names = {name: name for name in label_names}
                names["self"] = self
                value = self.evaluate(expression, names)
                if isinstance(value, Assembler.Label):
                    # Placeholder: 1-byte signed relative offset, patched after layout
                    data = Encoder.encode_special(self.word_size, arg_number, immediate=0, force_imm_repr_bit=True, force_imm_width=1)
                    data[2] = (value, self.line_number)
                elif isinstance(value, int):
                    data = Encoder.encode_special(self.word_size, arg_number, immediate=value)
                else:
                    self.error("Assembler", f"Immediate must be an integer or a label offset, got {value!r}")
            else:
                register, width = self.parse_register(operand)
                if width > self.word_size:
                    self.error("Assembler", f"Register width {width} bits is greater than Word Size {self.word_size} bits")
                data = Encoder.encode_special(self.word_size, arg_number, register, width)
            self.output.extend(data)

        # Label resolution pass
        for position, item in enumerate(self.output):
            if not isinstance(item, tuple):
                continue
            label, self.line_number = item
            if isinstance(label.name, int):
                target = label.name
            elif label.name in label_addresses:
                target = label_addresses[label.name]
            else:
                self.error("Assembler", f"Label not found: {label.name}")
            # Relative to the address right after the sel instruction (position is its last byte)
            distance = target - (position + 1) + label.offset
            if not -128 <= distance <= 127:
                self.error("Assembler", f"Offset to '{label.name}' ({distance}) does not fit in a signed byte")
            self.output[position] = distance & 0xFF

        return self.output


def main() -> int:
    parser = argparse.ArgumentParser(description="SSR-ASM")
    parser.add_argument("input", help="Input file")
    parser.add_argument("-o", "--output", default="a.out", help="Output file")
    parser.add_argument("-d", "--dump", default=False, action="store_true", help="Print the assembled bytes as hex")

    args = parser.parse_args()

    with open(args.input, "r", encoding="utf-8") as file:
        file_content = file.read()

    try:
        output = Assembler().assemble(file_content)
    except AssemblerError as e:
        print(e, file=sys.stderr)
        print("Cannot continue", file=sys.stderr)
        return 1

    raw_bytes = bytes(b & 0xFF for b in output)
    with open(args.output, "wb") as file:
        file.write(raw_bytes)

    print(f"Assembled into {len(raw_bytes)} bytes")
    if args.dump:
        print(" ".join(f"{b:02X}" for b in raw_bytes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
