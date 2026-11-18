@WordSize=64

L0:
    sel.0 imm(off("L1") - 1)
    b
L1:
    sel.0 imm(off("L0"))
    sel.0 imm(off("L0") - 1)
    b
