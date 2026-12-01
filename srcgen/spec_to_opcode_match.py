md = """
|nop|No-op|NOP|x00|
|(RESERVED)|(RESERVED)|...|x01|
|(RESERVED)|(RESERVED)|...|x02|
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
|b|Branch unconditionally (details...)|Control Flow|x14|
|beq|Branch on CMPEQB|Control Flow|x15|
|bneq|Branch on CMPNEQB|Control Flow|x16|
|bgr|Branch on CMPGRB|Control Flow|x17|
|bls|Branch on CMPLSB|Control Flow|x18|
|bgreq|Branch on CMPGREQB|Control Flow|x19|
|blseq|Branch on CMPLSEQB|Control Flow|x1A|
|and|Bitwise AND|Bitwise|x1B|
|or|Bitwise OR|Bitwise|x1C|
|xor|Bitwise XOR|Bitwise|x1D|
|neg|Bitwise NEGATE|Bitwise|x1E|
|sll|Shift Left Logical|Bitwise|x1F|
|srl|Shift Right Logical (ZE)|Bitwise|x20|
|sra|Shift Right Arithmetic (SE)|Bitwise|x21|
|push|Push on stack|Stack|x22|
|pop|Pop from stack|Stack|x23|
|bl|Branch and Link|Control Flow|x24|
|swpl|Switch Privileged|Hardware|x25|
|swupl*|Switch Unprivileged|Hardware|x26|
|ld8|Load 8-bits|Memory|x27|
|ld16|Load 16-bits|Memory|x28|
|ld32|Load 32-bits|Memory|x29|
|ld64^|Load 64-bits|Memory|x2A|
|sext|Sign Extend Register|Bitwise|x2B|
|svrg*|Save Registers|Hardware|x2C|
|xchgsel|Exchange Selections|Hardware|x2D|
|xchg|Exchange Registers|Hardware|x2E|
|sis*|Set Interrupt State|Hardware|x2F|
|out8*|Write byte to port|External Hardware|x30|
|out16*|Write word to port|External Hardware|x31|
|out32*|Write dword to port|External Hardware|x32|
|out64*^|Write qword to port|External Hardware|x33|
|in8*|Read byte from port|External Hardware|x34|
|in16*|Read word from port|External Hardware|x35|
|in32*|Read qword from port|External Hardware|x36|
|in64*^|Read qword from port|External Hardware|x37|
|inc|Increment|Arithmetic|x38|
|dec|Decrement|Arithmetic|x39|
|st8|Store 8-bits|Memory|x3A|
|st16|Store 16-bits|Memory|x3B|
|st32|Store 32-bits|Memory|x3C|
|st64^|Store 64-bits|Memory|x3D|
"""


def build(a, b):
    return f"case \"{a}\":\n    return [{b}]"


for line in md.split("\n"):
    parts = line.split("|")
    if len(parts) < 5:
        continue
    if parts[1] == "d":
        continue
    print(build(parts[1].strip('*^'), f"0{parts[4]}"))
    # print(f"X({parts[1].strip('*')})")
