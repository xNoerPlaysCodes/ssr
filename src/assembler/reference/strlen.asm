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
