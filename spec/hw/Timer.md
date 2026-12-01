# Preamble
This document is specifically for the Timer.

Terminology:
    - WO: Write Only
    - RO: Read Only
    - RW: Read/Write

# Ports
## TIMER
### Address
x01
### Width
W: 8-bit
R: 32-bit / 64-bit
### Type
RW
### Description
W: Sets timer fire interval to 2^N cycles, with a value of 0 disabling timer fire.
R(32): Read low 32-bits of current timer value (counts downwards)
R(64): Read all 64-bits of current timer value (counts downwards)

# Routines
## TIMER_SET_INTERVAL
Sets timer fire interval to 2^N cycles, with a value of 0 disabling timer fire.
## TIMER_QUERY (32)
Read low 32-bits of current timer value (counts downwards)
## TIMER_QUERY (64)
Read all 64-bits of current timer value (counts downwards)
