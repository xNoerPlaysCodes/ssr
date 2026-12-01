# Preamble
This document is specifically for the Memory Controller.

Terminology:
    - WO: Write Only
    - RO: Read Only
    - RW: Read/Write

# Ports
## DRAM_ACCESS
### Address
x00
### Width
W: 8-bit
R: 16-bit
### Type
RW
### Description
W: Write 0 to Initialize DRAM, other values are ignored
R: Returns 0 if DRAM is not ready, usable memory size in megabytes otherwise

# Routines
## Initializing DRAM
This is a virtual CPU, this routine is a no-op.

## Querying DRAM Status
This is a virtual CPU, this routine is a no-op.
