#!/usr/bin/env python3

import argparse
import sys
import struct
from pathlib import Path
import colorama

eval_safe_globals = {"__builtins__": {}}
errors = 0
file_name = ""

# Instructions and their respective indices in their index field

# Immediate = 0
# Register = 2
# [IDX, args_types...]
INSTRUCTIONS = {
    # R-type: opcode field, args rD, rB, rA
    'add': [2, 2, 2, 2],
    'sub': [3, 2, 2, 2],
    'ldm': [4, 2, 2, 0],        # ldm %rD, [%rB, $off4]
    'and': [5, 2, 2, 2],
    'or':  [6, 2, 2, 2],
    'xor': [7, 2, 2, 2],

    # EXTRA (opcode 000): rD = index, args are rB, rA
    'cmp':  [0, 2, 2],
    'cmpu': [1, 2, 2],
    'je':   [3, 0],             # rB:rA combined into an 8-bit immediate
    'jne':  [4, 0],
    'jgr':  [5, 0],
    'jls':  [6, 0],
    'jge':  [7, 0],
    'jle':  [8, 0],
    'in':   [9, 2, 2],
    'out':  [10, 2, 2],
    'xchg': [11, 2, 2],
    'stm':  [12, 2, 2],         # see note 1
    'sll':  [13, 2, 0],         # see note 2
    'srl':  [14, 2, 0],
    'sra':  [15, 2, 0],

    # EXTRA, rD = 0010: rB = index, arg is rA
    'sextb':  [0, 2],
    'sexth':  [1, 2],
    'jmpr':   [2, 2],
    'jalr':   [3, 2],
    'int':    [4, 2],           # see note 3
    'mtcr0':  [5, 2],
    'mfcr0':  [6, 2],
    'mfssp':  [7, 2],
    'mfexci': [8, 2],
    'mfhi':   [9, 2],
    'mthi':   [10, 2],
    'mflo':   [11, 2],
    'mtlo':   [12, 2],
    'mtksp':  [13, 2],
    'cpuid':  [14, 2],

    # EXTRA, rD = 0010, rB = 1111: rA = index, no args
    'ei':   [0],
    'di':   [1],
    'iret': [2],
    'ret':  [3],
    'halt': [4],
    'nop':  [5],

    # EXTRA2 (opcode 001): rD = index, args are rB, rA
    'modinsbhv': [0, 2, 2],           # operand comes from the #prefix, see note 4
    'not':    [1, 2, 2],
    'neg':    [2, 2, 2],
    'mul':    [3, 2, 2],
    'div':    [4, 2, 2],
    'divu':   [5, 2, 2],
    'clz':    [6, 2, 2],
    'popcnt': [7, 2, 2],
    'sllv':   [8, 2, 2],
    'srlv':   [9, 2, 2],
    'srav':   [10, 2, 2],

    # EXTRA2, rD = 1111: rB = index, arg is rA
    'mtflags': [0, 2],
    'mfflags': [1, 2],
    'mtlr':    [2, 2],          # see note 5
    'mflr':    [3, 2],
    'mtspc':   [4, 2],
    'mfspc':   [5, 2],

    # I-type: opcode field, args register + imm8
    'cpyi0': [0, 2, 0],
    'cpyi1': [1, 2, 0],
    'cpyi2': [2, 2, 0],
    'cpyi3': [3, 2, 0],
    'addi':  [4, 2, 0],
    'cmpi':  [5, 2, 0],

    # Jump offset (I-type): 12-bit offset, no register
    'jmp': [6, 0],
    'jal': [7, 0],
}

REGISTER_ALIAS_MAP = {
    '%a0': 1,
    '%a1': 2,
    '%a2': 3,
    '%a3': 4,
    '%a4': 5,
    '%a5': 6,
    '%vret': 6,
    '%t0': 7,
    '%t1': 8,
    '%t2': 9,
    '%t3': 10,
    '%s0': 11,
    '%s1': 12,
    '%s2': 13,
    '%s3': 14,
    '%sp': 15,
}

PSEUDO_INSTRUCTIONS = {
        'mov': [-1, 2, 2],
        'clr': [-1, 2],
        'li': [-1, 2, 0],
        'push': [-1, 2],
        'pop': [-1, 2]
}


def is_constant_expression(s) -> bool:
    try:
        _ = eval(s, eval_safe_globals)
        return True
    except Exception as e:
        # print("DebugEvalExpr:", e)
        return False


class Token:
    src = ""
    start = 0
    len_ = 0
    line = 0
    type_ = 0

    IDENTIFIER = 1
    LINETERM = 2
    REGISTER = 3
    LABEL_OFF = 4
    LBRACKET = 5
    RBRACKET = 6
    MIB_PREFIX = 7
    CONSTANT = 8
    INSTRUCTION = 9
    PSEUDO_INSTRUCTION = 10
    LABEL_DECL = 11
    UNRESOLVED_CONSTANT = 12
    DIRECTIVE = 13

    def __init__(self, source, start, len_, line, type_):
        self.src = source
        self.start = start
        self.len_ = len_
        self.line = line
        self.type_ = type_

    def type_str(self) -> str:
        match self.type_:
            case Token.IDENTIFIER:
                return "Identifier"
            case Token.LINETERM:
                return "LineTerm"
            case Token.REGISTER:
                return "Register"
            case Token.LABEL_OFF:
                return "LabelOff"
            case Token.LBRACKET:
                return "LeftBracket"
            case Token.RBRACKET:
                return "RightBracket"
            case Token.MIB_PREFIX:
                return "MIBPrefix"
            case Token.CONSTANT:
                return "Constant"
            case Token.INSTRUCTION:
                return "Instruction"
            case Token.PSEUDO_INSTRUCTION:
                return "PseudoInstruction"
            case Token.LABEL_DECL:
                return "LabelDecl"
            case Token.UNRESOLVED_CONSTANT:
                return "UnresolvedConstant"
            case Token.DIRECTIVE:
                return "Directive"
            case _:
                raise RuntimeError("Unknown Token Type!")

    def content(self) -> str:
        return self.src[self.start:self.start + self.len_]

    def is_(self, type_, content=None) -> bool:
        if content is None:
            return self.type_ == type_
        return self.type_ == type_ and self.content() == content

    def __repr__(self) -> str:
        return f"Token({self.type_str()}, {self.line}:{self.start}:{self.len_}:'{self.content()}')"


def error(token: Token, what: str):
    # last_tok_src = tokens[0].src
    # for tok in tokens:
    #     assert tok.src == last_tok_src
    #     last_tok_src = tok.source

    src_strip = token.src.strip()
    line_number_padding = ' ' * (7 - len(str(token.line))) + str(token.line) + ' '
    global file_name
    message = f"""{file_name}:{token.line}:{token.start + 1}: {colorama.Fore.RED}{colorama.Style.BRIGHT}error:{colorama.Style.RESET_ALL} {colorama.Style.BRIGHT}{what}{colorama.Style.RESET_ALL}
{line_number_padding}|   {src_strip}
        |   {colorama.Fore.GREEN}{' ' * (token.start - (len(token.src) - len(src_strip))) + '^' + '~' * (token.len_ - 1)}{colorama.Style.RESET_ALL}
"""
    print(message, file=sys.stderr)
    print("cannot continue, exiting...", file=sys.stderr)
    exit(1)


class Lexer:
    def is_tok_chr(c: str) -> bool:
        return c.isalnum() or c in ["%", "$", "^", "#", ":", "_", ".", '"']

    def lex(code: str, print_out=False) -> list[Token]:
        def strip_line(raw_line: str) -> str:
            line = ""
            for c in raw_line:
                if c == ';':
                    break
                line += c
            return line.strip()

        tokens = []
        line_number = 1
        for raw_line in code.splitlines():
            line = strip_line(raw_line)
            i = 0
            while i < len(line):
                c = line[i]
                cur = i
                i += 1

                def flush_tokens():
                    nonlocal i
                    tok_start = cur
                    while True:
                        if i >= len(line) or line[i] in [' ', ',', ']']:
                            tok_type = Token.IDENTIFIER
                            token = line[tok_start:i]
                            # account for the prefix
                            # tok_start += 1
                            # len_correction = 1
                            match token[0]:
                                case '^':
                                    tok_type = Token.LABEL_OFF
                                case '$':
                                    tok_type = Token.CONSTANT
                                    while True:
                                        if i >= len(line) or line[i] in [',', ']']:
                                            break
                                        i += 1
                                    tok = Token(raw_line, (len(raw_line) - len(raw_line.lstrip())) + tok_start, i - tok_start, line_number, tok_type)
                                    if not is_constant_expression(tok.content().strip("$")):
                                        tok.type_ = Token.UNRESOLVED_CONSTANT
                                    tokens.append(tok)
                                    return
                                case '%':
                                    tok_type = Token.REGISTER
                                case '#':
                                    tok_type = Token.MIB_PREFIX
                                case '.':
                                    tok_type = Token.DIRECTIVE
                                case '"':
                                    tok_type = Token.CONSTANT
                                    while True:
                                        if i >= len(line) or line[i] in ['"']:
                                            break
                                        i += 1
                                    i += 1
                                    tok = Token(raw_line, (len(raw_line) - len(raw_line.lstrip())) + tok_start, i - tok_start, line_number, tok_type)
                            if token in INSTRUCTIONS:
                                tok_type = Token.INSTRUCTION
                            elif token in PSEUDO_INSTRUCTIONS:
                                tok_type = Token.PSEUDO_INSTRUCTION
                            elif token.endswith(":"):
                                tok_type = Token.LABEL_DECL
                            tokens.append(Token(raw_line, (len(raw_line) - len(raw_line.lstrip())) + tok_start, i - tok_start, line_number, tok_type))
                            i += 1
                            break
                        i += 1

                if c == '[':
                    continue
                elif c == ']':
                    continue
                elif Lexer.is_tok_chr(c):
                    flush_tokens()
            tokens.append(Token(line + "\\n", len(line), 2, line_number, Token.LINETERM))
            line_number += 1
        if print_out:
            from pprint import pprint
            pprint(tokens, indent=4, width=120)
        return tokens


class Instruction:
    class Argument:
        IMMEDIATE = 0
        IMM_UNRESOLVED = 1
        REGISTER = 2

        def __init__(self, type_, value):
            self.type_ = type_
            self.value = value

        def imm(self):
            print(f"{self.value} as immediate")

        def reg(self):
            print(f"{self.value} as register")

        def type_str(self):
            match self.type_:
                case Instruction.Argument.IMMEDIATE:
                    return "Immediate"
                case Instruction.Argument.IMM_UNRESOLVED:
                    return "UnresolvedImmediate"
                case Instruction.Argument.REGISTER:
                    return "Register"

        def __repr__(self):
            return f"IArg({self.type_str()}, {self.value})"
    tokens = []
    opcode = ""
    args = []
    mib_prefix = ""

    def __init__(self, tokens, opcode, args, mib_prefix=None):
        self.tokens = tokens
        self.opcode = opcode
        self.args = args
        self.mib_prefix = mib_prefix

    def __repr__(self):
        mib_part = ""
        if self.mib_prefix is not None:
            mib_part += f", MIB:{self.mib_prefix}"
        return f"Instruction(Tokens{self.tokens}, Opcode({self.opcode}), IArgs{self.args}{mib_part})"


class Directive:
    directive = ""
    tokens = []

    def __init__(self, directive, tokens):
        self.directive = directive
        self.tokens = tokens

    def __repr__(self):
        return f"Directive(Name({self.directive}), Tokens{self.tokens})"


class Parser:
    tokens = []
    ptr = 0

    def __init__(self, tokens: list[Token]):
        self.tokens = tokens

    def consume(self, tok_type):
        if self.ptr + 1 >= len(self.tokens):
            raise RuntimeError("ruh roh out of bounds")

        if not self.tokens[self.ptr + 1].is_(tok_type):
            next_tok = self.tokens[self.ptr + 1]
            error(next_tok, f"expected '{Token("", 0, 0, 0, tok_type).type_str()},' got '{next_tok.type_str()}'")

        self.advance()

    def consume_if(self, tok_types: []):
        if self.ptr + 1 >= len(self.tokens):
            raise RuntimeError("ruh roh out of bounds")

        types_expected = ""
        for type_ in tok_types:
            types_expected += f"'{Token("", 0, 0, 0, type_).type_str()},' or "
            if self.tokens[self.ptr + 1].is_(type_):
                self.advance()
                return

        next_tok = self.tokens[self.ptr + 1]
        types_expected = types_expected[:-4]
        error(next_tok, f"expected either {types_expected} got '{next_tok.type_str()}'")

    def peek(self) -> Token:
        return self.tokens[self.ptr]

    def advance(self):
        self.ptr += 1

    def parse(self) -> dict[str, Instruction | Token]:
        active_label = "__nolabel__"
        emitted_instructions = {
                active_label: []
        }
        mib_prefix = None
        while self.ptr < len(self.tokens):
            root = self.peek()
            start = self.ptr
            if root.is_(Token.LINETERM):
                self.advance()
            elif root.is_(Token.LABEL_DECL):
                active_label = root.content()
                assert active_label[-1:] == ':'
                active_label = active_label[0:-1]
                if active_label in emitted_instructions:
                    error(root, "duplicate declaration of label")
                emitted_instructions[active_label] = []
                self.advance()
            elif root.is_(Token.INSTRUCTION) or root.is_(Token.PSEUDO_INSTRUCTION):
                instr = Instruction([], root.content(), [], mib_prefix)
                while not self.peek().is_(Token.LINETERM):
                    if self.peek().is_(Token.REGISTER):
                        val = None
                        if self.peek().content() in REGISTER_ALIAS_MAP:
                            val = REGISTER_ALIAS_MAP[self.peek().content()]
                        else:
                            try:
                                val = int(self.peek().content().strip("%r"))
                                if val < 0 or val > 15:
                                    error(self.peek(), "register out of bounds (0-15)")
                            except ValueError:
                                error(self.peek(), "invalid register")
                        instr.args.append(
                            Instruction.Argument(
                                Instruction.Argument.REGISTER, val
                            )
                        )
                    elif self.peek().is_(Token.CONSTANT):
                        instr.args.append(
                            Instruction.Argument(
                                Instruction.Argument.IMMEDIATE,
                                self.peek().content().strip("$")
                            )
                        )
                    elif self.peek().is_(Token.UNRESOLVED_CONSTANT):
                        instr.args.append(
                            Instruction.Argument(
                                Instruction.Argument.IMM_UNRESOLVED, self.peek().content()
                            )
                        )
                    elif self.peek().is_(Token.LABEL_OFF):
                        instr.args.append(
                            Instruction.Argument(
                                Instruction.Argument.IMM_UNRESOLVED, self.peek().content()
                            )
                        )
                    self.consume_if([
                        Token.CONSTANT,
                        Token.REGISTER,
                        Token.LABEL_OFF,
                        Token.LINETERM,
                        Token.UNRESOLVED_CONSTANT
                    ])
                instr.tokens = self.tokens[start:self.ptr]
                mib_prefix = None
                emitted_instructions[active_label].append(instr)
                # pprint(instr)
            elif root.is_(Token.MIB_PREFIX):
                mib_prefix = root.content().strip("#")
                self.advance()
            elif root.is_(Token.DIRECTIVE):
                directive = Directive(root.content(), [])
                while not self.peek().is_(Token.LINETERM):
                    directive.tokens.append(self.peek())
                    self.consume_if([Token.CONSTANT, Token.UNRESOLVED_CONSTANT, Token.LINETERM])
                emitted_instructions[active_label].append(directive)
            else:
                error(root, f"unknown token: '{root.type_str()}'")

        return emitted_instructions


class Encoder:
    def build_rtype(opcode, rd, rb, ra) -> int:
        assert opcode < 8 and opcode >= 0
        rd = int(rd)
        rb = int(rb)
        ra = int(ra)
        return (0b1000_0000_0000_0000) | (opcode << 12) | (rd << 8) | (rb << 4) | ra

    def build_jc(imm_tok, opcode, rd, imm) -> int:
        assert opcode < 8 and opcode >= 0
        rd = int(rd)
        imm = int(imm)
        if imm < -128 or imm > 127:
            error(imm_tok, f"immediate out of range -128 <-> +127: {imm}")
        imm &= 0xFF
        return (0b1000_0000_0000_0000) | (opcode << 12) | (rd << 8) | imm

    def build_itype(imm_tok, opcode, reg, imm, signed=False) -> int:
        assert opcode < 8 and opcode >= 0
        reg = int(reg)
        imm = int(imm)
        if signed:
            if imm < -128 or imm > 127:
                error(imm_tok, f"immediate out of range -128 <-> +127: {imm}")
            imm &= 0xFF
        else:
            if imm > 255 or imm < 0:
                error(imm_tok, f"immediate out of range 0 <-> +255: {imm}")
        return (0b0000_0000_0000_0000) | (opcode << 12) | (reg << 8) | imm

    def build_joff(imm_tok, opcode, imm) -> int:
        assert opcode < 8 and opcode >= 0
        imm = int(imm)
        if imm > 2047 or imm < -2048:
            error(imm_tok, f"immediate out of range -2048 <-> +2047: {imm}")
        imm &= 0xFFF
        return (0b0000_0000_0000_0000) | (opcode << 12) | imm

    def encode(instr: Instruction) -> list[int]:
        def ordinal_suffix(n: int) -> str:
            if 10 <= n % 100 <= 20:      # 11th, 12th, 13th (and 111th, etc.)
                return "th"
            return {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")

        def ordinal(n: int) -> str:
            return f"{n}{ordinal_suffix(n)}"

        def expect_args(expected):
            if len(instr.args) != expected:
                error(instr.tokens[len(instr.args)], f"expected {expected} argument(s), got {len(instr.args)}")

        def expect_arg(pos, type_):
            if instr.args[pos].type_ != type_:
                error(instr.tokens[pos + 1], f"expected {ordinal(pos+1)} argument to be {Instruction.Argument(type_, 0).type_str()}")

        opcode = instr.opcode
        ins_idx = None
        args_types = None
        if opcode in INSTRUCTIONS:
            ins_idx = INSTRUCTIONS[opcode][0]
            args_types = INSTRUCTIONS[opcode][1:]
        elif opcode in PSEUDO_INSTRUCTIONS:
            ins_idx = PSEUDO_INSTRUCTIONS[opcode][0]
            args_types = PSEUDO_INSTRUCTIONS[opcode][1:]

        expect_args(len(args_types))
        for i, arg in enumerate(instr.args):
            expect_arg(i, args_types[i])

        words = []

        if instr.mib_prefix is not None:
            ra_rb = []
            match instr.mib_prefix:
                case "word":
                    ra_rb = [1, 1]
                case "hword":
                    ra_rb = [1, 2]
                case "byte":
                    ra_rb = [1, 3]
                case "unsigned":
                    ra_rb = [3, 1]
                case "signed":
                    ra_rb = [3, 2]
                case _:
                    toks = [Token(instr.tokens[0].src, 0, len(instr.mib_prefix) + 1, instr.tokens[0].line, Token.MIB_PREFIX)]
                    toks = toks + instr.tokens
                    error(toks[0], "unrecognized mib prefix")
            words = words + Encoder.encode(Instruction([], "modinsbhv", [
                Instruction.Argument(Instruction.Argument.REGISTER, ra_rb[1]),
                Instruction.Argument(Instruction.Argument.REGISTER, ra_rb[0]),
            ]))

        match opcode:
            case "mov":
                return Encoder.encode(Instruction([], "or", [instr.args[0], instr.args[1], instr.args[1]]))
            case "clr":
                return Encoder.encode(Instruction([], "xor", instr.args * 3))
            case "li":
                if not is_constant_expression(str(instr.args[1].value)):
                    error(instr.tokens[1 + 1], "expected constant expression")
                full_value = eval(str(instr.args[1].value), eval_safe_globals)
                if full_value > 0xFFFFFFFF or full_value < 0:
                    error(instr.tokens[1 + 1], f"immediate out of range 0 <-> +4294967295: {full_value}")
                imm32 = full_value & 0xFFFFFFFF
                immbb0 = imm32 & 0xFF
                immbb1 = (imm32 >> 8) & 0xFF
                immbb2 = (imm32 >> 16) & 0xFF
                immbb3 = (imm32 >> 24) & 0xFF

                toks = instr.tokens
                clr = Encoder.encode(Instruction(toks, "xor", [instr.args[0]] * 3))
                a = []
                b = []
                c = []
                d = []
                cpys = 0
                if immbb0 != 0:
                    a = Encoder.encode(Instruction(toks, "cpyi0", [instr.args[0], Instruction.Argument(Instruction.Argument.IMMEDIATE, immbb0)]))
                    cpys += 1
                if immbb1 != 0:
                    b = Encoder.encode(Instruction(toks, "cpyi1", [instr.args[0], Instruction.Argument(Instruction.Argument.IMMEDIATE, immbb1)]))
                    cpys += 1
                if immbb2 != 0:
                    c = Encoder.encode(Instruction(toks, "cpyi2", [instr.args[0], Instruction.Argument(Instruction.Argument.IMMEDIATE, immbb2)]))
                    cpys += 1
                if immbb3 != 0:
                    d = Encoder.encode(Instruction(toks, "cpyi3", [instr.args[0], Instruction.Argument(Instruction.Argument.IMMEDIATE, immbb3)]))
                    cpys += 1

                nops = Encoder.encode(
                    Instruction(instr.tokens, "nop", [])
                ) * (4 - cpys)

                return clr + a + b + c + d + nops
            case "push":
                a = Encoder.encode(Instruction(instr.tokens * 2, "addi", [
                    Instruction.Argument(Instruction.Argument.REGISTER, REGISTER_ALIAS_MAP["%sp"]),
                    Instruction.Argument(Instruction.Argument.IMMEDIATE, -4)
                ]))
                b = Encoder.encode(Instruction(instr.tokens * 2, "stm", [
                    Instruction.Argument(Instruction.Argument.REGISTER, REGISTER_ALIAS_MAP["%sp"]),
                    instr.args[0]
                ], instr.mib_prefix))
                return a + b
            case "pop":
                a = Encoder.encode(Instruction(instr.tokens * 2, "ldm", [
                    instr.args[0],
                    Instruction.Argument(Instruction.Argument.REGISTER, REGISTER_ALIAS_MAP["%sp"]),
                    Instruction.Argument(Instruction.Argument.IMMEDIATE, 0)
                ], instr.mib_prefix))
                b = Encoder.encode(Instruction(instr.tokens * 2, "addi", [
                    Instruction.Argument(Instruction.Argument.REGISTER, REGISTER_ALIAS_MAP["%sp"]),
                    Instruction.Argument(Instruction.Argument.IMMEDIATE, 4)
                ]))
                return a + b

        if opcode in ["ei", "di", "iret", "ret", "halt", "nop"]:
            words.append(Encoder.build_rtype(0, 0x2, 0xF, ins_idx))
        elif opcode in ["sextb", "sexth", "jmpr", "jalr", "int", "mtcr0", "mfcr0", "mfssp",
                        "mfexci", "mfhi", "mthi", "mtlo", "mflo", "mtksp", "cpuid"]:
            words.append(Encoder.build_rtype(0, 0x2, ins_idx, instr.args[0].value))
        elif opcode in ["cmp", "cmpu", "in", "out", "xchg", "stm", "sll", "srl", "sra"]:
            words.append(Encoder.build_rtype(0, ins_idx, instr.args[0].value, instr.args[1].value))
        elif opcode in ["je", "jne", "jgr", "jls", "jge", "jle"]:
            words.append(Encoder.build_jc(instr.tokens[1], 0, ins_idx, instr.args[0].value))
        elif opcode in ["add", "sub", "ldm", "and", "or", "xor"]:
            words.append(Encoder.build_rtype(ins_idx, instr.args[0].value, instr.args[1].value, instr.args[2].value))
        elif opcode in ["modinsbhv", "not", "neg", "mul", "div", "divu", "clz", "popcnt",
                        "sllv", "srlv", "srav"]:
            words.append(Encoder.build_rtype(1, ins_idx, instr.args[0].value, instr.args[1].value))
        elif opcode in ["mtflags", "mfflags", "mtlr", "mflr", "mtspc", "mfspc"]:
            words.append(Encoder.build_rtype(1, 0xF, ins_idx, instr.args[0].value))
        elif opcode in ["cpyi0", "cpyi1", "cpyi2", "cpyi3"]:
            words.append(Encoder.build_itype(instr.tokens[2], ins_idx, instr.args[0].value, instr.args[1].value))
        elif opcode in ["addi", "cmpi"]:
            words.append(Encoder.build_itype(instr.tokens[2], ins_idx, instr.args[0].value, instr.args[1].value, True))
        elif opcode in ["jmp", "jal"]:
            words.append(Encoder.build_joff(instr.tokens[1], ins_idx, instr.args[0].value))
        else:
            error(instr.tokens[0], "internal: unhandled instruction")

        return words


class Assembler:
    def __init__(self, emitted_instructions):
        self.emitted_instructions = emitted_instructions

    def assemble(self) -> list[int]:
        label_offsets = {}
        accum_label_offset = 0
        origin_pass1 = 0
        for label, code in self.emitted_instructions.items():
            label_offsets[label] = accum_label_offset
            for elm in code:
                if isinstance(elm, Directive):
                    def ordinal_suffix(n: int) -> str:
                        if 10 <= n % 100 <= 20:      # 11th, 12th, 13th (and 111th, etc.)
                            return "th"
                        return {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")

                    def ordinal(n: int) -> str:
                        return f"{n}{ordinal_suffix(n)}"

                    def expect_args(expected):
                        if len(elm.tokens) - 1 != expected:
                            error(elm.tokens[len(elm.tokens) - 1], f"expected {expected} argument(s), got {len(elm.tokens) - 1}")

                    def expect_arg(pos, types):
                        types_str = "["
                        for type_ in types:
                            types_str += f"{Token("", 0, 0, 0, type_).type_str()}, "
                            if elm.tokens[pos + 1].type_ == type_:
                                return
                        types_str = types_str[:-2] + "]"
                        if elm.tokens[pos + 1].type_ != type_:
                            error(elm.tokens[pos + 1], f"expected {ordinal(pos+1)} argument to be in {types_str}, got {elm.tokens[pos + 1].type_str()}")
                    if elm.directive == ".diw":
                        expect_args(1)
                        expect_arg(0, [Token.CONSTANT, Token.UNRESOLVED_CONSTANT])

                        accum_label_offset += 1
                    elif elm.directive == ".repdiw":
                        expect_args(2)
                        expect_arg(0, [Token.CONSTANT, Token.UNRESOLVED_CONSTANT])
                        expect_arg(1, [Token.CONSTANT])

                        s = elm.tokens[2].content().strip('$')
                        if not is_constant_expression(s):
                            error(elm.tokens[2], f"expected constant expression, got '{s}'")

                        times = eval(s, eval_safe_globals)

                        if times <= 0:
                            error(elm.tokens[2], f"expected positive, non-zero integer, got {times}")

                        accum_label_offset += times
                    elif elm.directive == ".align":
                        expect_args(1)
                        expect_arg(0, [Token.CONSTANT])
                        s = elm.tokens[1 + 0].content().strip('$')
                        if not is_constant_expression(s):
                            error(elm.tokens[1], f"expected constant expression, gpt '{s}'")

                        alignee = eval(s, eval_safe_globals)

                        if alignee == 0:
                            error(elm.tokens[1], "align value of 0; consider removing this statement")

                        if alignee < 0:
                            error(elm.tokens[1], f"expected positive, non-zero integer, got {alignee}")

                        if accum_label_offset % alignee == 0:
                            continue

                        accum_label_offset += alignee - (accum_label_offset % alignee)
                    elif elm.directive == ".org":
                        expect_args(1)
                        expect_arg(0, [Token.CONSTANT])
                        new_org = eval(elm.tokens[1].content().strip('$'), eval_safe_globals)
                        if new_org < origin_pass1:
                            error(elm.tokens[1], "new origin moves backwards")
                        origin_pass1 = new_org
                    elif elm.directive == ".padtill":
                        expect_args(1)
                        expect_arg(0, [Token.CONSTANT])

                        target = eval(elm.tokens[1].content().strip('$'), eval_safe_globals)
                        if target < accum_label_offset:
                            error(elm.tokens[1], "target pad address has been reached already")

                        accum_label_offset += target - accum_label_offset
                    elif elm.directive == ".str":
                        expect_args(1)
                        expect_arg(0, [Token.CONSTANT])

                        str_bytes = []
                        for c in eval(elm.tokens[1].content(), eval_safe_globals):
                            str_bytes.append(ord(c))
                        str_bytes.append(0)
                        if len(str_bytes) % 2 != 0:
                            str_bytes.append(0)
                        accum_label_offset += len(str_bytes) // 2
                    else:
                        error(elm.tokens[0], "unrecognized directive")
                    continue
                accum_label_offset += 1
                # MIB "prefix" is a separate instruction
                if elm.mib_prefix is not None:
                    accum_label_offset += 1
                if elm.opcode == "li":
                    accum_label_offset += 1 + 3
                if elm.opcode in ["push", "pop"]:
                    accum_label_offset += 1

        assembled = []
        cur_offset = 0
        origin = 0x1000  # SSR: Reset Vector
        for label, code in self.emitted_instructions.items():
            for i, b in enumerate(code):
                if isinstance(b, Instruction):
                    instr = b
                    for j, arg in enumerate(instr.args):
                        if arg.type_ == Instruction.Argument.IMM_UNRESOLVED:
                            unresolved_type = arg.value[0]
                            stripped = arg.value.strip("$^")
                            if unresolved_type == '$':
                                variables = eval_safe_globals
                                for a, b in label_offsets.items():
                                    variables[a] = origin + (b * 2)
                                try:
                                    res = eval(str(stripped), variables)
                                    instr.args[j].value = res
                                    instr.args[j].type_ = Instruction.Argument.IMMEDIATE
                                except NameError:
                                    error(instr.tokens[j + 1], "symbol(s) not found")
                            elif unresolved_type == '^':
                                variables = eval_safe_globals
                                for a, b in label_offsets.items():
                                    variables[a] = b - cur_offset - 1
                                try:
                                    res = eval(str(stripped), variables)
                                    instr.args[j].value = res
                                    instr.args[j].type_ = Instruction.Argument.IMMEDIATE
                                except NameError:
                                    error(instr.tokens[j + 1], "symbol(s) not found")
                    iwds = Encoder.encode(instr)
                    for iwd in iwds:
                        assembled.append(iwd)
                    cur_offset += 1
                    if instr.mib_prefix is not None:
                        cur_offset += 1
                    if instr.opcode == "li":
                        cur_offset += 1 + 3
                    if instr.opcode in ["push", "pop"]:
                        cur_offset += 1
                elif isinstance(b, Directive):
                    directive = b
                    if directive.directive == ".diw":
                        iwd = eval(directive.tokens[1].content().strip('$'), eval_safe_globals)
                        assembled.append(iwd)
                        cur_offset += 1
                    elif directive.directive == ".repdiw":
                        iwd = eval(directive.tokens[1].content().strip('$'), eval_safe_globals)
                        times = eval(directive.tokens[2].content().strip('$'), eval_safe_globals)

                        for _ in range(times):
                            assembled.append(iwd)
                        cur_offset += times
                    elif directive.directive == ".org":
                        origin = eval(directive.tokens[1].content().strip('$'), eval_safe_globals)
                    elif directive.directive == ".align":
                        alignee = eval(s, eval_safe_globals)
                        if cur_offset % alignee == 0:
                            continue
                        padding = alignee - (cur_offset % alignee)
                        cur_offset += padding
                        for _ in range(padding // 2):
                            assembled.append(0x0000)
                        if padding % 2 != 0:
                            error(directive.tokens[0], f"instructions not IWD aligned (2): {padding} bytes of padding")
                    elif directive.directive == ".padtill":
                        target = eval(directive.tokens[1].content().strip('$'), eval_safe_globals)
                        if target < cur_offset:
                            error(directive.tokens[1], "target pad address has been reached already")
                        padding = target - cur_offset
                        for _ in range(padding):
                            assembled.append(0x0000)
                        cur_offset += padding
                    elif directive.directive == ".str":
                        str_bytes = []
                        for c in eval(directive.tokens[1].content(), eval_safe_globals):
                            str_bytes.append(ord(c))
                        str_bytes.append(0)
                        if len(str_bytes) % 2 != 0:
                            str_bytes.append(0)
                        i = 0
                        while i < len(str_bytes):
                            j = i + 1
                            hi = str_bytes[j] & 0xFF
                            lo = str_bytes[i] & 0xFF
                            assembled.append((hi << 8) | lo)
                            i += 2
                        cur_offset += len(str_bytes) // 2

        return assembled


def main() -> int:
    colorama.init()
    ap = argparse.ArgumentParser(description="SSR-ASM - Assembler")
    ap.add_argument('input', nargs='?', help="Input file")
    ap.add_argument('-o', '--output', required=True, help="output file")
    ap.add_argument('-p', '--print-lexed', help="print lexed tokens", action="store_true")
    ap.add_argument('-q', '--quiet', help="skip printing information about binary", action="store_true")
    args = ap.parse_args()

    if not args.input:
        print("error: input file required")
        return -1

    if not Path(args.input).exists():
        print("error: input file doesn't exist")
        return -1

    code: str
    with open(args.input, "r") as f:
        code = f.read().strip()
        f.close()
    global file_name
    file_name = Path(args.input).name

    tokens = Lexer.lex(code, args.print_lexed)
    parser = Parser(tokens)
    instructions = parser.parse()
    assembler = Assembler(instructions)

    assembled = assembler.assemble()

    with open(args.output, "wb") as f:
        for i in assembled:
            f.write(struct.pack("<H", i & 0xFFFF))
        f.close()

    if not args.quiet:
        print(f"Assembled into {len(assembled)} IWDs ({len(assembled) * 2} bytes)")
    return 0


if __name__ == "__main__":
    exit(main())
