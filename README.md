# ssr
***S***uper ***S***mall ***R***ISC⁵-*ish* architecture.

An architecture made for decoding and encoding simplicity balancing this with small program sizes.

**For context,** strlen ([src/assembler/reference/strlen.ssr](src/assembler/reference/strlen.ssr)) is only 31 bytes once assembled.

The specification for SSR can be found in [spec/SPEC.md](spec/SPEC.md), with the I/O devices in [spec/hw](spec/hw).

## Layout
|Path|Contents|
|----|--------|
|`src/assembler`|SSR-ASM, the assembler (Python 3.10+)|
|`src/emulator`|`ssremu`, the reference emulator (C++23)|
|`src/software`|Firmware (`ssfw`) and kernel (`ssos`) sources|
|`srcgen`|Generates the emulator's opcode list from the spec|
|`tests`|Assembler unit tests and end-to-end emulator programs|

## Building
Requires CMake 3.24+ and a C++23 compiler. spdlog and CLI11 are fetched automatically.
```sh
cmake -S . -B build
cmake --build build
```
The emulator is written to `bin/` (`bin/Debug/` with multi-config generators such as Visual Studio).

## Usage
```sh
python src/assembler/assembler.py src/software/ssfw/fw.ssr -o fw.bin
bin/ssremu fw.bin --dump-state
```
Programs are loaded at the reset vector (`0x81`) by default, matching `@Origin=0x81`. Serial port output goes to stdout and logs go to stderr. Run `ssremu --help` for options (memory size, load address, cycle limit, log level).

## Testing
```sh
ctest --test-dir build -C Debug
# or directly:
python tests/run_tests.py --emulator bin/Debug/ssremu.exe
```
After editing the opcode table in the spec, regenerate the emulator's list with `python srcgen/spec_to_opcode_match.py > include/ssr/hardware/instruction/list.h` (`--check` verifies it is up to date).
