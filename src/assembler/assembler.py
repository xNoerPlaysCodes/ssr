from pprint import pprint
import argparse
import sys
import struct

eval_safe_globals = {"__builtins__": {}}
errors = 0

# Instructions and their respective indices in their index field
INSTRUCTIONS = {
    'add': 2,
    'sub': 3,
    'ldm': 4,
    'and': 5,
    'or': 6,
    'xor': 7,
    'cmp': 0,
    'cmpu': 1,
    'je': 3,
    'jne': 4,
    'jgr': 5,
    'jls': 6,
    'jge': 7,
    'jle': 8,
    'in': 9,
    'out': 10,
    'xchg': 11,
    'stm': 12,
    'sll': 13,
    'srl': 14,
    'sra': 15,
    'sextb': 0,
    'sexth': 1,
    'jmpr': 2,
    'jalr': 3,
    'int': 4,
    'mtcr0': 5,
    'mfcr0': 6,
    'mfssp': 7,
    'mfexci': 8,
    'mfhi': 9,
    'mthi': 10,
    'mflo': 11,
    'mtlo': 12,
    'mtksp': 13,
    'cpuid': 14,
    'ei': 0,
    'di': 1,
    'iret': 2,
    'ret': 3,
    'halt': 4,
    'nop': 5,
    'modinsbhv': 0,
    'not': 1,
    'neg': 2,
    'mul': 3,
    'div': 4,
    'divu': 5,
    'clz': 6,
    'popcnt': 7,
    'sllv': 8,
    'srlv': 9,
    'srav': 10,
    'mtflags': 0,
    'mfflags': 1,
    'mtlr': 2,
    'mflr': 3,
    'mtspc': 4,
    'mfspc': 5,
    'cpyi0': 0,
    'cpyi1': 1,
    'cpyi2': 2,
    'cpyi3': 3,
    'addi': 4,
    'cmpi': 5,
    'jmp': 6,
    'jal': 7,

    'mov': -1,
    'clr': -1
}


def strip_line(raw_line: str) -> str:
    line = ""
    for c in raw_line:
        if c == ';':
            break
        line += c
    return line.strip()


def is_number(s: str, eval_locals) -> bool:
    try:
        _ = eval(s, eval_safe_globals, eval_locals)
        return True
    except:
        return False


class IArgument:
    TYPE_REGISTER = 1
    TYPE_IMMEDIATE = 2

    arg_type = 0
    arg_value = 0

    def __init__(self, type_, value):
        self.arg_type = type_
        self.arg_value = value

    def value(self) -> int:
        return self.arg_value

    def as_register(self) -> int:
        if self.arg_type != IArgument.TYPE_REGISTER:
            error("encoder", -1, "expected argument to be a register", [Token(Token.TYPE_CONSTANT, str(self.arg_value))], 0)
            return 0
        if isinstance(self.value(), str):
            return int(self.value().strip('r'))
        return int(self.value())

    def as_imm(self) -> int:
        if self.arg_type != IArgument.TYPE_IMMEDIATE:
            error("encoder", -1, "expected argument to be a register", [Token(Token.TYPE_REGISTER, str(self.arg_value))], 0)
            return 0
        return int(self.value())

    def __repr__(self):
        type_str = ""
        if self.arg_type == IArgument.TYPE_REGISTER:
            type_str = "Register"
        elif self.arg_type == IArgument.TYPE_IMMEDIATE:
            type_str = "Immediate"
        return f"[{type_str}, {self.arg_value}]"


class Encoder:
    def build_rtype(opcode, rd, rb, ra) -> int:
        assert opcode < 8 and opcode >= 0
        assert rd < 16 and rd >= 0
        assert rb < 16 and rb >= 0
        assert ra < 16 and ra >= 0
        return (0b1000_0000_0000_0000) | (opcode << 12) | (rd << 8) | (rb << 4) | ra

    def build_jc(opcode, rd, imm) -> int:
        assert opcode < 8 and opcode >= 0
        assert rd < 16 and rd >= 0
        if imm < -128 or imm > 127:
            error("encoder", -1, "immediate out of range", [Token(Token.TYPE_INSTRUCTION, f"op:{opcode:03b}b"), Token(Token.TYPE_CONSTANT, str(imm))], 1)
            return 0
        imm &= 0xFF
        return (0b1000_0000_0000_0000) | (opcode << 12) | (rd << 8) | imm

    def build_itype(opcode, reg, imm, signed=False) -> int:
        assert opcode < 8 and opcode >= 0
        assert reg < 16 and reg >= 0
        if signed:
            if imm > 127 or imm < -128:
                error("encoder", -1, "immediate out of range", [Token(Token.TYPE_INSTRUCTION, f"op:{opcode:03b}b"), Token(Token.TYPE_CONSTANT, str(imm))], 1)
                return 0
            imm &= 0xFF
        else:
            if imm > 255 or imm < 0:
                error("encoder", -1, "immediate out of range", [Token(Token.TYPE_INSTRUCTION, f"op:{opcode:03b}b"), Token(Token.TYPE_CONSTANT, str(imm))], 1)
                return 0
        return (0b0000_0000_0000_0000) | (opcode << 12) | (reg << 8) | imm

    def build_joff(opcode, imm) -> int:
        assert opcode < 8 and opcode >= 0
        if imm > 2047 or imm < -2048:
            error("encoder", -1, "immediate out of range", [Token(Token.TYPE_INSTRUCTION, f"op:{opcode}"), Token(Token.TYPE_CONSTANT, str(imm))], 1)
            return 0
        imm &= 0xFFF
        return (0b0000_0000_0000_0000) | (opcode << 12) | imm

    def encode(instruction: str, args: list[IArgument] = []) -> int:
        if instruction == "mov":
            return Encoder.encode("or", [args[0]] + args)
        elif instruction == "clr":
            return Encoder.encode("xor", [args[0], args[0], args[0]])
        toks = [Token(Token.TYPE_INSTRUCTION, instruction)]
        for arg in args:
            if arg.arg_type == IArgument.TYPE_IMMEDIATE:
                toks.append(Token(Token.TYPE_CONSTANT, str(arg.arg_value)))
            elif arg.arg_type == IArgument.TYPE_REGISTER:
                toks.append(Token(Token.TYPE_REGISTER, str(arg.arg_value)))
        if instruction in ["ei", "di", "iret", "ret", "halt", "nop"]:
            if len(args) != 0:
                error("encoder", -1, f"expected 0 arguments got {len(args)}", toks, min(1, len(args) - 1))
                return 0
            return Encoder.build_rtype(0, 0x2, 0xF, INSTRUCTIONS[instruction])
        elif instruction in ["sextb", "sexth", "jmpr", "jalr", "int", "mtcr0", "mfcr0", "mfssp", "mfexci", "mfhi", "mthi", "mtlo", "mflo", "mtksp", "cpuid"]:
            if len(args) > 1:
                error("encoder", -1, f"expected 1 arguments got {len(args)}", toks, min(1, len(args) - 1))
                return 0
            return Encoder.build_rtype(0, 0x2, INSTRUCTIONS[instruction], args[0].as_register())
        elif instruction in ["cmp", "cmpu", "in", "out", "xchg", "stm", "sll", "srl", "sra"]:
            if len(args) > 2:
                error("encoder", -1, f"expected 2 arguments got {len(args)}", toks, min(1, len(args) - 1))
                return 0
            assert len(args) == 2
            return Encoder.build_rtype(0, INSTRUCTIONS[instruction], args[0].as_register(), args[1].as_register())
        elif instruction in ["je", "jne", "jgr", "jls", "jge", "jle"]:
            if len(args) > 1:
                error("encoder", -1, f"expected 1 arguments got {len(args)}", toks, min(1, len(args) - 1))
                return 0
            return Encoder.build_jc(0, INSTRUCTIONS[instruction], args[0].as_imm())

        elif instruction in ["add", "sub", "ldm", "and", "or", "xor"]:
            if len(args) > 3:
                error("encoder", -1, f"expected 3 arguments got {len(args)}", toks, min(1, len(args) - 1))
                return 0
            return Encoder.build_rtype(INSTRUCTIONS[instruction], args[0].as_register(), args[1].as_register(), args[2].as_register())

        elif instruction in ["modinsbhv", "not", "neg", "mul", "div", "divu", "clz", "popcnt", "sllv", "srlv", "srav"]:
            if len(args) > 2:
                error("encoder", -1, f"expected 2 arguments got {len(args)}", toks, min(1, len(args) - 1))
                return 0
            return Encoder.build_rtype(1, INSTRUCTIONS[instruction], args[0].as_register(), args[1].as_register())

        elif instruction in ["mtflags", "mfflags", "mtlr", "mflr", "mtspc", "mfspc"]:
            if len(args) > 1:
                error("encoder", -1, f"expected 1 arguments got {len(args)}", toks, min(1, len(args) - 1))
                return 0
            return Encoder.build_rtype(1, 0xF, INSTRUCTIONS[instruction], args[0].as_register())

        elif instruction in ["cpyi0", "cpyi1", "cpyi2", "cpyi3"]:
            if len(args) > 2:
                error("encoder", -1, f"expected 2 arguments got {len(args)}", toks, min(1, len(args) - 1))
                return 0
            return Encoder.build_itype(INSTRUCTIONS[instruction], args[0].as_register(), args[1].as_imm())

        elif instruction in ["addi", "cmpi"]:
            if len(args) > 2:
                error("encoder", -1, f"expected 2 arguments got {len(args)}", toks, min(1, len(args) - 1))
                return 0
            return Encoder.build_itype(INSTRUCTIONS[instruction], args[0].as_register(), args[1].as_imm(), True)

        elif instruction in ["jmp", "jal"]:
            if len(args) > 1:
                error("encoder", -1, f"expected 1 arguments got {len(args)}", toks, min(1, len(args) - 1))
                return 0
            return Encoder.build_joff(INSTRUCTIONS[instruction], args[0].as_imm())
        else:
            raise RuntimeError(f"Unknown: {instruction} {args}")


class Instruction:
    content: str
    args: list[IArgument]

    def __init__(self, content, args):
        self.content = content
        self.args = args

    def __repr__(self):
        return f"[{self.content}, {self.args}]"


class Token:
    TYPE_INSTRUCTION = 1
    TYPE_IDENTIFIER = 2
    TYPE_CONSTANT = 3
    TYPE_RELCONST = 4
    TYPE_REGISTER = 5
    TYPE_MIB_ARG = 6
    TYPE_LABEL_DECL = 7
    TYPE_LBRACKET = 8
    TYPE_RBRACKET = 9
    TYPE_NEWLINE = 10

    tok_type = 0
    tok = ""

    def __init__(self, tok_type, tok):
        self.tok_type = tok_type
        self.tok = tok

    def tok_type_to_str(tok_type):
        match tok_type:
            case Token.TYPE_INSTRUCTION:
                return "Instruction"
            case Token.TYPE_IDENTIFIER:
                return "Identifier"
            case Token.TYPE_CONSTANT:
                return "Constant"
            case Token.TYPE_RELCONST:
                return "RelConst"
            case Token.TYPE_REGISTER:
                return "Register"
            case Token.TYPE_MIB_ARG:
                return "MIBArg"
            case Token.TYPE_LABEL_DECL:
                return "LabelDecl"
            case Token.TYPE_LBRACKET:
                return "LBracket"
            case Token.TYPE_RBRACKET:
                return "RBracket"
            case Token.TYPE_NEWLINE:
                return "Newline"
            case _:
                raise RuntimeError(f"Invalid Token Type ({tok_type})")

    def __repr__(self):
        return f"[{Token.tok_type_to_str(self.tok_type)}, {self.tok}]"


class Directive:
    content: str
    args: list[Token]

    def __init__(self, content, args):
        self.content = content
        self.args = args

    def __repr__(self):
        return f"[{self.content}, {self.args}]"


def error(file: str, where: int, what: str, tokens: list[Token], invalid_tok_idx: int) -> None:
    invalid_tok = tokens[invalid_tok_idx]
    tokens_to_str = ""
    rest_len = 0
    i = invalid_tok_idx
    while i < len(tokens):
        rest_len += len(tokens[i].tok)
        i += 1
    for i in range(len(tokens)):
        tok = tokens[i]
        if tok.tok_type == Token.TYPE_NEWLINE:
            break
        tokens_to_str += tok.tok + " "
        if i > invalid_tok_idx:
            rest_len += 1
    tokens_to_str = tokens_to_str.rstrip()
    where_str = ""
    if where != -1:
        where_str = f":{where}"
    message = f"""{file}{where_str}: error: {what}
        {tokens_to_str}
        {' ' * (len(tokens_to_str) - rest_len) + '^' + '~' * (len(tokens[invalid_tok_idx].tok) - 1)}
"""
    print(message)
    global errors
    errors += 1
    if errors >= 20:
        print("Too many errors... exiting")
        exit(1)


def line_bounds(tokens, i):
    j = i
    while j > 0:
        if tokens[j - 1].tok_type == Token.TYPE_NEWLINE:
            break
        j -= 1
    newline_idx = i
    while newline_idx < len(tokens):
        if tokens[newline_idx].tok_type == Token.TYPE_NEWLINE:
            break
        newline_idx += 1
    return j, newline_idx


class Assembler:
    code: str
    file: str

    def __init__(self, code: str, file: str) -> None:
        self.code = code
        self.file = file

    def assemble(self) -> list[int]:
        lines: list[str] = self.code.split("\n")
        tokens: list[Token] = []
        emitted_code = {}
        active_label = "__blank__"
        emitted_code[active_label] = []
        for raw_line in lines:
            line = strip_line(raw_line).replace(',', '') + " "
            accum = ""
            directive_mode = False
            directive_name_encountered = False
            i = 0
            while i < len(line):
                c = line[i]
                i += 1
                if c == "[":
                    continue
                elif c == "]":
                    continue
                # elif c == '$':
                #     j = i
                #     while j < len(line) and line[j] != ',':
                #         accum += line[j]
                #         j += 1
                #     i = j
                #     tokens.append(Token(Token.TYPE_CONSTANT, accum.rstrip()))
                #     accum = ""
                elif c == ' ':
                    if accum != "":
                        tok_type = 0
                        match accum[0]:
                            case '^':
                                tok_type = Token.TYPE_RELCONST
                            case '%':
                                tok_type = Token.TYPE_REGISTER
                                accum = accum[1:]
                                if accum == "":
                                    i = len(tokens) - 1
                                    j, newline_idx = line_bounds(tokens, i)
                                    toks = tokens[j:(newline_idx+1)]
                                    toks.append(Token(Token.TYPE_REGISTER, "%"))
                                    error(self.file, -1, "invalid register", toks, i - j + 1)
                                    continue
                                if accum == "sp":
                                    accum = "r15"
                                if accum[0] != 'r':
                                    i = len(tokens) - 1
                                    j, newline_idx = line_bounds(tokens, i)
                                    toks = tokens[j:(newline_idx+1)]
                                    toks.append(Token(Token.TYPE_REGISTER, "%"))
                                    error(self.file, -1, "invalid register", toks, i - j + 1)
                                    continue
                            case '$':
                                tok_type = Token.TYPE_CONSTANT
                            case '#':
                                tok_type = Token.TYPE_MIB_ARG
                        if accum[len(accum) - 1] == ":":
                            tok_type = Token.TYPE_LABEL_DECL
                            accum = accum[:-1]
                        elif accum[0] == '$':
                            accum = accum[1:]
                        elif tok_type == 0:
                            if accum in INSTRUCTIONS:
                                tok_type = Token.TYPE_INSTRUCTION
                            else:
                                tok_type = Token.TYPE_IDENTIFIER
                        tokens.append(Token(tok_type, accum))
                        accum = ""
                else:
                    accum += c
            tokens.append(Token(Token.TYPE_NEWLINE, ''))

        i = 0

        def cur() -> Token:
            nonlocal i
            if i >= len(tokens):
                return None
            return tokens[i]

        def consume() -> None:
            nonlocal i
            i += 1

        def peek() -> Token:
            nonlocal i
            if i + 1 >= len(tokens):
                return None
            return tokens[i + 1]
        # pprint(tokens, indent=4, width=100)

        while i < len(tokens):
            if i >= len(tokens):
                break
            # print(cur())
            if cur().tok_type == Token.TYPE_LABEL_DECL:
                active_label = cur().tok
                if active_label in emitted_code:
                    error(self.file, -1, "duplicate label declaration", [cur()], 0)
                emitted_code[active_label] = []
                consume()
            elif cur().tok_type == Token.TYPE_INSTRUCTION:
                instr = cur()
                args = []
                consume()
                while cur() is not None and cur().tok_type in [Token.TYPE_REGISTER, Token.TYPE_CONSTANT, Token.TYPE_RELCONST, Token.TYPE_MIB_ARG]:
                    if cur().tok_type == Token.TYPE_MIB_ARG:
                        parts = cur().tok[1:].split(":")
                        if parts[0] == '':
                            parts = []
                        # reverse it bitch
                        # the only instruction whose operands aren't DST,SRC so reverse it
                        # to get how CPU expects
                        if len(parts) != 2:
                            j, newline_idx = line_bounds(tokens, i)
                            error(self.file, -1, f"expected 2 parts to MIB arg, got {len(parts)}", tokens[j:(newline_idx+1)], i - j)
                            consume()
                            continue
                        args.append(IArgument(IArgument.TYPE_REGISTER, "r" + parts[1]))
                        args.append(IArgument(IArgument.TYPE_REGISTER, "r" + parts[0]))
                    elif cur().tok_type == Token.TYPE_REGISTER:
                        args.append(IArgument(IArgument.TYPE_REGISTER, cur().tok))
                    elif cur().tok_type == Token.TYPE_CONSTANT:
                        type_ = IArgument.TYPE_IMMEDIATE
                        val = cur().tok
                        if instr.tok == "ldm":
                            val = f"r{cur().tok}"
                            type_ = IArgument.TYPE_REGISTER
                        else:
                            val = eval(val)
                        args.append(IArgument(type_, val))
                    elif cur().tok_type == Token.TYPE_RELCONST:
                        args.append(cur())
                    consume()
                if instr.tok in ["sll", "srl", "sra"]:
                    args[1] = IArgument(IArgument.TYPE_REGISTER, "r" + str(args[1].arg_value))
                emitted_code[active_label].append(Instruction(instr, args))
            elif cur().tok_type == Token.TYPE_NEWLINE:
                consume()
            elif cur().tok_type == Token.TYPE_IDENTIFIER and cur().tok.startswith("."):
                directive = cur().tok
                consume()
                args = []
                while cur().tok_type != Token.TYPE_NEWLINE:
                    args.append(cur())
                    consume()
                if directive == ".repdiw":
                    if len(args) != 2:
                        j, newline_idx = line_bounds(tokens, i)
                        error(self.file, -1, f"expected 2 arguments, got {len(args)}", tokens[j:(newline_idx+1)], i - j - 1)
                        continue
                    if not is_number(args[1].tok, {}):
                        j, newline_idx = line_bounds(tokens, i)
                        error(self.file, -1, f"expected constant expression: {args[1].tok}", tokens[j:(newline_idx+1)], i - j - 1)
                        continue
                    for _ in range(eval(args[1].tok, eval_safe_globals)):
                        emitted_code[active_label].append(Directive(Token(Token.TYPE_IDENTIFIER, ".diw"), [args[0]]))
                else:
                    emitted_code[active_label].append(Directive(Token(Token.TYPE_IDENTIFIER, directive), args))
            else:
                j, newline_idx = line_bounds(tokens, i)
                error(self.file, -1, "unexpected token", tokens[j:(newline_idx+1)], i - j)
                consume()

        accum = 0
        labels_offset = {}
        for label, code in emitted_code.items():
            labels_offset[label] = accum
            accum += len(code)

        origin = 0

        # Label resolution pass
        instructions_encountered = 0
        for _, code in emitted_code.items():
            for i, ins in enumerate(code):
                label_locals = {}
                for label_name, offset in labels_offset.items():
                    label_locals[label_name] = labels_offset[label_name] - instructions_encountered
                if isinstance(ins, Directive):
                    toks = [ins.content] + ins.args
                    name = ins.content.tok
                    if name == ".org":
                        if len(ins.args) != 1 or not is_number(ins.args[0].tok, {}):
                            error(self.file, -1, ".org needs one number", toks, min(1, len(toks) - 1))
                            continue
                        origin = eval(ins.args[0].tok, eval_safe_globals)
                    elif name == ".diw":
                        if len(ins.args) > 1:
                            error(self.file, -1, "too many arguments to directive", toks, len(ins.args))
                            continue
                        elif len(ins.args) < 1:
                            error(self.file, -1, "not enough arguments to directive", toks, 0)
                            continue
                        elif not is_number(ins.args[0].tok, label_locals):
                            error(self.file, -1, "argument not a number", toks, 1)
                            continue
                        elif eval(ins.args[0].tok, eval_safe_globals, label_locals) > 65535 or eval(ins.args[0].tok, eval_safe_globals, label_locals) < 0:
                            error(self.file, -1, "argument out of range for word", toks, 1)
                            continue
                        code[i] = Instruction(Token(Token.TYPE_IDENTIFIER, name), [IArgument(IArgument.TYPE_IMMEDIATE, eval(ins.args[0].tok, eval_safe_globals, label_locals) & 0xFFFF)])
                        instructions_encountered += 1
                    # elif name == ".repdiw":
                    #     if len(ins.args) != 2:
                    #         error(self.file, -1, ".repdiw needs 2 arguments", toks, min(1, len(toks) - 1))
                    #         continue
                    #     t = ins.args[0].tok.strip("^")
                    #     if not (is_number(t) or t in labels_offset):
                    #         error(self.file, -1, "argument not a number or label", toks, 1)
                    #         continue
                    continue
                for j, arg in enumerate(ins.args):
                    if isinstance(arg, IArgument):
                        continue
                    toks = [ins.content]
                    for arg2 in ins.args:
                        toks.append(arg2)
                    label = arg.tok.strip("^")
                    if label not in labels_offset or not is_number(label, label_locals):
                        error(self.file, -1, "label not found", toks, 1)
                        continue
                    value = None
                    if is_number(label, label_locals):
                        value = eval(label, eval_safe_globals, label_locals)
                    else:
                        if arg.tok_type == Token.TYPE_CONSTANT:
                            value = origin + labels_offset[label]
                        else:
                            value = labels_offset[label] - instructions_encountered - 1
                    ins.args[j] = IArgument(IArgument.TYPE_IMMEDIATE, value)
                    # if ins.content.tok_type == Token.TYPE_IDENTIFIER:
                    #     if ins.content.tok == ".org":
                    #         if not is_number(ins.args[0].tok):
                    #             error(self.file, -1, "argument not a number or label", toks, 1)
                    #         else:
                    #             origin = eval(ins.args[0].tok, eval_safe_globals)
                    #     elif ins.content.tok == ".repdiw":
                    #         if len(ins.args) > 2:
                    #             error(self.file, -1, "too many arguments to directive", toks, len(ins.args) - 1)
                    #         if not (is_number(ins.args[0]) or ins.args[0] in labels_offset):
                    #             print("Incorrect:", toks)
                    #             print("also:", ins)
                    #             error(self.file, -1, "argument not a number or label", toks, 1)
                instructions_encountered += 1

        instructions: list[int] = []
        # pprint(emitted_code, indent=4, width=100)

        # Emission
        for _, code in emitted_code.items():
            i = 0
            while i < len(code):
                instr = code[i]
                if instr.content.tok_type not in [Token.TYPE_INSTRUCTION, Token.TYPE_REGISTER, Token.TYPE_CONSTANT]:
                    if instr.content.tok_type == Token.TYPE_IDENTIFIER and instr.content.tok.startswith("."):
                        directive = instr.content.tok
                        i += 1
                        if directive == ".org":
                            pass
                        elif directive == ".diw":
                            val = None
                            if isinstance(instr.args[0], Token):
                                val = int(instr.args[0].tok)
                            elif isinstance(instr.args[0], IArgument):
                                val = instr.args[0].as_imm()
                            instructions.append(val & 0xFFFF)
                        # elif directive == ".repdiw":
                        #     code
                        #     print(instr.content, instr.args)
                        #     i += 2
                        else:
                            error(self.file, -1, "unrecognized directive", [instr.content], 0)
                            i += 1
                        continue
                    print(f"(FATAL) not ideal: {instr.content}")
                    exit(1)
                value = Encoder.encode(instr.content.tok, instr.args) & 0xFFFF
                # # As little endian
                # value = ((value & 0xFF) << 8) | ((value >> 8) & 0xFF)
                instructions.append(value)
                i += 1

        if errors > 0:
            print(f"{errors} error(s) were emitted, cannot continue.")
            exit(errors)

        return instructions


def main() -> int:
    ap = argparse.ArgumentParser(description="SSR-ASM")
    ap.add_argument('input', nargs='?')
    ap.add_argument('-o', '--output', required=True)
    args = ap.parse_args()

    if not args.input:
        # for the trolls we use the same erroring system
        toks = []
        for arg in sys.argv:
            toks.append(Token(Token.TYPE_IDENTIFIER, arg))
        error("cli", -1, "expected input file", toks, 0)
        return -1

    code: str
    with open(args.input, "r") as f:
        code = f.read().strip()
        f.close()

    assembler = Assembler(code, args.input)
    assembled: list[int] = assembler.assemble()

    with open(args.output, "wb") as f:
        for i in assembled:
            f.write(struct.pack("<H", i))
        f.close()

    print(f"Assembled into {len(assembled)} IWDs ({len(assembled) * 2} bytes)")
    return 0


if __name__ == "__main__":
    exit(main())
