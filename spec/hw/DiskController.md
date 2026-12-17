# Preamble
This document is specifically for the Disk Controller.

Terminology:
- WO: Write Only
- RO: Read Only
- RW: Read/Write

# Ports
## DISK_READ
### Address
x03
### Width
W: 32-bit

R: 32-bit
### Type
RW
### Description
W: See DISK_PREP_READ

R: See DISK_READ
## DISK_READY
### Address
x05
### Width
R: 8-bit
### Description
R: See DISK_QUERY_READINESS

# Routines
## DISK_PREP_READ
Accepts an address to read, then accepts num_words, and then all writes are ignored until the FIFO is cleared

## DISK_READ
Returns a WORD from disk in a FIFO queue, if disk is still fetching then this will block until FIFO is filled

## DISK_QUERY_READINESS
Returns 0 if not ready for R/W, 1 if ready for R/W
