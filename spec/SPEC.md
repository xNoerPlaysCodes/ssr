# Preamble
This document uses the following possibly ambiguous terms. To clarify them:
- Byte
    - Collection of 8 bits
- Word
    - Collection of 16 bits arranged in Little Endian order
- DWord
    - Collection of 32 bits arranged in Little Endian order
- QWord
    - Collection of 64 bits arranged in Little Endian order

The document has a few assembly snippets for SSR, only syntax for SSR-ASM assembler is provided. More information about SSR-ASM is given at the end.

# Hardware
## Registers
### 64-bit mode
- One 64-bit Program Counter.
- Thirty-two 64-bit Integer GPRs
- Thirty-two 64-bit Floating Point Registers.

|Moniker|Hardware Usage|
|-------|--------------------------------|
|R0|Always read as 0, writes are ignored.|
|R1..R29|Any|
|R30|Link Register|
|R31|Stack Pointer|
|F0..F31|FP Operations|
|PC|Program Counter (Inaccessible)|

### 32-bit mode
- One 32-bit Program Counter.
- Sixty-four 32-bit Integer GPRs.
- Sixty-four 32-bit Floating Point Registers.

|Moniker|Hardware Usage|
|-------|-----|
|R0|Always read as 0, writes are ignored.|
|R1..R29|Any|
|R30|Link Register|
|R31|Stack Pointer|
|R32..R63|Any|
|F0..F63|FP Operations|
|PC|Program Counter (Inaccessible)|

### Common in both
**NOTE:** To access these registers dedicated instructions are used, if the width of the register is less than the CPU's word size it will be zero extended if loading into register or memory is done.

|Moniker|Width|Usage|
|-------|-----|-----|
|SPC|WDSZ|Saved PC|
|SSP|WDSZ|Saved SP|
|EXCEPTION|8 bits|Contains the CPU's exception state|
|FLAGS|8 bits|Contains some flags pertaining to the CPU's operation mode and computed comparison flags as well.|
|INTID|8 bits|Contains interrupt ID|

***WDSZ** refers to the CPU's active word size*
### FLAGS Layout
|Bit|Mnemonic|Moniker|Usage|
|---|--------|-------|-----|
|7|IB|Interrupt Bit|0=Disabled, 1=Enabled|
|6|CMPLSEQB|Comparison Less than or Equal to Bit|computed from cmplseq|
|5|CMPGREQB|Comparison Greater than or Equal to Bit|computed from cmpgreq|
|4|CMPLSB|Comparison Less than Bit|computed from cmpls|
|3|CMPGRB|Comparison Greater than Bit|computed from cmpgr|
|2|CMPNEQB|Comparison Not Equal Bit|computed from cmpneq|
|1|CMPEQB|Comparison Equal Bit|computed from cmpeq|
|0|PLB|Privilege Bit|0=Privileged, 1=Unprivileged|

### EXCEPTION
|Bit|Usage|
|---|-----|
|7..4|Exception ID|
|3|Pre-exception PLB state|
|2|Exception State (EXSTATE) (1=NotInException, 0=InException)|
|1..0|Unused|

4 bytes at the end of the CPU's addressable memory (depends on the current word size) are reserved for an Exception Stack's structure to be stored.
*Pseudo-C is provided to illustrate the point better*
```c
struct exception_stack {
    u4 ex0; // ExID Slot 0
    u4 ex1; // ExID Slot 1
    u4 ex2; // ExID Slot 2
    u4 ex3; // ExID Slot 3
    u4 ex4; // ExID Slot 4
    u4 ex5; // ExID Slot 5
    u8 exstk_ptr; // Exception Stack Pointer (Points to the newest exception)
};
```
Details on this structure are provided in the Exceptions section under the 3rd case

## Switching CPU Word Size (via swwdsz)
The CPU starts up in 64-bit mode and can be optionally switched back-and-forth between 32-bit mode and 64-bit mode, ONLY in a privileged state, USUALLY in a bootloader. Upon switching, all registers will be cleared (except PC). This can also be done twice to clear all the registers quickly... I wouldn't recommend that tho.
PC, SP, SPC, SSP will have their high 32 bits cleared on switching to 64-bit mode from 32-bit mode, thus when you switch back to 64-bit mode to 32-bit mode, high 32 bits will be zero while low 32 bits will be preserved.

## Exceptions
|ID|Moniker|Summary|
|--|-------|-------|
|x0|ArgumentEx|Thrown when the arguments aren't correct for that instruction|
|x1|InvalidOpcodeEx|Thrown on use of an invalid opcode|
|x2|ReservedOpcodeEx|Thrown on use of a reserved opcode|
|x3|InsufficientPrivilegesEx|Thrown on use of privileged instruction while PLB is set|
|x4|InterruptEx|Thrown on a hardware interrupt|
|x5|BadMemoryAccessEx|Thrown while PLB is set on access of memory which is not available to access via that operation|
|x6|UnmappedPageEx|Thrown on the access of an address owned by an unmapped page|
|x7|ArithmeticEx|Thrown in arithmetic overflows, divide-by-zeros etc|
|x8|InvalidPortAccessSizeEx|Thrown when a port is accessed with the incorrect size|
|x9|WordSizeEx|64-bit only word-size instruction used while WDSZ == 32|
|..|..|Reserved|

### Throwing an exception
There are three possible cases for when exceptions are thrown with varying steps to each:
- Unprivileged
    - The CPU implicitly runs svrg without incrementing PC again, and then saves PLB to EXCEPTION, unsets PLB, unsets EXSTATE, and jumps to the exception's handler.
- Privileged, normal code
    - The CPU implicitly runs svrg without incrementing PC again, and then saves PLB to EXCEPTION, unsets EXSTATE, and jumps to the exception's handler.
- Privileged, inside an exception handler
    - This part is experimental: currently it should just ignore all nested exceptions, and if more than 5 nested exceptions it'll **RESET** I'll get back to this later.
    - The exception stack pointer (ESP) is incremented, and the exception ID is written to the 4 bits which the new ESP is pointing to, if ESP is greater than 5, then the newly thrown exception will be **discarded**.
    - After the current exception handler returns, the CPU scans for any pending exceptions in the exception stack by reading exstk_ptr, if exstk_ptr has a value less than or equal to 5, then ESP gets decremented and that exception's handler is jumped to.
    - After all exceptions in the exception stack are handled, ESP is set to 255, which is a sentinel value to indicate that there are no more exceptions left to handle.

### Returning from an exception
Returning from an exception, however, is uniform across all three cases, namely:
- The CPU restores PLB from EXCEPTION, restores PC, SP from SPC, and SSP, sets EXSTATE, and execution continues.

# Other integrated (or not) controllers
The CPU also has controllers with their specifications in spec/hw/...

# ISA
NORMAL instructions are encoded by only 1 byte with values from x00 <-> xFB being available for use to them.

SPECIAL instructions are encoded by a varying number of bytes, refer to their section for details.
## Instructions
### SPECIAL
|7|6|5|4|3|2|1|0|
|-|-|-|-|-|-|-|-|
|1|1|1|1|1|1|sel.***N***|R/IMM|

R/IMM: (0 = Register, 1 = Immediate)

If R/IMM = 0
|+0|+1|
|--|--|
|Opcode|REGSELECT Byte|

If R/IMM = 1
|+0|+1|+...|
|--|--|----|
|Opcode|IMMWIDTH Byte|Immediate bytes in LE order|

### NORMAL

|Mnemonic|Moniker|Category|Opcode|
|--------|-------|----|------|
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
|in32*|Read dword from port|External Hardware|x36|
|in64*^|Read qword from port|External Hardware|x37|
|inc|Increment|Arithmetic|x38|
|dec|Decrement|Arithmetic|x39|
|st8|Store 8-bits|Memory|x3A|
|st16|Store 16-bits|Memory|x3B|
|st32|Store 32-bits|Memory|x3C|
|st64^|Store 64-bits|Memory|x3D|

*Instructions marked with \* require the CPU to be in privileged mode (i.e. PLB must be unset)*
*Instructions marked with \^ require the CPU to be in 64-bit mode (i.e. WDSZ == 64)*

## Encoding
### REGSELECT Byte
Register Set is implicitly decided by the instruction (i.e. Instruction arguments pertaining to integers would use integer registers Rn, floating point instructions Fn)

**NOTE:** Attempting to use a register width lower than the CPU's operating word size for floating-point triggers ArgumentEx

*Register Width selects which part of the register to use*

64-bit mode

|7..6|5|4..0|
|----|-|----|
|Register Width|Unused|Register Selector|

|Register Width|Part Used|
|--------------|---------|
|0|64-bit|
|1|low 32-bit|
|2|low 16-bit|
|3|low 8-bit|

32-bit mode

|7..6|5..0|
|----|----|
|Register Width|Register Selector|

|Register Width|Part Used|
|--------------|---------|
|0|32-bit|
|1|low 16-bit|
|2|low 8-bit|
|3|Unused|

### IMMWIDTH Byte
Bit 7 is the interpretation bit (0 = Unsigned aka Zero Extension, 1 = Signed aka Sign Extension)

|7|6..0|
|-|----|
|Interpretation Bit|Mode (meanings follow)|

|Mode|Meaning|
|----|-------|
|1|8-bit immediate following SPECIAL instruction|
|2|16-bit immediate following SPECIAL instruction|
|4|32-bit immediate following SPECIAL instruction|
|8|64-bit immediate following SPECIAL instruction|

## Example Assembly
### strlen
Reference C
```c
typedef long long u64;
u64 strlen(char *str) {
    u64 counter = 0;
    while (*str != 0) {
        ++counter;
        ++str;
    }
    return counter;
}
```
Equivalent SSR Assembly (SSR-ASM) (64-bit)
```ssr
@WordSize=64

; Program Size = 31 bytes

strlen:
    sel.0 vret
    sel.1 r0
    cpy
strlen_loop:
    sel.0 a0
    sel.1 t0
    ld8

    xchgsel
    sel.1 r0
    cmpeq

    sel.0 imm(off('strlen_exit') - 1) ; strlen_exit
    beq

    sel.0 vret
    inc

    sel.0 a0
    inc

    sel.0 imm(off('strlen_loop') - 1) ; strlen_loop
    b
strlen_exit:
    sel.0 lr
    b
```
Reference MIPS-I Assembly (32-bit)
```
; No calling convention is used.
; Conventional uses of registers are ignored
; for the sake of simplicity.
; Assumptions: str is stored as 32-bit ptr in $1
;              and return value will be in $2
; Also 'nop' is a pseudo-instruction for sll $0, $0, 0
; Total Program Size = 40 bytes
strlen:
    addiu $2, $0, 1

strlen_loop:
    lbu $3, 0($1)
    nop

    beq $3, $0, strlen_exit
    nop

    addiu $2, $2, 1
    addiu $1, $1, 1

    beq $0, $0, strlen_loop
    nop

strlen_exit:
    jar $ra
```

## Instruction Reference
### NOP
#### Format
`nop`
#### Description
Nothing is done.
#### Exceptions
None

### SWWDSZ
#### Format
`swwdsz`
#### Description
If the CPU is in 64-bit mode switches to 32-bit mode, and vice-versa. Switching is done by clearing all GPRs and clearing the higher halves of SP, PC, SSP, SPC. FLAGS is cleared. Execution continues, with either 64-bit register semantics or 32-bit register semantics, depending on the new mode.
#### Exceptions
InsufficientPrivilegesEx

### add
#### Format
`add (r) (r/i)`
#### Description
Addition is performed of 2 Two's complement integers, ignoring overflow, sign extending any signed operands and zero extending any unsigned operands to the width of the largest operand if necessary.
#### Exceptions
ArgumentEx -> arg0 must be a register

### Operand conventions (as implemented by the reference emulator)
All instructions operate on the arguments last selected with `sel.0` / `sel.1`. Selections persist across instructions until replaced. Values are zero-extended (registers, unsigned immediates) or sign-extended (signed immediates) to the word size. Writing to a register narrower than the word size (e.g. `r1b`) only replaces that part of it. Writing to an immediate argument raises ArgumentEx.

|Instructions|Semantics|
|------------|---------|
|add, sub, mul, div|arg0 := arg0 OP arg1, wrapping at the word size. Division by zero raises ArithmeticEx|
|addo, subo, mulo, divo|As above, but unsigned overflow (carry/borrow) raises ArithmeticEx|
|inc, dec|arg0 := arg0 ± 1|
|cpy|arg0 := arg1|
|cmp\*|Set/clear the FLAGS bit from an **unsigned** comparison of arg0 with arg1|
|b, beq, ...|If taken, jump to arg0. A register gives an absolute address; an immediate is relative to the address of the next instruction|
|bl|lr := address of the next instruction, then branch like `b`|
|and, or, xor|arg0 := arg0 OP arg1|
|neg|arg0 := ~arg0|
|sll, srl, sra|arg0 := arg0 shifted by arg1 (mod word size). sra takes the sign from the top bit of the selected register part|
|sext|Sign-extend the selected part of register arg0 to the full register|
|push / pop|SP -= WDSZ/8; mem[SP] := arg0 / arg0 := mem[SP]; SP += WDSZ/8|
|ldN / stN|arg1 := mem[arg0] (N bits, zero-extended) / mem[arg0] := low N bits of arg1|
|outN / inN|port[arg0] := arg1 / arg1 := port[arg0]. Wrong access size raises InvalidPortAccessSizeEx|
|xchgsel / xchg|Swap the two selections / swap the values of two registers|
|swupl|Set PLB|
|swpl|No-op when privileged; raises InsufficientPrivilegesEx when unprivileged (usable as a syscall gate)|
|svrg|PC -> SPC, SP -> SSP|
|sis|IB := (arg0 != 0)|

In SSR-ASM, `off(L)` evaluates to `L` minus the address of the instruction following the `sel` (i.e. the branch itself), which is why branches are written as `sel.0 imm(off(L) - 1)`. Label offsets are encoded as 1 signed byte, so the target must be within -128..127 bytes.

The emulator halts when a `sel.0 imm(off($) - 1); b` style loop jumps back to its own `sel` while interrupts are disabled, since such a loop can never exit.

## Conventions
*Syscall calling convention is the same as function calling convention, just put syscall number in SYSID*

### Function Calling (64-bit)
|Register|Moniker(s)|Usage|
|--------|----------|-----|
|R1..R8|A0..A7|Integer Arguments|
|R8|VRET|Integer Return Value|
|R9..R16|S0..S7|Callee Saved Temporaries|
|R17..R24|T0..T7|Unsaved Temporaries|
|R28|SYSID|Syscall ID|
|R29|GP|Global (variables) Pointer|

### Function Calling (32-bit)
|Register|Moniker(s)|Usage|
|--------|----------|-----|
|R1..R16|A0..A15|Integer Arguments|
|R16|VRET|Integer Return Value|
|R17..R29|S0..S12|Callee Saved Temporaries|
|R28|SYSID|Syscall ID|
|R29|GP|Global (variables) Pointer|
|R32..R34|S13..S15|Callee Saved Temporaries|
|R35..R50|T0..T15|Unsaved Temporaries|

# Software
## Assembler
The SSR Assembler (SSR-ASM) is a simple assembler made in python supporting SSR-64 and SSR-32 variants of assembly with register aliases (like aN, tN, sN, etc.) with proper mapping to the registers correct for the CPU's operating word size.
Lines starting with @ denote an assembler directive of which there are currently 4:
- @WordSize
    - Takes in one mandatory argument with a value of either 32 or 64.
    - Directive onwards, the assembler assumes either a 32 or 64-bit environment.
    - Example: @WordSize=32
    - Example: @WordSize=64
- @PadForBytes
    - Takes in one mandatory argument, the number of bytes to pad for (with 0x00).
    - Example: @PadForBytes=128
- @PadToAddress
    - Takes in one mandatory argument, the address to pad till (with 0x00) respecting origin.
    - Example: @PadToAddress=0xFFFF
- @Origin
    - Sets the origin of the program
    - Example: @Origin=0x100
- @Define
    - Creates a macro
    - Example: @Define=Key Value... (expression)

Below are a few snippets for some programs made that assemble properly with SSR-ASM, and their output binaries.

**strlen**
```ssr
@WordSize=64

; Program Size = 31 bytes

strlen:
    sel.0 vret
    sel.1 r0
    cpy
strlen_loop:
    sel.0 a0
    sel.1 t0
    ld8

    xchgsel
    sel.1 r0
    cmpeq

    sel.0 imm(off('strlen_exit') - 1)
    beq

    sel.0 vret
    inc

    sel.0 a0
    inc

    sel.0 imm(off('strlen_loop') - 1)
    b
strlen_exit:
    sel.0 lr
    b
```
*Output*
```
FC 08 FE 00 0C FC 01 FE 11 27 2D FE 00 0E FD 81 0A 15 FC 08 38 FC 01 38 FD 81 E9 14 FC 1E 14
```

SSR-ASM also supports:
- inline comments
- label offset calculations
- expression evaluation (in most contexts)
Note that it is also beta software with a *line-based parser* and may not have proper error-checking in all control paths, so it may bug out, you are heavily encouraged to report any issues on the Issues page on the [GitHub](https://github.com/xNoerPlaysCodes/ssr) for SSR

## Footnotes
¹Most of the time it is; SPECIAL instructions aren't 1 byte at all; this would also incentivise you to use less of them and be strategic with your instruction placement... aka this is a shitty ISA.

²Prefix for SELECT instructions (varies as per argument).

³Format specified in the 'Encoding' section.

⁴Little Endian.

⁵It's actually CISC with a small instruction set, all the instructions aren't a fixed byte size so not true RISC.
