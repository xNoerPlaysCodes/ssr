#!/usr/bin/env python3

import argparse

universal_counter = 0

eval_safe_globals = {"__builtins__": {}}


def error(src: str, message: str, line_number: int = None) -> None:
    if line_number is not None:
        print(f"[{src}] Error at line {line_number}: {message}")
    else:
        print(f"[{src}] Error: {message}")
    print("Cannot continue")
    exit(1)


def warning(src: str, message: str, line_number: int = None) -> None:
    if line_number is not None:
        print(f"[{src}] Warning at line {line_number}: {message}")
    else:
        print(f"[{src}] Warning: {message}")


def try_int(v) -> int:
    try:
        return int(v)
    except ValueError:
        error("InputValidator", f"Failed to cast {v} to an integer equivalent")


class Encoder:
    def fits_u8(n):
        return 0 <= n <= 255

    def fits_i8(n):
        return -128 <= n <= 127

    def fits_u16(n):
        return 0 <= n <= 65535

    def fits_i16(n):
        return -32768 <= n <= 32767

    def fits_u32(n):
        return 0 <= n <= 4294967295

    def fits_i32(n):
        return -2147483648 <= n <= 2147483647

    def fits_u64(n):
        return 0 <= n <= 18446744073709551615

    def fits_i64(n):
        return -9223372036854775808 <= n <= 9223372036854775807

    def imm_width(n):
        if Encoder.fits_i8(n) or Encoder.fits_u8(n):
            return 1
        elif Encoder.fits_i16(n) or Encoder.fits_u16(n):
            return 2
        elif Encoder.fits_i32(n) or Encoder.fits_u32(n):
            return 4
        elif Encoder.fits_i64(n) or Encoder.fits_u64(n):
            return 8
        else:
            error("Encoder", f"Immediate {n} is out of range for any any integer type")

    def encode_normal(mnemonic: str) -> list[int] | None:
        match mnemonic:
            case "nop":
                return [0x00]
            case "(RESERVED)":
                return [0x01]
            case "(RESERVED)":
                return [0x02]
            case "swwdsz":
                return [0x03]
            case "add":
                return [0x04]
            case "addo":
                return [0x05]
            case "sub":
                return [0x06]
            case "subo":
                return [0x07]
            case "mul":
                return [0x08]
            case "mulo":
                return [0x09]
            case "div":
                return [0x0A]
            case "divo":
                return [0x0B]
            case "cpy":
                return [0x0C]
            case "clrcmp":
                return [0x0D]
            case "cmpeq":
                return [0x0E]
            case "cmpneq":
                return [0x0F]
            case "cmpgr":
                return [0x10]
            case "cmpls":
                return [0x11]
            case "cmpgreq":
                return [0x12]
            case "cmplseq":
                return [0x13]
            case "b":
                return [0x14]
            case "beq":
                return [0x15]
            case "bneq":
                return [0x16]
            case "bgr":
                return [0x17]
            case "bls":
                return [0x18]
            case "bgreq":
                return [0x19]
            case "blseq":
                return [0x1A]
            case "and":
                return [0x1B]
            case "or":
                return [0x1C]
            case "xor":
                return [0x1D]
            case "neg":
                return [0x1E]
            case "sll":
                return [0x1F]
            case "srl":
                return [0x20]
            case "sra":
                return [0x21]
            case "push":
                return [0x22]
            case "pop":
                return [0x23]
            case "bl":
                return [0x24]
            case "swpl":
                return [0x25]
            case "swupl":
                return [0x26]
            case "ld8":
                return [0x27]
            case "ld16":
                return [0x28]
            case "ld32":
                return [0x29]
            case "ld64":
                return [0x2A]
            case "sext":
                return [0x2B]
            case "svrg":
                return [0x2C]
            case "xchgsel":
                return [0x2D]
            case "xchg":
                return [0x2E]
            case "sis":
                return [0x2F]
            case "out8":
                return [0x30]
            case "out16":
                return [0x31]
            case "out32":
                return [0x32]
            case "out64":
                return [0x33]
            case "in8":
                return [0x34]
            case "in16":
                return [0x35]
            case "in32":
                return [0x36]
            case "in64":
                return [0x37]
            case "inc":
                return [0x38]
            case "dec":
                return [0x39]
            case "st8":
                return [0x3A]
            case "st16":
                return [0x3B]
            case "st32":
                return [0x3C]
            case "st64":
                return [0x3D]
        return None

    def is_normal(mnemonic: str) -> bool:
        return Encoder.encode_normal(mnemonic) is not None

    def encode_special(
        word_sz: int,
        arg_number: int,
        register: int = None,
        regwidth: int = None,
        immediate: int = None,
        force_imm_repr_bit: bool = None
    ) -> list[int]:
        if word_sz not in [32, 64]:
            error("Encoder", "Word Size must be 32-bit or 64-bit")
        if arg_number not in [0, 1]:
            error("Encoder", f"sel.{arg_number} can only be sel.0/sel.1")

        ret_val: list[int] = []

        if word_sz == 32:
            if register is not None and register > 63:
                error("Encoder", "'register' field cannot be >63 in 32-bit mode")
        else:
            if register is not None and register > 31:
                error("Encoder", "'register' field cannot be >31 in 64-bit mode")

        if register is None and immediate is None:
            error("Encoder", f"Atleast one field must be specified to be used in the RIMM byte in sel.{arg_number}")

        opcode = 0xFC

        if arg_number == 1:
            opcode |= (1 << 1)

        if immediate is not None:
            opcode |= (1 << 0)

        ret_val.append(opcode)

        if register is not None:
            regselect_byte = 0
            regselect_byte |= register
            width = 0
            if word_sz == 64:
                match regwidth:
                    case 64:
                        width = 0
                    case 32:
                        width = 1
                    case 16:
                        width = 2
                    case 8:
                        width = 3
            elif word_sz == 32:
                match regwidth:
                    case 32:
                        width = 0
                    case 16:
                        width = 1
                    case 8:
                        width = 2
            regselect_byte |= (width << 6)
            ret_val.append(regselect_byte)
        elif immediate is not None:
            immwidth_byte = 0
            immediate_width = Encoder.imm_width(immediate)
            unsigned_value = immediate & ((1 << 8*immediate_width) - 1)

            if immediate < 0:
                immwidth_byte |= (1 << 7)

            if force_imm_repr_bit is not None:
                if force_imm_repr_bit:
                    immwidth_byte |= (1 << 7)
                else:
                    immwidth_byte &= ~(1 << 7)

            immwidth_byte |= immediate_width

            ret_val.append(immwidth_byte)

            for b in list(bytearray(unsigned_value.to_bytes(immediate_width, byteorder="little", signed=False))):
                ret_val.append(b)

        return ret_val


class Assembler:
    class Label:
        offset: int
        name: str

        def __init__(self, offset, name):
            self.offset = offset
            self.name = name

        def __add__(self, x: int):
            return Assembler.Label(self.offset + x, self.name)

        def __sub__(self, x: int):
            return Assembler.Label(self.offset - x, self.name)

        def __repr__(self):
            return f"Assembler.Label(offset=({self.offset}), name='{self.name}')"

    code: str
    code_lines: list[int]
    ptr: int
    active_label: str
    output: dict[str, list[int]]
    word_size: int
    origin: int
    line_number: int
    macros: dict[str, str]

    def error(self, src: str, message: str) -> None:
        print(f"[{src}] Error at line {self.line_number}: {message}")
        print("Cannot continue")
        exit(1)

    def warning(self, src: str, message: str) -> None:
        print(f"[{src}] Warning at line {self.line_number}: {message}")

    def _asm_off(self, label: str = None):
        if label is None:
            self.error("Assembler", "No arguments provided to pseudo-function 'off'")
        return Assembler.Label(0, label)

    def _asm_imm(self, imm=None):
        if imm is None:
            self.error("Assembler", "No arguments provided to pseudo-function 'imm'")
        return imm

    def _asm_abs(self, label: str = None):
        self.error("Assembler", "Unimplemented: Absolute Addresses")

    def clean_line(raw_line: str) -> str:
        line = ""
        for c in raw_line:
            if c == ';':
                break
            line += c
        return line.strip()

    def assemble(self, code: str, lines: list[str]) -> dict[str, list[int]]:
        self.code = code
        self.ptr = 0
        self.active_label = "__SSRASM_NoLabelCode"
        self.output = {
            self.active_label: []
        }
        self.code_lines = lines
        self.word_size = 0
        self.origin = 0
        self.line_number = 0

        register32_alias_map = {
            "sp": 31,
            "lr": 30,
            'a0': 1,
            'a1': 2,
            'a2': 3,
            'a3': 4,
            'a4': 5,
            'a5': 6,
            'a6': 7,
            'a7': 8,
            'a8': 9,
            'a9': 10,
            'a10': 11,
            'a11': 12,
            'a12': 13,
            'a13': 14,
            'a14': 15,
            'a15': 16,
            'vret': 16,
            's0': 17,
            's1': 18,
            's2': 19,
            's3': 20,
            's4': 21,
            's5': 22,
            's6': 23,
            's7': 24,
            's8': 25,
            's9': 26,
            's10': 27,
            's11': 28,
            's12': 29,
            'sysid': 28,
            'gp': 29,
            's13': 32,
            's14': 33,
            's15': 34,
            't0': 35,
            't1': 36,
            't2': 37,
            't3': 38,
            't4': 39,
            't5': 40,
            't6': 41,
            't7': 42,
            't8': 43,
            't9': 44,
            't10': 45,
            't11': 46,
            't12': 47,
            't13': 48,
            't14': 49,
            't15': 50,
        }

        register64_alias_map = {
            "sp": 31,
            "lr": 30,
            'a0': 1,
            'a1': 2,
            'a2': 3,
            'a3': 4,
            'a4': 5,
            'a5': 6,
            'a6': 7,
            'a7': 8,
            's0': 9,
            's1': 10,
            's2': 11,
            's3': 12,
            's4': 13,
            's5': 14,
            's6': 15,
            's7': 16,
            'vret': 8,
            'gp': 29,
            'sysid': 28,
            't0': 17,
            't1': 18,
            't2': 19,
            't3': 20,
            't4': 21,
            't5': 22,
            't6': 23,
            't7': 24,
        }

        # [int, int]: [reg, width]
        def parse_register(reg) -> tuple[int, int]:
            """
            r[n](w)   OR
            [name](w)

            [] = required (variable)
            () = optional

            1:
            n = only when not using an alias (i.e. name == r)
            w = width:
                b = 8,
                w = 16,
                d = 32,
                q = 64
            r is constant, it'll be r always
            n is register number

            if cpu.wordsize = 32:
                no need for d suffix, q impossible
            elif cpu.word_size = 64:
                no need for q suffix
            """
            register_aliases = []
            for name, _ in register32_alias_map.items():
                register_aliases.append(name)
            widths = {
                'b': 8,
                'w': 16,
                'd': 32,
                'q': 64
            }
            accum = ""
            reg_name = ""
            for c in reg:
                accum += c
                if accum in register_aliases or accum == 'r':
                    reg_name = accum
                    break
            if reg_name == 'r':
                try:
                    reg_number = int(reg[1:])
                    return [reg_number, self.word_size]
                except ValueError:
                    reg_width = reg[-1:]
                    reg_number = try_int(reg[1:][:-1])
                    if reg_width not in widths:
                        self.error("Assembler", f"Unrecognized register suffix: {reg_width}")
                    return [reg_number, widths[reg_width]]
            else:
                width = reg[len(reg_name):]
                if width == '':
                    if self.word_size == 64:
                        width = 'q'
                    else:
                        width = 'd'
                if width not in widths:
                    self.error("Assembler", f"Unknown width: {width}")
                if self.word_size == 32:
                    return [register32_alias_map[reg_name], widths[width]]
                elif self.word_size == 64:
                    return [register64_alias_map[reg_name], widths[width]]

        current_address = 0

        # Label Scan Pass
        for raw_line in self.code_lines:
            line = Assembler.clean_line(raw_line)
            if line == "":
                continue
            if not line.endswith(":"):
                continue
            self.output[line[:-1]] = []

        # Parsing Pass
        for raw_line in self.code_lines:
            self.line_number += 1
            line = Assembler.clean_line(raw_line)
            if line == "":
                continue
            line = line.replace("$$", str(self.origin))
            line = line.replace("$", str(current_address))
            for macro, value in self.macros.items():
                line = line.replace(macro, value)
            if line.startswith("@"):
                line = line.lstrip('@')
                parts = line.split('=')
                if len(parts) > 2:
                    self.error("Assembler", "@Directives must have no value, or at most one value")
                key = parts[0].strip()
                value = None
                if len(parts) == 2:
                    value = parts[1]
                if key == "WordSize":
                    if value is None:
                        self.error("Assembler", f"@{key} expects a value")
                    self.word_size = try_int(value)
                elif key == "PadForBytes":
                    if value is None:
                        self.error("Assembler", f"@{key} expects a value")
                    # Evaluate expression
                    n_bytes = eval(value, eval_safe_globals)
                    for _ in range(0, n_bytes):
                        self.output[self.active_label].append(0)
                    current_address += n_bytes
                elif key == "PadToAddress":
                    if value is None:
                        self.error("Assembler", f"@{key} expects a value")
                    final_address = eval(value, eval_safe_globals)
                    cur_address_abs = self.origin + current_address
                    if final_address <= cur_address_abs:
                        self.error("Assembler", f"Target address (lower || eq) offset (0x{final_address:X} <= 0x{cur_address_abs:X})")
                    n_bytes = final_address - cur_address_abs
                    for _ in range(0, n_bytes):
                        self.output[self.active_label].append(0)
                    current_address = final_address - self.origin
                elif key == "Origin":
                    if value is None:
                        self.error("Assembler", f"@{key} expects a value")
                    self.origin = eval(value, eval_safe_globals)
                elif key == "DbgLogExpression":
                    if value is None:
                        self.error("Assembler", f"@{key} expects a value")
                    print(f"{eval(value, eval_safe_globals)}")
                elif key == "Define":
                    if value is None:
                        self.error("Assembler", f"@{key} expects a value")
                    parts = value.split(" ")
                    if len(parts) < 2:
                        self.error("Assembler", f"@{key} expects value to have an identifier with followed by a space then a value")
                    name = parts[0]
                    replace_with = value[(len(parts)+1):]
                    self.macros[name] = eval(replace_with, eval_safe_globals)
                else:
                    value_str = ""
                    if value is not None:
                        value_str = f" {value}"
                    self.error("Assembler", f"Unrecognized Directive: {key}{value_str}")
                continue
            if line.endswith(":"):
                self.active_label = line[:-1]
                continue
            dat = []
            if Encoder.is_normal(line):
                dat = Encoder.encode_normal(line)
            else:
                if line.startswith("select."):
                    self.warning("Assembler", "Proper mnemonic for select.N is sel.N")
                    line = line.replace("select.", "sel.")
                if line.startswith("sel."):
                    arg_number = try_int(line[4])
                    parts = line.split(' ')
                    if "(" in line and ")" in line:
                        args = line[5:]
                        args = args.replace("imm(", "self._asm_imm(").replace("off(", "self._asm_off(").replace("abs(", "self._asm_abs(")
                        label_inst: None
                        try:
                            labels = {
                                "self": self
                            }
                            for name, _ in self.output.items():
                                labels[name] = name
                            label_inst = eval(args, eval_safe_globals, labels)
                        except NameError:
                            self.error("Assembler", "Label name not parsable, use like off(LabelName)")
                        dat = Encoder.encode_special(self.word_size, arg_number, immediate=0, force_imm_repr_bit=1)
                        dat[2] = label_inst
                    else:
                        # [int, int]: [reg, width]
                        register: tuple[int, int] = parse_register(parts[1])
                        if register[1] > self.word_size:
                            self.error("Assembler", f"Register width {register[1]} bits is greater than Word Size {self.word_size} bits")
                        dat = Encoder.encode_special(self.word_size, arg_number, register[0], register[1])
                else:
                    self.error("Assembler", f"Unknown mnemonic: {line}")
            for b in dat:
                self.output[self.active_label].append(b)
            current_address += len(dat)

        offset_table = {}

        accum = 0

        for label, instructions in self.output.items():
            offset_table[label] = accum
            accum += len(instructions)

        self.line_number = -1
        # Label Resolution Pass
        for _, instructions in self.output.items():
            ptr = 0
            while ptr < len(instructions):
                byte = instructions[ptr]
                if isinstance(byte, Assembler.Label):
                    label: Assembler.Label = byte
                    if label.name not in offset_table:
                        self.error("Assembler", f"Label not found: {label.name}")
                    label_dist = (offset_table[label.name] - ptr - 3 + label.offset)
                    instructions[ptr] = label_dist
                ptr += 1

        # print(offset_table)

        # ptr = 0
        # for label, instructions in self.output.items():
        #     for b in instructions:
        #         if isinstance(b, str):
        #             parts = b.split("|")
        #             arg_number = try_int(parts[1])
        #             distance = offset_table[parts[2]] - ptr
        #             instructions[ptr:ptr] = Encoder.encode_special(self.word_size, arg_number, immediate=distance)
        #         ptr += 1

        return self.output


def main() -> None:
    parser = argparse.ArgumentParser(description="SSR-ASM")
    parser.add_argument("input", help="Input file")
    parser.add_argument("-o", "--output", default="a.out", help="Output file")
    parser.add_argument("-d", "--dump", default=False, action="store_true")

    args = parser.parse_args()

    assembler = Assembler()
    file_content = ""
    file_lines = []
    with open(args.input, "r") as file:
        file_content = file.read()
        file.seek(0)
        file_lines = file.readlines()
        for i in range(0, len(file_lines)):
            file_lines[i] = file_lines[i].strip()

    output = assembler.assemble(file_content, file_lines)
    raw_bytes: bytearray = bytearray()

    for _, v in output.items():
        for i in v:
            raw_bytes.append(i & 0xFF)

    with open(args.output, "wb") as file:
        file.write(bytes(raw_bytes))

    print(f"Assembled into {len(raw_bytes)} bytes")

    if args.dump:
        s = ""
        for b in list(raw_bytes):
            s += f"{b:02X} "
        print(s.rstrip())


if __name__ == "__main__":
    main()
