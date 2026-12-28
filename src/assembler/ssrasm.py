#!/usr/bin/env python3

import argparse
import sys
import struct
from pathlib import Path
try:
    import colorama
except ImportError:
    print("Could not find required module 'colorama' please install via PIP")

eval_safe_globals = {"__builtins__": {}}
optimization_level = 0
allow_unimplemented = False

mib_access_widths = {
    None: 4,
    "word": 4,
    "hword": 2,
    "byte": 1,
}

# Instructions and their respective indices in their index field

# Immediate = 0
# Register = 2
# [IDX, args_types...]
INSTRUCTIONS = {
    # R-type: opcode field, args rD, rB, rA
    'add': [2, 2, 2, 2],
    'sub': [3, 2, 2, 2],
    'ldm': [4, 2, 2, 0],        # ldm %rD, [%rB, $off]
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
    'modinsbhv': [0, 0, 0],           # operand comes from the #prefix, see note 4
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
    'zextb':   [6, 2],
    'zexth':   [7, 2],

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

PRIVILEGED_INSTRUCTIONS = [
        "mtcr0",
        "mfcr0",
        "mfssp",
        "mfexci",
        "mtksp",
        "ei",
        "di",
        "iret",
        "halt",
        "mtlr",
        "mflr",
        "mtspc",
        "mfspc",
        "in",
        "out"
]

UNOPTIMIZABLE_INSTRUCTIONS = [
        "ldm",
        "stm",
        "mtcr0",
        "mthi",
        "mtlo",
        "mtksp",
        "mtflags",
        "mtlr",
        "mtspc",
        "in",
        "out",
        "jmpr",
        "jalr"
]

EMU_UNIMPLEMENTED_INSTRUCTIONS = [
        "div",
        "divu"
]

PSEUDO_INSTRUCTIONS = {
        'mov': [-1, 2, 2],
        'clr': [-1, 2],
        'li': [-1, 2, 0],
        'movi': [-1, 2, 0],
        'push': [-1, 2],
        'pop': [-1, 2],
        'subi':  [-1, 2, 0],
        'nop0000': [-1]
}


def is_constant_expression(s) -> bool:
    try:
        _ = eval(s, eval_safe_globals)
        return True
    except Exception:
        return False


class Token:
    src = ""
    start = 0
    len_ = 0
    line = 0
    type_ = 0

    IDENTIFIER = 1
    EOL = 2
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
            case Token.EOL:
                return "EOL"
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


def diagnostic(token: Token, what: str, guide: str | None, dtype: str):
    # last_tok_src = tokens[0].src
    # for tok in tokens:
    #     assert tok.src == last_tok_src
    #     last_tok_src = tok.source

    src_strip = token.src.strip()
    line_number_padding = ' ' * (7 - len(str(token.line))) + str(token.line) + ' '
    global file_name
    message = f"""{file_name}:{token.line}:{token.start + 1}: {colorama.Fore.RED}{colorama.Style.BRIGHT}{dtype}{colorama.Style.RESET_ALL} {colorama.Style.BRIGHT}{what}{colorama.Style.RESET_ALL}
{line_number_padding}|   {src_strip}
        |   {colorama.Fore.GREEN}{' ' * (token.start - (len(token.src) - len(src_strip))) + '^' + '~' * (token.len_ - 1)}{colorama.Style.RESET_ALL}
"""
    print(message, file=sys.stderr)
    if guide is not None:
        print(f"{colorama.Fore.CYAN}{colorama.Style.BRIGHT}help:{colorama.Style.RESET_ALL} {colorama.Style.BRIGHT}{guide}{colorama.Style.RESET_ALL}")


def error(token: Token, what: str, guide: str = None):
    diagnostic(token, what, guide, f"{colorama.Fore.RED}{colorama.Style.BRIGHT}error:{colorama.Style.RESET_ALL}")
    print("cannot continue, exiting...", file=sys.stderr)
    exit(1)


def warning(token: Token, what: str, guide: str = None):
    diagnostic(token, what, guide, f"{colorama.Fore.YELLOW}{colorama.Style.BRIGHT}warning:{colorama.Style.RESET_ALL}")


class Lexer:
    def is_tok_chr(c: str) -> bool:
        return c.isalnum() or c in ["%", "$", "^", "#", ":", "_", ".", '"']

    def strip_line(raw_line: str) -> str:
        line = ""
        for c in raw_line:
            if c == ';':
                break
            line += c
        return line.strip()

    def lex(code: str, print_out=False) -> list[Token]:

        tokens = []
        line_number = 1
        for raw_line in code.splitlines():
            line = Lexer.strip_line(raw_line)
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
                                        if i >= len(line):
                                            break
                                        # if i >= len(line):
                                        #     error(Token(raw_line, (len(raw_line) - len(raw_line.lstrip())) + tok_start, i - tok_start, line_number, tok_type), "unterminated string literal", "put a \" at the end of a string literal")
                                        if line[i] == '"':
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
                elif c in [" ", ","]:
                    continue
                elif Lexer.is_tok_chr(c):
                    flush_tokens()
                else:
                    error(Token(line, cur, 1, line_number, Token.IDENTIFIER), "stray character")
            tokens.append(Token(line, len(line), 1, line_number, Token.EOL))
            line_number += 1
        spacing = " " * 4
        if print_out:
            print("Lexed Output: [")
            for tok in tokens:
                print(f"{spacing}{tok},")
            print("]")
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
    def __init__(self, tokens: list[Token], print_debug=False):
        self.tokens = tokens
        self.ptr = 0
        self.print_debug = print_debug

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

    def parse(self) -> dict[str, list[Instruction | Directive]]:
        active_label = "__nolabel__"
        emitted_instructions = {
                active_label: []
        }
        mib_prefix = None
        while self.ptr < len(self.tokens):
            root = self.peek()
            start = self.ptr
            if root.is_(Token.EOL):
                self.advance()
            elif root.is_(Token.LABEL_DECL):
                active_label = root.content()
                assert active_label[-1:] == ':'
                active_label = active_label[0:-1]
                if active_label == "__nolabel__":
                    error(root, "declaration of label with reserved name")
                if active_label in emitted_instructions:
                    error(root, "duplicate declaration of label")
                emitted_instructions[active_label] = []
                self.advance()
            elif root.is_(Token.INSTRUCTION) or root.is_(Token.PSEUDO_INSTRUCTION):
                instr = Instruction([], root.content(), [], mib_prefix)
                while not self.peek().is_(Token.EOL):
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
                        Token.EOL,
                        Token.UNRESOLVED_CONSTANT
                    ])
                instr.tokens = self.tokens[start:self.ptr]
                mib_prefix = None
                emitted_instructions[active_label].append(instr)
            elif root.is_(Token.MIB_PREFIX):
                mib_prefix = root.content().strip("#")
                self.consume_if([Token.INSTRUCTION, Token.PSEUDO_INSTRUCTION])
            elif root.is_(Token.DIRECTIVE):
                directive = Directive(root.content(), [])
                while not self.peek().is_(Token.EOL):
                    directive.tokens.append(self.peek())
                    self.consume_if([Token.CONSTANT, Token.UNRESOLVED_CONSTANT, Token.EOL, Token.IDENTIFIER])
                emitted_instructions[active_label].append(directive)
            else:
                error(root, f"unknown token: {root.type_str()}")
        spacing = " " * 4
        if self.print_debug:
            print("Parsed Output: {")
            for k, v in emitted_instructions.items():
                v_str = ""
                for item in v:
                    v_str += f"{spacing*2}{item}\n"
                print(f"{spacing*1}{k}: [\n{v_str}{spacing*1}],")
            print("}")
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
            error(imm_tok, f"conditional jump target out of range -128 <-> +127: {imm}")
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
            error(imm_tok, f"jump target out of range -2048 <-> +2047: {imm}")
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

        def mib_expect_opcodes(expected):
            for op in expected:
                if instr.opcode == op:
                    return
            error(instr.tokens[0], f"expected opcode to be in {expected}, got {instr.opcode}")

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
        signed = False

        if instr.opcode in ["cmpi", "addi"]:
            signed = True

        if instr.mib_prefix is not None:
            ra_rb = []
            match instr.mib_prefix:
                case "word":
                    ra_rb = [1, 1]
                    mib_expect_opcodes(["ldm", "stm", "in", "out", "push", "pop", "nop"])
                case "hword":
                    ra_rb = [1, 2]
                    mib_expect_opcodes(["ldm", "stm", "in", "out", "push", "pop", "nop"])
                case "byte":
                    ra_rb = [1, 3]
                    mib_expect_opcodes(["ldm", "stm", "in", "out", "push", "pop", "nop"])
                case "unsigned":
                    ra_rb = [3, 1]
                    signed = False
                    mib_expect_opcodes(["cmpi", "nop"])
                case "signed":
                    ra_rb = [3, 2]
                    signed = True
                    mib_expect_opcodes(["cmpi", "nop"])
                case _:
                    toks = [Token(instr.tokens[0].src, 0, len(instr.mib_prefix) + 1, instr.tokens[0].line, Token.MIB_PREFIX)]
                    toks = toks + instr.tokens
                    error(toks[0], "unrecognized mib prefix")
            words = words + Encoder.encode(Instruction([], "modinsbhv", [
                Instruction.Argument(Instruction.Argument.IMMEDIATE, int(ra_rb[1])),
                Instruction.Argument(Instruction.Argument.IMMEDIATE, int(ra_rb[0])),
            ]))

        match opcode:
            case "mov":
                return Encoder.encode(Instruction([], "or", [instr.args[0], instr.args[1], instr.args[1]]))
            case "clr":
                return Encoder.encode(Instruction([], "xor", instr.args * 3))
            case "li" | "movi":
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
                    Instruction.Argument(Instruction.Argument.IMMEDIATE, -mib_access_widths[instr.mib_prefix])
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
                    Instruction.Argument(Instruction.Argument.IMMEDIATE, mib_access_widths[instr.mib_prefix])
                ]))
                return a + b
            case "subi":
                return Encoder.encode(Instruction(instr.tokens, "addi", [
                    instr.args[0],
                    Instruction.Argument(Instruction.Argument.IMMEDIATE, str(-eval(instr.args[1].value, eval_safe_globals)))
                ]))
            case "nop0000":
                return Encoder.encode(Instruction(instr.tokens + [0, 0], "cpyi0", [
                    Instruction.Argument(Instruction.Argument.REGISTER, 0),
                    Instruction.Argument(Instruction.Argument.IMMEDIATE, 0)
                ]))

        match opcode:
            case "modinsbhv":
                msg = "field value of 0 is illegal for modinsbhv"
                if int(instr.args[0].value) == 0:
                    error(instr.tokens[1], msg)
                if int(instr.args[1].value) == 0:
                    error(instr.tokens[2], msg)
            case "div" | "divu":
                if int(instr.args[1].value) == 0:
                    warning(instr.tokens[2], "division by zero is undefined")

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
        elif opcode in ["mtflags", "mfflags", "mtlr", "mflr", "mtspc", "mfspc", "zextb", "zexth"]:
            words.append(Encoder.build_rtype(1, 0xF, ins_idx, instr.args[0].value))
        elif opcode in ["cpyi0", "cpyi1", "cpyi2", "cpyi3"]:
            words.append(Encoder.build_itype(instr.tokens[2], ins_idx, instr.args[0].value, instr.args[1].value))
        elif opcode in ["addi", "cmpi"]:
            words.append(Encoder.build_itype(instr.tokens[2], ins_idx, instr.args[0].value, instr.args[1].value, signed))
        elif opcode in ["jmp", "jal"]:
            words.append(Encoder.build_joff(instr.tokens[1], ins_idx, instr.args[0].value))
        else:
            error(instr.tokens[0], "internal: unhandled instruction")

        return words


class Assembler:
    def __init__(self, emitted_instructions):
        self.emitted_instructions = emitted_instructions

    def assemble(self) -> list[int]:
        # FIXME: Causes error
        # if "_entry" in self.emitted_instructions and False:
        #     self.emitted_instructions["__nolabel__"].append(Instruction(
        #         [],
        #         "jmp",
        #         [
        #             Instruction.Argument(Instruction.Argument.IMM_UNRESOLVED, "_entry")
        #         ]
        #     ))
        label_offsets = {}
        accum_label_offset = 0
        origin_pass1 = 0x1000
        origin_encountered = False
        codetype_encountered = False
        target_encountered = False
        privileged = False
        target_emulator = False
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
                    match elm.directive:
                        case ".diw":
                            expect_args(1)
                            expect_arg(0, [Token.CONSTANT, Token.UNRESOLVED_CONSTANT])

                            accum_label_offset += 1
                        case ".repdiw":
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
                        case ".align":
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
                        case ".org":
                            expect_args(1)
                            expect_arg(0, [Token.CONSTANT])
                            org = eval(elm.tokens[1].content().strip('$'), eval_safe_globals)
                            if origin_encountered:
                                error(elm.tokens[0], ".org more than once")
                            origin_pass1 = org
                            origin_encountered = True
                        case ".padtill":
                            expect_args(1)
                            expect_arg(0, [Token.CONSTANT])

                            target = eval(elm.tokens[1].content().strip('$'), eval_safe_globals)
                            if target < accum_label_offset:
                                error(elm.tokens[1], "target pad address has been reached already")

                            accum_label_offset += target - accum_label_offset
                        case ".str":
                            expect_args(1)
                            expect_arg(0, [Token.CONSTANT])

                            str_bytes = []
                            for c in eval(elm.tokens[1].content(), eval_safe_globals):
                                str_bytes.append(ord(c))
                            str_bytes.append(0)
                            if len(str_bytes) % 2 != 0:
                                str_bytes.append(0)
                            accum_label_offset += len(str_bytes) // 2
                        case ".codetype":
                            expect_args(1)
                            expect_arg(0, [Token.IDENTIFIER])

                            if codetype_encountered:
                                error(elm.tokens[0], "code type redeclared")
                            if elm.tokens[1].content() in ["kernel", "privileged"]:
                                privileged = True
                            elif elm.tokens[1].content() in ["usermode", "unprivileged"]:
                                privileged = False
                            else:
                                error(elm.tokens[1], f"expected either 'kernel' or 'privileged' or 'usermode' or 'unprivileged' got '{elm.tokens[1].content()}'")
                            codetype_encountered = True
                        case ".target":
                            expect_args(1)
                            expect_arg(0, [Token.IDENTIFIER])

                            if target_encountered:
                                error(elm.tokens[0], "target redeclared")
                            if elm.tokens[1].content() in ["silicon", "hardware"]:
                                target_emulator = False
                            elif elm.tokens[1].content() in ["emulator", "emulated"]:
                                target_emulator = True
                            else:
                                error(elm.tokens[1], f"expected either 'silicon' or 'hardware' or 'emulator' or 'emulated' got '{elm.tokens[1].content()}'")
                            target_encountered = True
                        case _:
                            error(elm.tokens[0], "unrecognized directive")
                    continue
                if elm.opcode in PRIVILEGED_INSTRUCTIONS and not privileged:
                    error(elm.tokens[0], "usage of privileged instructions is not allowed in usermode", "switch to privileged code with .codetype kernel")
                if elm.opcode in EMU_UNIMPLEMENTED_INSTRUCTIONS and target_emulator and not allow_unimplemented:
                    error(elm.tokens[0], "usage of unimplemented instructions in emulator is not allowed", "use --allow-unimplemented or remove usage or change .target")
                accum_label_offset += 1
                # MIB "prefix" is a separate instruction
                if elm.mib_prefix is not None:
                    accum_label_offset += 1
                if elm.opcode in ["li", "movi"]:
                    accum_label_offset += 1 + 3
                if elm.opcode in ["push", "pop"]:
                    accum_label_offset += 1
                if elm.opcode == "modinsbhv":
                    warning(elm.tokens[0], "manual use of modinsbhv", "use #tags instead")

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
                                variables = dict(eval_safe_globals)
                                for a, b in label_offsets.items():
                                    variables[a] = origin + (b * 2)
                                try:
                                    res = eval(str(stripped), variables)
                                    instr.args[j].value = res
                                    instr.args[j].type_ = Instruction.Argument.IMMEDIATE
                                except NameError:
                                    error(instr.tokens[j + 1], "symbol(s) not found")
                            elif unresolved_type == '^':
                                variables = dict(eval_safe_globals)
                                for a, b in label_offsets.items():
                                    variables[a] = b - cur_offset - 1
                                try:
                                    res = eval(str(stripped), variables)
                                    instr.args[j].value = res
                                    instr.args[j].type_ = Instruction.Argument.IMMEDIATE
                                except NameError:
                                    print(variables)
                                    error(instr.tokens[j + 1], "symbol(s) not found")
                    iwds = Encoder.encode(instr)
                    for iwd in iwds:
                        assembled.append(iwd)
                    cur_offset += 1
                    if instr.mib_prefix is not None:
                        cur_offset += 1
                    if instr.opcode in ["li", "movi"]:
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


class Optimizer:
    class Statistics:
        def __init__(self):
            self.removed_instructions = 0
            self.replaced_instructions = 0

        def __repr__(self):
            return f"OptimizerStatistics(Removed={self.removed_instructions}, Replaced={self.replaced_instructions})"

    def __init__(self, emitted_instructions):
        self.emitted_instructions = emitted_instructions

    def optimize(self):
        stats = Optimizer.Statistics()
        output = {}
        for label, code in self.emitted_instructions.items():
            idx = 0
            output[label] = []
            while idx < len(code):
                instr = code[idx]
                i = idx
                idx += 1
                if not isinstance(instr, Instruction):
                    output[label].append(instr)
                    continue
                if instr.opcode in UNOPTIMIZABLE_INSTRUCTIONS:
                    output[label].append(instr)
                    continue

                # NOP Remover
                if optimization_level >= 2:
                    if instr.opcode in ["nop", "nop0000"]:
                        continue

                if len(instr.args) >= 2:
                    # Remove Add/Subtract with Immediate 0
                    if instr.opcode in ["addi", "subi"] and instr.args[1].type_ == Instruction.Argument.IMMEDIATE and is_constant_expression(instr.args[1].value) and eval(instr.args[1].value, eval_safe_globals) == 0:
                        continue
                    # Replace li %reg, $0 with mov %reg, %r0
                    elif instr.opcode in ["li"]:
                        try:
                            if int(instr.args[1].value) == 0:
                                stats.replaced_instructions += 1
                                output.append(Instruction([], "clr", [
                                    Instruction.Argument(Instruction.Argument.REGISTER, instr.args[0].value)
                                ]))
                        except ValueError:
                            output[label].append(instr)
                            continue
                    # Remove division by %r0 (known zero value)
                    elif instr.opcode in ["div", "divu"] and optimization_level >= 2:
                        if instr.args[1].type_ == Instruction.Argument.REGISTER and int(instr.args[1].value) == 0:
                            stats.removed_instructions += 1
                            continue

                # Merge pops into 16 LDM chunks + ADDI
                if instr.opcode == "pop":
                    if len(instr.args) < 1:
                        output[label].append(instr)
                        continue
                    # uhh waht does this do
                    if instr.args[0].type_ == Instruction.Argument.REGISTER and int(instr.args[0].value) == 0:
                        output[label].append(Instruction([0, 0, 0], "addi", [
                            Instruction.Argument(Instruction.Argument.REGISTER, REGISTER_ALIAS_MAP["%sp"]),
                            Instruction.Argument(Instruction.Argument.IMMEDIATE, mib_access_widths[instr.mib_prefix])
                        ]))
                        stats.replaced_instructions += 1
                        continue
                    # Merge POPs into chunks of 16 LDMs + 1 ADDI
                    j = i
                    while j < len(code) and (j - i) <= 15:
                        if not isinstance(code[j], Instruction):
                            break
                        # Ensure chained pop, and MIB prefix is the same
                        if code[j].opcode != "pop" or code[j].mib_prefix != instr.mib_prefix:
                            break
                        if len(instr.args) < 1:
                            break
                        stats.replaced_instructions += 1
                        output[label].append(Instruction([], "ldm", [
                            code[j].args[0],
                            Instruction.Argument(Instruction.Argument.REGISTER, REGISTER_ALIAS_MAP["%sp"]),
                            Instruction.Argument(Instruction.Argument.IMMEDIATE, j - i)
                        ], instr.mib_prefix))
                        j += 1
                    output[label].append(Instruction([0, 0, 0], "addi", [
                        Instruction.Argument(Instruction.Argument.REGISTER, REGISTER_ALIAS_MAP["%sp"]),
                        Instruction.Argument(Instruction.Argument.IMMEDIATE, (j - i) * mib_access_widths[instr.mib_prefix])
                    ]))
                    idx = j
                    continue

                # Remove paired push %reg, pop %reg
                if i + 1 < len(code):
                    next_instr = code[i + 1]
                    if not isinstance(next_instr, Instruction):
                        output[label].append(instr)
                        continue
                    if not (instr.opcode == "push" and next_instr.opcode == "pop"):
                        output[label].append(instr)
                        continue
                    if instr.mib_prefix != next_instr.mib_prefix:
                        output[label].append(instr)
                        continue
                    if len(instr.args) >= 1:
                        if not instr.args[0].type_ == Instruction.Argument.REGISTER:
                            output[label].append(instr)
                            continue
                        r1 = int(instr.args[0].value)
                        r2 = int(next_instr.args[0].value)
                        if r1 == r2:
                            continue
                            idx += 1  # Skip next as well obviously
                        else:
                            stats.removed_instructions += 1
                            stats.replaced_instructions += 1
                            output[label].append(Instruction([], "mov", [
                                Instruction.Argument(Instruction.Argument.REGISTER, r2),
                                Instruction.Argument(Instruction.Argument.REGISTER, r1)
                            ]))
                            idx += 1
                            continue
                output[label].append(instr)
        return output, stats


class Preprocessor:
    def preprocess(code: str) -> str:
        defines = {}
        new_code = ""
        line_num = 1
        for raw_line in code.splitlines():
            line = Lexer.strip_line(raw_line)
            if not line.startswith(".define"):
                line_num += 1
                new_code += raw_line + "\n"
                continue
            new_code += "; Preprocessor Consumed\n"
            parts = line[len(".define "):].split(",")
            for i, _ in enumerate(parts):
                parts[i] = parts[i].strip()
            if len(parts) != 2:
                print(f"{file_name}:{line_num}:error: preprocessor: expected 2 arguments to .define")
                exit(1)
            if parts[0] == "":
                print(f"{file_name}:{line_num}:error: preprocessor: expected key to not be empty")
                exit(1)
            if parts[0] in defines:
                print(f"{file_name}:{line_num}:error: preprocessor: key already defined with value")
                exit(1)
            defines[parts[0]] = parts[1]
            line_num += 1
        for k, v in defines.items():
            new_code = new_code.replace(k, v)
        return new_code

# WARNING: AI Code Start


class Disassembler:
    EXTRA_RR     = {0: 'cmp', 1: 'cmpu', 9: 'in', 10: 'out', 11: 'xchg', 12: 'stm'}
    EXTRA_JCC    = {3: 'je', 4: 'jne', 5: 'jgr', 6: 'jls', 7: 'jge', 8: 'jle'}
    EXTRA_SHIFT  = {13: 'sll', 14: 'srl', 15: 'sra'}
    EXTRA_D2     = {0: 'sextb', 1: 'sexth', 2: 'jmpr', 3: 'jalr', 4: 'int', 5: 'mtcr0',
                    6: 'mfcr0', 7: 'mfssp', 8: 'mfexci', 9: 'mfhi', 10: 'mthi',
                    11: 'mflo', 12: 'mtlo', 13: 'mtksp', 14: 'cpuid'}
    EXTRA_D2_B15 = {0: 'ei', 1: 'di', 2: 'iret', 3: 'ret', 4: 'halt', 5: 'nop'}
    EXTRA2_RR    = {1: 'not', 2: 'neg', 3: 'mul', 4: 'div', 5: 'divu', 6: 'clz',
                    7: 'popcnt', 8: 'sllv', 9: 'srlv', 10: 'srav'}
    EXTRA2_D15   = {0: 'mtflags', 1: 'mfflags', 2: 'mtlr', 3: 'mflr', 4: 'mtspc', 5: 'mfspc', 6: 'zextb', 7: 'zexth'}
    RTYPE3       = {2: 'add', 3: 'sub', 5: 'and', 6: 'or', 7: 'xor'}

    def sext(v: int, bits: int) -> int:
        return v - (1 << bits) if v & (1 << (bits - 1)) else v

    def reg(n: int) -> str:
        return f"%r{n}"

    def rel(off: int) -> str:
        n = off
        return f".{'+' if n >= 0 else '-'}{abs(n)}"

    def decode_iwd(w: int) -> str | None:
        # Returns the instruction text, or None if the iwd is reserved/unknown.
        if w & 0x8000:
            # ---- R-type ----
            op = (w >> 12) & 7
            rd = (w >> 8) & 0xF
            rb = (w >> 4) & 0xF
            ra = w & 0xF

            if op == 0:  # EXTRA, rD = index
                if rd in Disassembler.EXTRA_RR:
                    return f"{Disassembler.EXTRA_RR[rd]} {Disassembler.reg(rb)}, {Disassembler.reg(ra)}"
                if rd in Disassembler.EXTRA_JCC:
                    return f"{Disassembler.EXTRA_JCC[rd]} {Disassembler.rel(Disassembler.sext((rb << 4) | ra, 8))}"
                if rd in Disassembler.EXTRA_SHIFT:
                    return f"{Disassembler.EXTRA_SHIFT[rd]} {Disassembler.reg(rb)}, ${ra}"
                if rd == 2:
                    if rb == 0xF:
                        name = Disassembler.EXTRA_D2_B15.get(ra)
                        return name
                    name = Disassembler.EXTRA_D2.get(rb)
                    return f"{name} {Disassembler.reg(ra)}" if name else None
                return None

            if op == 1:  # EXTRA2, rD = index
                if rd == 0:
                    return f"modinsbhv (class={ra}, bhv={rb})"
                if rd in Disassembler.EXTRA2_RR:
                    return f"{Disassembler.EXTRA2_RR[rd]} {Disassembler.reg(rb)}, {Disassembler.reg(ra)}"
                if rd == 0xF:
                    name = Disassembler.EXTRA2_D15.get(rb)
                    return f"{name} {Disassembler.reg(ra)}" if name else None
                return None

            if op == 4:  # LDM: ra is a 4-bit offset
                return f"ldm {Disassembler.reg(rd)}, [{Disassembler.reg(rb)}, ${ra}]"

            name = Disassembler.RTYPE3[op]
            return f"{name} {Disassembler.reg(rd)}, {Disassembler.reg(rb)}, {Disassembler.reg(ra)}"

        # ---- I-type ----
        op = (w >> 12) & 7
        if op >= 6:  # JMP / JAL: 12-bit offset
            name = 'jmp' if op == 6 else 'jal'
            return f"{name} {Disassembler.rel(Disassembler.sext(w & 0xFFF, 12))}"

        r = (w >> 8) & 0xF
        imm = w & 0xFF
        if op <= 3:
            if op == 0 and r == 0 and imm == 0:
                return "nop0000"
            return f"cpyi{op} {Disassembler.reg(r)}, ${imm}"
        if op == 4:
            return f"addi {Disassembler.reg(r)}, ${Disassembler.sext(imm, 8)}"
        return f"cmpi {Disassembler.reg(r)}, ${Disassembler.sext(imm, 8)}"

    def disassemble(data: bytes, base: int = 0) -> list[str]:
        lines = []
        for i in range(len(data) // 2):
            (w,) = struct.unpack_from("<H", data, i * 2)
            text = Disassembler.decode_iwd(w)
            if text is None:
                text = f"unrecognized: 0x{w:04X}"
            lines.append(f"{base + i:04X}: {w:04X}  {text}")
        if len(data) % 2 != 0:
            lines.append(f"; warning: {len(data) % 2} trailing byte(s) ignored")
        return lines

# WARNING: AI Code End


def main() -> int:
    colorama.init()
    ap = argparse.ArgumentParser(description="Assembler and Disassembler for the SSR architecture")
    ap.add_argument('input', nargs='?', help="Input file")
    ap.add_argument('-o', '--output', help="output file", default="a.out")
    ap.add_argument('-p', '--print-debug', help="print debug info", action="store_true")
    ap.add_argument('-q', '--quiet', help="skip printing information about binary", action="store_true")
    ap.add_argument('-d', '--disassemble', help='Diassembles input file', action="store_true")
    ap.add_argument('-O', help="Optimization Level", default="0")
    ap.add_argument('--allow-unimplemented', help="Allow unimplemented instructions in target emulator", action="store_true")
    args = ap.parse_args()

    if not args.input:
        print("error: input file required")
        return -1

    if not Path(args.input).exists():
        print("error: input file doesn't exist")
        return -1

    if args.disassemble:
        p = Path(args.input)
        if p.suffix == ".ssr":
            print("Are you sure you want to disassemble a .ssr (a text, not binary) file?")
            choice = input("(y/n): ")
            if choice != "y":
                print("Cancelled")
                return 1

        print("\n".join(Disassembler.disassemble(p.read_bytes())))
        return 0

    if args.O:
        msg = "error: invalid integer value for --optimization / -O (minimum 0, maximum 2)"
        try:
            global optimization_level
            optimization_level = int(args.O)
            if optimization_level < 0 or optimization_level > 2:
                print(msg)
                return -1
        except ValueError:
            print(msg)
            return -1

        if optimization_level > 0:
            print(f"{colorama.Fore.YELLOW}{colorama.Style.BRIGHT}WARNING: {colorama.Style.RESET_ALL}", end="")
            print("Optimizations are an EXPERIMENTAL feature, code may assemble incorrectly")

    if args.allow_unimplemented:
        global allow_unimplemented
        allow_unimplemented = True

    code: str
    with open(args.input, "r") as f:
        code = f.read().strip()
        f.close()
    global file_name
    file_name = Path(args.input).name

    code = Preprocessor.preprocess(code)
    tokens = Lexer.lex(code, args.print_debug)
    parser = Parser(tokens, args.print_debug)
    instructions = parser.parse()
    if optimization_level > 0:
        optimizer = Optimizer(instructions)
        instructions, stats = optimizer.optimize()
        if args.print_debug:
            spacing = " " * 4
            print("Optimized Output: {")
            for k, v in instructions.items():
                v_str = ""
                for item in v:
                    v_str += f"{spacing*2}{item}\n"
                print(f"{spacing*1}{k}: [\n{v_str}{spacing*1}],")
            print("}")
            print(stats)
    assembler = Assembler(instructions)

    assembled = assembler.assemble()

    with open(args.output, "wb") as f:
        for i in assembled:
            f.write(struct.pack("<H", i & 0xFFFF))
        f.close()

    if not args.quiet:
        print(f"Assembled into {len(assembled)} IWDs ({len(assembled) * 2} bytes) -> {args.output}")
    return 0


if __name__ == "__main__":
    exit(main())
