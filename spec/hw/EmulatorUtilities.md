# Preamble
This document is specifically for the pseudo-device Emulator Utilities.

Terminology:
- WO: Write Only
- RO: Read Only
- RW: Read/Write

# Ports
## EMU_SIG
### Address
xFF
### Width
W: 8-bit

R: 8-bit
### Type
RW
### Description
W: See EMU_SIG_W

R: See EMU_SIG_R

# Routines
## EMU_SIG_W
Write 0 = Stop Emulator, 1 = Register Dump

## EMU_SIG_R
Undefined.
