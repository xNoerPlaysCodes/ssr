md = """
|nop|No-op|NOP|x00|
|(RESERVED)|(RESERVED)|Prefix|x01|
|(RESERVED)|(RESERVED)|Prefix|x02|
|swwdsz*|Switch Word Size|Hardware|x03|
|add|Addition (w/o overflow checking)|Arithmetic|x04|
|addo|Addition (w/ overflow checking)|Arithmetic|x05|
|sub|Subtraction (w/o overflow checking)|Arithmetic|x06|
|subo|Subtraction (w/ overflow checking)|Arithmetic|x07|
|mul|Multiplication (w/o overflow checking)|Arithmetic|x08|
|mulo|Multiplication (w/ overflow checking)|Arithmetic|x09|
|div|Division (w/o overflow checking)|Arithmetic|x0A|
|divo|Division (w/ overflow checking)|Arithmetic|x0B|
|cpy|Copy value into a register|Data|x0C|
|clrcmp|Clear ALL comparison flags from FLAGS|Data|x0D|
|cmpeq|Set CMPEQB according to the two arguments|Comparison|x0E|
|cmpneq|Set CMPNEQB according to the two arguments|Comparison|x0F|
|cmpgr|Set CMPGRB according to the two arguments|Comparison|x10|
|cmpls|Set CMPLSB according to the two arguments|Comparison|x11|
|cmpgreq|Set CMPGREQB according to the two arguments|Comparison|x12|
|cmplseq|Set CMPLSEQB according to the two arguments|Comparison|x13|
|cmpeq|Set CMPEQB according to the two arguments|Comparison|x14|
|cmpeq|Set CMPEQB according to the two arguments|Comparison|x15|
|b|Branch unconditionally (details...)|Control Flow|x16|
|beq|Branch on CMPEQB|Control Flow|x17|
|bneq|Branch on CMPNEQB|Control Flow|x18|
|bgr|Branch on CMPGRB|Control Flow|x19|
|bls|Branch on CMPLSB|Control Flow|x1A|
|bgreq|Branch on CMPGREQB|Control Flow|x1B|
|blseq|Branch on CMPLSEQB|Control Flow|x1C|
|and|Bitwise AND|Bitwise|x1D|
|or|Bitwise OR|Bitwise|x1E|
|xor|Bitwise XOR|Bitwise|x1F|
|neg|Bitwise NEGATE|Bitwise|x20|
|sll|Shift Left Logical|Bitwise|x21|
|srl|Shift Right Logical|Bitwise|x22|
|sra|Shift Right Arithmetic|Bitwise|x23|
|push|Push to stack|Stack|x24|
|pop|Pop from stack|Stack|x25|
|bl|Branch and Link|Control Flow|x26|
|swpl|Switch Privileged|Hardware|x27|
|swupl*|Switch Unprivileged|Hardware|x28|
|ld8|Load 8-bits|Memory|x29|
|ld16|Load 16-bits|Memory|x2A|
|ld32|Load 32-bits|Memory|x2B|
|ld64|Load 64-bits|Memory|x2C|
|sext|Sign Extend Register|Bitwise|x2D|
|svrg*|Save Registers|Hardware|x2E|
|xchgsel|Exchange Selections|Hardware|x2F|
|xchg|Exchange Registers|Hardware|x30|
|sis*|Set Interrupt State|Hardware|x31|
|out8*|Write byte to port|External Hardware|x32|
|out16*|Write word to port|External Hardware|x33|
|out32*|Write dword to port|External Hardware|x34|
|out64*|Write qword to port|External Hardware|x35|
|in8*|Read byte from port|External Hardware|x36|
|in16*|Read word from port|External Hardware|x37|
|in32*|Read qword from port|External Hardware|x38|
|in64*|Read qword from port|External Hardware|x39|
|inc|Increment|Arithmetic|x3A|
|dec|Decrement|Arithmetic|x3B|
"""


def build(a, b):
    return f"case \"{a}\":\n    return [{b}]"


for line in md.split("\n"):
    parts = line.split("|")
    if len(parts) < 5:
        continue
    if parts[1] == "d":
        continue
    print(build(parts[1].strip('*'), f"0{parts[4]}"))
    # print(f"X({parts[1].strip('*')})")
