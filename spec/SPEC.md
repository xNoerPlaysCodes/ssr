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
|FLAGS.IB|0|
|FLAGS.CLSB|0|
|FLAGS.CGRB|0|
|FLAGS.CEB|0|
|FLAGS.PLB|0|
|EXCI.EARG|0|
|EXCI.ACTIVE|0|
|EXCI.EID|0|

|Moniker|Conventional/HW Usage|
|-------|--------------|
|R0|(HW) Always read as 0, writes are ignored|
|R1..R6|First 6 integer arguments to functions|
|R5|Integer return value (HI 32 if RET 64)|
|R6|Integer return value (LO 32)|
|R7..R10|Unsaved registers (scratch for callee)|
|R11..R14|Saved registers (saved by callee)|
|R15|Stack Pointer|

|Moniker|Width|Usage|
|-------|-----|-----|
|PC|32 bits|PC|
|SSP|32 bits|Saved Stack Pointer|
|SPC|32 bits|Saved PC|
|CR0|32 bits|Configuration Register|
|HI|32 bits|HI|
|LO|32 bits|LO|
|EXCI|32 bits|Exception Info|
|LR|32 bits|Link Register|
|KSP|32 bits|Kernel Stack Pointer|
|FLAGS|8 bits|FLAGS|

### CR0 Layout
|Bit|Moniker|Usage|
|---|-------|-----|
|31..0|...|Reserved|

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
|7|IB|Interrupt Bit|0=Disabled, 1=Enabled|
|6..4|...|...|Reserved|
|3|CLSB|Comparison Less Bit|computed from cmp|
|2|CGRB|Comparison Greater Bit|computed from cmp|
|1|CEB|Comparison Equal Bit|computed from cmp|
|0|PLB|Privilege Bit|0=Privileged, 1=Unprivileged|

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
|xE|CPUID|CPUID (arg rA, returns in rA)|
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
|x3|MUL|Multiply (HI, LO) = rB * rA|
|x4|DIV|Divide (REM=HI, QUT=LO) = rB / rA|
|x5|DIVU|Divide unsigned (REM=HI, QUT=LO) = rB / rA|
|x6|CLZ|Count Leading Zeroes of rA, into rB|
|x7|POPCNT|Population Count of rA, into rB|
|x8|SLLV|Shift Left Logical Variable|
|x9|SRLV|Shift Right Logical Variable|
|xA|SRAV|Shift Right Arithmetic Variable|
|xB..xE|...|Reserved|
|xF|...|Given below|

#### rD = 1111
Use field rB as index, rA as argument
|Opcode|Moniker|Usage|
|------|-------|-----|
|x0|MTFLAGS*|Move To FLAGS|
|x1|MFFLAGS*|Move From FLAGS|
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

# MODINSBHV
> [!NOTE]
> rB or rA having a value of 0 is illegal.
> rA is the class, rB is the modifier

|rA|Usage|
|--|-----|
|x1|Access Width|
|x2|Overflow Type|
|x3|Comparison Type|
|x4..xF|Reserved|

## Access Width
|rB|Usage|
|--|-----|
|x1|32-bit|
|x2|16-bit|
|x3|8-bit|
|x3..xF|Undefined|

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

# Memory Mapped Hardware Structures
At the highest address of usable memory a hardware configuration structure for the kernel lies, its layout is:
```c
struct ssr_hw_cfg {
    // TODO: Yeah
};
```

# Software
## Assembly Syntax
```
; Comments
.directive
.directive args...

strlen:
    clr %r6
strlen_loop:
    #byte ldm %r7, [%r1, $0]
    cmp %r7, %r0
    addi %r6, $1
    addi %r1, $1
    jne ^strlen_loop
strlen_exit:
    ret

_entry:
    cpuid %r0 ; for the trolls
    addi %sp, $-128
    ldm %r1, [%sp, $0]
    jal ^strlen
hang:
    di
    halt
    jmp ^hang
```
