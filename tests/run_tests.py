#!/usr/bin/env python3
"""SSR test suite: assembler unit tests + end-to-end programs run on the emulator.

Usage: python tests/run_tests.py [--emulator path/to/ssremu]
Programs in tests/programs/*.ssr declare their expected serial output with a `; expect: ...` line.
"""

import argparse
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src" / "assembler"))

from assembler import Assembler, AssemblerError  # noqa: E402

EMULATOR: Path | None = None


def assemble(source: str) -> list[int]:
    return [b & 0xFF for b in Assembler().assemble(source)]


class AssemblerTests(unittest.TestCase):
    def test_strlen_reference(self):
        source = (ROOT / "src/assembler/reference/strlen.ssr").read_text()
        expected = bytes.fromhex(
            "FC08FE000C FC01FE11272DFE000E FD810A15 FC0838 FC0138 FD81E914 FC1E14".replace(" ", "")
        )
        self.assertEqual(bytes(assemble(source)), expected)

    def test_reference_files_assemble(self):
        for path in (ROOT / "src").rglob("*.ssr"):
            with self.subTest(path=path.name):
                assemble(path.read_text())

    def test_firmware_size(self):
        firmware = assemble((ROOT / "src/software/ssfw/fw.ssr").read_text())
        self.assertEqual(len(firmware), (1 << 20) - 0x81)

    def test_register_aliases(self):
        self.assertEqual(assemble("@WordSize=32\nsel.0 a10\nsel.0 s13\nsel.0 t15b"), [0xFC, 11, 0xFC, 32, 0xFC, (2 << 6) | 50])
        self.assertEqual(assemble("@WordSize=64\nsel.0 sysidb\nsel.0 r5d\nsel.1 sp"), [0xFC, (3 << 6) | 28, 0xFC, (1 << 6) | 5, 0xFE, 31])

    def test_register_errors(self):
        for source in ("@WordSize=64\nsel.0 t8", "@WordSize=64\nsel.0 r32", "@WordSize=32\nsel.0 r1q"):
            with self.subTest(source=source), self.assertRaises(AssemblerError):
                assemble(source)

    def test_immediate_widths(self):
        self.assertEqual(assemble("@WordSize=64\nsel.0 imm(1000)"), [0xFD, 0x02, 0xE8, 0x03])
        self.assertEqual(assemble("@WordSize=64\nsel.0 imm(-1)"), [0xFD, 0x81, 0xFF])
        self.assertEqual(assemble("@WordSize=64\nsel.1 0x12345"), [0xFF, 0x04, 0x45, 0x23, 0x01, 0x00])

    def test_define(self):
        self.assertEqual(assemble("@WordSize=64\n@Define=PORT 1 + 1\nsel.0 imm(PORT)"), [0xFD, 0x01, 0x02])

    def test_self_loop(self):
        # off($) is relative to the branch: jump back to the sel itself
        self.assertEqual(assemble("@WordSize=64\nnop\nsel.0 imm(off($) - 1)\nb"), [0x00, 0xFD, 0x81, 0xFC, 0x14])

    def test_errors(self):
        for source in ("@WordSize=64\nfoo", "@WordSize=64\nL:\nL:", "@WordSize=64\nsel.0 imm(off(nowhere))", "@WordSize=32\nld64"):
            with self.subTest(source=source), self.assertRaises(AssemblerError):
                assemble(source)

    def test_branch_out_of_range(self):
        with self.assertRaises(AssemblerError):
            assemble("@WordSize=64\nL:\n@PadForBytes=200\nsel.0 imm(off(L) - 1)\nb")


class EmulatorTests(unittest.TestCase):
    def run_program(self, image: bytes, *extra: str) -> subprocess.CompletedProcess:
        if "--max-cycles" not in extra:
            extra = ("--max-cycles", "100000", *extra)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "program.bin"
            path.write_bytes(image)
            return subprocess.run(
                [str(EMULATOR), str(path), *extra],
                capture_output=True, timeout=60,
            )

    def test_programs(self):
        for path in sorted((ROOT / "tests" / "programs").glob("*.ssr")):
            source = path.read_text()
            expected = next(line.split(":", 1)[1].strip() for line in source.splitlines() if line.startswith("; expect:"))
            with self.subTest(program=path.name):
                result = self.run_program(bytes(assemble(source)))
                self.assertEqual(result.returncode, 0, result.stderr.decode())
                self.assertEqual(result.stdout.decode(), expected)
                self.assertIn("(halted)", result.stderr.decode())

    def test_firmware_boots_and_halts(self):
        firmware = bytes(assemble((ROOT / "src/software/ssfw/fw.ssr").read_text()))
        result = self.run_program(firmware, "--dump-state")
        stderr = result.stderr.decode()
        self.assertEqual(result.returncode, 0, stderr)
        self.assertIn("(halted)", stderr)
        self.assertIn("R8  = 0x1", stderr)  # vret = 1 MiB of DRAM

    def test_invalid_opcode_raises_exception(self):
        # 0xFB is undefined: the CPU vectors through entry 1 (0x08), which is 0 -> runs nops from 0
        result = self.run_program(bytes([0xFB]), "--max-cycles", "3", "--log-level", "debug")
        self.assertIn("InvalidOpcodeEx", result.stderr.decode())

    def test_program_too_large(self):
        result = self.run_program(bytes(2048), "--memory", "1024")
        self.assertNotEqual(result.returncode, 0)


def main() -> int:
    global EMULATOR
    parser = argparse.ArgumentParser()
    parser.add_argument("--emulator", type=Path, help="Path to ssremu (emulator tests are skipped without it)")
    args, rest = parser.parse_known_args()
    EMULATOR = args.emulator

    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(AssemblerTests)
    if EMULATOR is not None:
        suite.addTests(loader.loadTestsFromTestCase(EmulatorTests))
    else:
        print("No --emulator given, skipping emulator tests", file=sys.stderr)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
