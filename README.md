# ssr
***S***uper ***S***mall ***R***ISC architecture.

> *Tiny programs, tiny CPU.*


## Features
- Custom Assembler
    - An assembler made in Python with directives, register aliases, pseudo-instructions, and much more.
- Emulator
    - A reference emulator made in C++, capable of running any SSR program.
- Truly RISC
    - With just under 70 instructions (69), SSR is a true RISC architecture.

## Examples & Comparisons
### strlen
Here's a strlen comparison between SSR and x86_64

x86_64 (NASM syntax):
```
[bits 64]

; return value = rax
; argument 0 = rdi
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
    subi %vret, $1
    ret
```

The x86_64 code assembles down to **18** bytes, while the SSR code assembles down to **18** bytes.
