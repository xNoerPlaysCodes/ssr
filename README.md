# ssr
***S***uper ***S***mall ***R***ISC architecture.

> *Tiny programs, tiny CPU.*

## Features
- Custom Tools
    - An assembler made in Python with directives, register aliases, pseudo-instructions, and basic optimizations.
    - A disassembler also made in Python capable of disassembling any binary resembling the Netwide Disassembler.
- Emulator
    - A reference emulator made in C++, capable of running any SSR program.
- Truly RISC
    - With just under 70 instructions (69), SSR is a true RISC architecture.
- Compact Instructions
    - A 16-bit instruction width, with a 32-bit CPU — now that's the definition of compact.

## Examples & Comparisons
### strlen
Here's a strlen comparison between SSR and x86_64

x86_64 (NASM syntax):
```
[bits 64]

; Example uses the System-V Calling Convention
; return value = rax
; argument 0 = rdi
; Code courtesy of @null_stack on discord.
strlen:
    push -1
    pop rcx
    xor al, al
    mov rsi, rdi

.strlen_loop:
    repnz scasb

.strlen_exit:
    sub rdi, rsi 
    lea rax, [rdi - 1] 
    ret
```

SSR:
```
; Example uses the SSR calling convention
; a0 = r1 = argument 0
; vret = r6 = value returned
; t0 = r7 = temporary 0
strlen:
    clr %vret
strlen_loop:
    #byte ldm %t0, [%a0, $0] ; expanded to 2 instructions
    cmp %t0, %r0
    addi %vret, $1
    addi %a0, $1
    jne ^strlen_loop
strlen_exit:
    subi %vret, $1 ; Fix the off-by-one
    ret
```

The x86_64 code assembles down to **18** bytes, and the SSR code also assembles down to **18** bytes.

## Usage

- Clone the repo
- Compile your first SSR assembly program with ssrasm.py (in src/)
- Run it by compiling the ssremu with CMake and running it
- Enjoy!

> **Want to share some cool things you created?**
Join the [C++ discord](https://discord.gg/cpp) and ping @noerlol

Would be very thankful if you created a C compiler targetting SSR!
