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

R: 32-bit
### Type
RW
### Description
W: Sets timer fire interval to 2^N cycles, with a value of 0 disabling timer fire.

R: Read low 32-bits of current timer value (counts downwards)

# Routines
## TIMER_SET_INTERVAL
Sets timer fire interval to 2^N cycles, with a value of 0 disabling timer fire.
## TIMER_QUERY
Read low 32-bits of current timer value (counts downwards)
