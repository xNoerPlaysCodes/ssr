# Preamble
# Hardware
## Registers
- One 32-bit Program Counter.
- Sixteen 32-bit Integer GPRs

Reset value for all registers, except the following, is undefined.

|Register|Reset Value|
|--------|-----------|
|PC|0x1000|
|CR0|0|
|FLAGS.CLSB|0|
|FLAGS.CGRB|0|
|FLAGS.CEB|0|
|CR0.IB|0|
|CR0.PLB|0|
|EXCI.EARG|0|
|EXCI.ACTIVE|0|
|EXCI.EID|0|

|Moniker|Conventional/HW Usage|
|-------|--------------|
|R0|Always read as 0, writes are ignored|
|R1..R15|GPRs|

|Moniker|Width|Usage|
|-------|-----|-----|
|PC|32 bits|Program Counter|
|SSP|32 bits|Saved Stack Pointer|
|SPC|32 bits|Saved PC|
|CR0|32 bits|Configuration Register|
|HI|32 bits|HIGH part of mul / remainder of division|
|LO|32 bits|LOW part of mul / quotient of division|
|EXCI|32 bits|Exception Info|
|LR|32 bits|Link Register|
|KSP|32 bits|Kernel Stack Pointer|
|FLAGS|8 bits|FLAGS|

### CR0 Layout
|Bit|Moniker|Usage|
|---|-------|-----|
|31..2|...|Reserved|
|1|IB|Master Interrupt Control Bit|
|0|PLB|Privilege control Bit|

### EXCI Layout
|Bit|Moniker|Usage|
|---|-------|-----|
|31..16|EARG|Exception Argument (if any)|
|15..11|...|Reserved|
|10|ACTIVE|Exception Active|
|9..0|EID|Latest Exception ID|

### FLAGS Layout
|Bit|Mnemonic|Moniker|Usage|
|---|--------|-------|-----|
|7..4|...|...|Reserved|
|3|CLSB|Comparison Less Bit|computed from cmp,cmpu,cmpi|
|2|CGRB|Comparison Greater Bit|computed from cmp,cmpu,cmpi|
|1|CEB|Comparison Equal Bit|computed from cmp,cmpu,cmpi|
|0|...|...|Reserved|

## Exceptions
|Range|Type|
|--------|----|
|0..15|CPU Exceptions|
|16..511|Hardware Interrupts|
|512..1023|System Calls|

(CPU Exceptions)
|EID|Exception|
|---|---------|
|x0|IllegalInstruction|
|x1|ReservedInstruction|
|x2|InsufficientPrivileges|
|x3|DivisionError|
|x4|ArithmeticError|
|x5|InvalidPMIODeviceAccess|
|x6|MisalignedMemoryAccess|
|x7|InvalidCR0Value|
|x8|InvalidMIBUsage|
|x9|Reserved|
|xA|Reserved|
|xB|Reserved|
|xC|Reserved|
|xD|Reserved|
|xE|Reserved|
|xF|Reserved|

# LDM Effective Address Calculation
```
ldm %dst, [%reg, $off]
EA = (reg) + (N_bytes * off)
```

# Encoding
## Types
### R-Type
|Bit Range|Use|
|---------|---|
|15|I-Type/R-Type (1)|
|14..12|Opcode|
|11..8|rD (Register Destination)|
|7..4|rB (Register B)|
|3..0|rA (Register A)|

### I-Type
Immediate: 
|Bit Range|Use|
|---------|---|
|15|I-Type/R-Type (0)|
|14..12|Opcode|
|11..8|Register|
|7..0|Immediate|

### Jump Offset (also I-Type)
Immediate: 
|Bit Range|Use|
|---------|---|
|15|I-Type/R-Type (0)|
|14..12|Opcode|
|11..0|Offset|

# ISA
> [!NOTE]
> Instructions marked with * are only available while PLB is unset, i.e. in a privileged context only
## R-Type
|Opcode|Moniker|Usage|
|------|-------|-----|
|000|EXTRA|Instruction Group|
|001|EXTRA2|Instruction Group|
|010|ADD|Addition|
|011|SUB|Subtract|
|100|LDM|Load Memory|
|101|AND|Bitwise AND|
|110|OR|Bitwise OR|
|111|XOR|Bitwise XOR|

### EXTRA
Use field rD as index, rB & rA as arguments

> [!NOTE]
> JMP instructions in this section combine rA and rB fields to get an 8-bit immediate.
> SLL, SRL, SRA use the rA field as a literal.

|Opcode|Moniker|Usage|
|------|-------|-----|
|x0|CMP|Compare|
|x1|CMPU|Compare Unsigned|
|x2|...|Given below|
|x3|JE|JMP on Equal|
|x4|JNE|JMP on Not Equal|
|x5|JGR|JMP on Greater|
|x6|JLS|JMP on Lesser|
|x7|JGE|JMP on Greater or Equal|
|x8|JLE|JMP on Lesser or Equal|
|x9|IN*|Read Port|
|xA|OUT*|Write Port|
|xB|XCHG|Exchange|
|xC|STM|Store Memory|
|xD|SLL|Shift Left Logical|
|xE|SRL|Shift Right Logical|
|xF|SRA|Shift Right Arithmetic|

#### DST = 0010
Use field rB as index, rA as argument
|Opcode|Moniker|Usage|
|------|-------|-----|
|x0|SEXTB|Sign Extend Byte|
|x1|SEXTH|Sign Extend HalfWord|
|x2|JMPR|JMP Register|
|x3|JALR|JMP and Link Register|
|x4|INT|Interrupt|
|x5|MTCR0*|Move To CR0|
|x6|MFCR0*|Move From CR0|
|x7|MFSSP*|Move From SSP|
|x8|MFEXCI*|Move From Exception Info|
|x9|MFHI|Move From HI|
|xA|MTHI|Move To HI|
|xB|MFLO|Move From LO|
|xC|MTLO|Move To LO|
|xD|MTKSP*|Move To Kernel SP|
|xE|CPUID|CPU Identification|
|xF|...|Given below|

##### rB = 1111
Use field rA as index
|Opcode|Moniker|Usage|
|------|-------|-----|
|x0|EI*|Enable Interrupts|
|x1|DI*|Disable Interrupts|
|x2|IRET*|Interrupt Return (from SPC)|
|x3|RET|Return|
|x4|HALT*|Halt until interrupt|
|x5|NOP|No-op|
|x6..xF|...|Reserved|

### EXTRA2
Use field rD as index, rA & rB as arguments
|Opcode|Moniker|Usage|
|------|-------|-----|
|x0|MODINSBHV|Modify NEXT Instruction Behaviour|
|x1|NOT|Bitwise NOT|
|x2|NEG|Arithmetic NEGATE|
|x3|MUL|Multiply|
|x4|DIV|Divide Signed|
|x5|DIVU|Divide Unsigned|
|x6|CLZ|Count Leading Zeroes|
|x7|POPCNT|Population Count|
|x8|SLLV|Shift Left Logical Variable|
|x9|SRLV|Shift Right Logical Variable|
|xA|SRAV|Shift Right Arithmetic Variable|
|xB..xE|...|Reserved|
|xF|...|Given below|

#### rD = 1111
Use field rB as index, rA as argument
|Opcode|Moniker|Usage|
|------|-------|-----|
|x0|MTFLAGS|Move To FLAGS|
|x1|MFFLAGS|Move From FLAGS|
|x2|MTLR*|Move To LR|
|x3|MFLR*|Move From LR|
|x4|MTSPC*|Move To SPC|
|x5|MFSPC*|Move From SPC|
|x6|ZEXTB|Zero Extend Byte|
|x7|ZEXTH|Zero Extend Halfword|
|x8..xF|...|Reserved|

## I-Type
|Opcode|Moniker|Usage|
|------|-------|-----|
|000|CPYI0|Copy Immediate to ByteBoundary 0|
|001|CPYI1|Copy Immediate to ByteBoundary 1|
|010|CPYI2|Copy Immediate to ByteBoundary 2|
|011|CPYI3|Copy Immediate to ByteBoundary 3|
|100|ADDI|Add with Immediate|
|101|CMPI|Compare with Immediate|
|110|JMP|JMP offset|
|111|JAL|JMP and Link offset|

# Instruction Reference
## ADD
```
reg[rD] = reg[rB] + reg[rA]
```

## SUB
```
reg[rD] = reg[rB] - reg[rA]
```

## LDM
```
reg[rD] = mem[EA]
```

## AND
```
reg[rD] = reg[rB] & reg[rA]
```

## OR
```
reg[rD] = reg[rB] | reg[rA]
```

## XOR
```
reg[rD] = reg[rB] ^ reg[rA]
```

## CMP
```
FLAGS.CEB = reg[rB] == reg[rA]
FLAGS.CGRB = signed(reg[rB]) > signed(reg[rA])
FLAGS.CLSB = signed(reg[rB]) < signed(reg[rA])
```

## CMPU
```
FLAGS.CEB = reg[rB] == reg[rA]
FLAGS.CGRB = reg[rB] > reg[rA]
FLAGS.CLSB = reg[rB] < reg[rA]
```

## JE
```
if FLAGS.CEB:
    TGT = (rB << 4) | (rA)
    PC += signed(TGT)
```

## JNE
```
if not FLAGS.CEB:
    TGT = (rB << 4) | (rA)
    PC += signed(TGT)
```

## JGR
```
if FLAGS.CGRB:
    TGT = (rB << 4) | (rA)
    PC += signed(TGT)
```

## JLS
```
if FLAGS.CLSB:
    TGT = (rB << 4) | (rA)
    PC += signed(TGT)
```

## JGE
```
if FLAGS.CEB and FLAGS.CGRB:
    TGT = (rB << 4) | (rA)
    PC += signed(TGT)
```

## JLE
```
if FLAGS.CEB and FLAGS.CLSB:
    TGT = (rB << 4) | (rA)
    PC += signed(TGT)
```

## IN
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

PMIO = ?
if MIB_AccessWidth == (32 or default):
    PMIO = PMIO32
elif MIB_AccessWidth == 16:
    PMIO = PMIO16
elif MIB_AccessWidth == 8:
    PMIO = PMIO8

reg[rB] = PMIO[reg[rA]]
```

## OUT
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

PMIO = ?
if MIB_AccessWidth == (32 or default):
    PMIO = PMIO32
elif MIB_AccessWidth == 16:
    PMIO = PMIO16
elif MIB_AccessWidth == 8:
    PMIO = PMIO8

PMIO[reg[rB]] = reg[rA]
```

## XCHG
```
TMP = reg[rA]
reg[rA] = reg[rB]
reg[rB] = TMP
```

## STM
```
mem = ?
if MIB_AccessWidth == (32 or default):
    mem = mem32
elif MIB_AccessWidth == 16:
    mem = mem16
elif MIB_AccessWidth == 8:
    mem = mem8

mem[reg[rB]] = reg[rA]
```

## SLL
```
reg[rB] = reg[rB] << rA
```

## SRL
```
reg[rB] = reg[rB] >> rA
```

## SRA
```
reg[rB] = unsigned(signed(reg[rB]) >> rA)
```

## SEXTB
```
reg[rA] = propagate(reg[rA][7], [31..8])
```

## SEXTH
```
reg[rA] = propagate(reg[rA][15], [31..16])
```

## JMPR
```
PC = reg[rA]
```

## JALR
```
LR = PC
PC = reg[rA]
```

## INT
```
request reg[rA], 0
```

## MTCR0
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

if writable(cr0, reg[rA]):
    cr0 = reg[rA]
else:
    request InvalidCR0Value, 0
```

## MFCR0
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

reg[rA] = cr0
```

## MFSSP
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

reg[rA] = SSP
```

## MFEXCI
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

reg[rA] = EXCI
```

## MFHI
```
reg[rA] = HI
```

## MTHI
```
HI = reg[rA]
```

## MFLO
```
reg[rA] = LO
```

## MTLO
```
LO = reg[rA]
```

## MTKSP
```
KSP = reg[rA]
```

## CPUID
```
CPUID = CPUID_Compute(reg[rA])
reg[rA] = CPUID
```

## EI
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

CR0.IB = 1
```

## DI
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

CR0.IB = 0
```

## IRET
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

PC = SPC
R15 = SSP
EXCI[10] = 0
EXCI[31..16] = 0
CR0.IB = 0
```

## RET
```
PC = LR
```

## HALT
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

NOP
```

## NOP
```
NOP
```

## MODINSBHV
See reference emulator SSREMU and MODINSBHV section in the SPEC.

## NOT
```
reg[rB] = flip(reg[rA])
```

## NEG
```
reg[rB] = flip(reg[rA]) + 1
```

## MUL
```
RES64 = reg[rB] * reg[rA]
HI = RES64[63..32]
LO = RES64[31..0]
```

## DIV, DIVU
Coming soon

## CLZ
```
reg[rB] = CLZ(reg[rA])
```

## POPCNT
```
reg[rB] = POPCNT(reg[rA])
```

## SLLV
```
reg[rB] = reg[rB] << reg[rA][4..0]
```

## SRLV
```
reg[rB] = reg[rB] >> reg[rA][4..0]
```

## SRAV
```
reg[rB] = unsigned(signed(reg[rB]) >> reg[rA][4..0])
```

## MTFLAGS
```
reg[rA][7..0] = FLAGS
```

## MFFLAGS
```
FLAGS = reg[rA]
```

## MTLR
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

LR = reg[rA]
```

## MFLR
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

reg[rA] = LR
```

## MTSPC
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

SPC = reg[rA]
```

## MFSPC
```
if not (CR0.PLB == 0):
    request InsufficientPrivileges, 0

reg[rA] = SPC
```

## ZEXTB
```
reg[rA][31::8] = 0
```

## ZEXTH
```
reg[rA][31::16] = 0
```

## CPYI0
```
reg[reg][7..0] = imm
```

## CPYI1
```
reg[reg][15..8] = imm
```
## CPYI2
```

reg[reg][23..16] = imm
```

## CPYI3
```
reg[reg][31..24] = imm
```

## ADDI
```
if MIB_AddImmediateType == (Signed or default):
    reg[reg] += sext32(imm)
elif MIB_AddImmediateType == Unsigned:
    reg[reg] += imm
```

## CMPI
```
if MIB_ComparisonType == (Signed or default):
    FLAGS.CEB = reg[reg] == imm
    FLAGS.CGRB = signed(reg[reg]) > sext32(imm)
    FLAGS.CLSB = signed(reg[reg]) < sext32(imm)
```

## JMP
```
TGT = (reg << 8) | imm
PC += sext32(TGT)
```

## JAL
```
TGT = (reg << 8) | imm
LR = PC
PC += sext32(TGT)
```

# MODINSBHV
> [!NOTE]
> rB or rA having a value of 0 is illegal.
> rA is the class, rB is the modifier

|rA|Usage|
|--|-----|
|x1|Access Width|
|x2|Overflow Type|
|x3|Comparison Type|
|x4|Add Immediate Type|
|x5..xF|Reserved|

## Access Width
|rB|Usage|
|--|-----|
|x1|32-bit|
|x2|16-bit|
|x3|8-bit|
|x4..xF|Undefined|

## Overflow/Comparison Type
|rB|Usage|
|--|-----|
|x1|Unsigned|
|x2|Signed|
|x3..xF|Undefined|

# CPUID
|Leaf|Returns|
|----|------|
|x0|Capabilities|
|...|Reserved|

## Capabilities
|Bit(s)|Usage|
|------|-----|
|0|DIV/DIVU supported|
|1..31|Reserved|

# Software
## Assembly Syntax
```
; Comments
.directive
.directive args...

strlen:
    clr %vret
strlen_loop:
    #byte ldm %t0, [%a0, $0] ; expanded to 2 instructions
    cmp %t0, %r0
    addi %vret, $1
    addi %a0, $1
    jne ^strlen_loop
strlen_exit:
    subi %vret, $1
    ret

_entry:
    ei
    di
    cpuid %r0
    subi %sp, $128
    ldm %r1, [%sp, $0]
    jal ^strlen
hang:
    di
    halt
    jmp ^hang
```

## ABI

|Register|Alias|Usage|
|--------|-----|-----|
|R1..R6|A0..A5|Integer Arguments|
|R6|VRET|32-bit Value Returned|
|R5:R6|N/A|64-bit Value Returned (R6 low, R5 high)|
|R7..R10|T0..T3|Callee Unsaved (Temporaries)|
|R11..R14|S0..S3|Callee Saved|
|R15|SP|Stack Pointer|

> [!NOTE]
> The stack is software-managed, but R15 is the conventional stack pointer.
