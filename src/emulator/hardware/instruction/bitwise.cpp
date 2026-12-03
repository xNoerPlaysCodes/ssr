#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

// Bitwise: arg0 := arg0 OP arg1 (neg and sext only use arg0).
// Shift amounts are taken modulo the word size.

namespace ssr {
    namespace {
        u32 shift_amount(const hw::cpu &cpu) {
            return static_cast<u32>(cpu.arg_value(1) & (cpu.word_bits() - 1));
        }
    }

    void i_cpu_and(hw::cpu &cpu) { cpu.arg_write(0, cpu.arg_value(0) & cpu.arg_value(1)); }
    void i_cpu_or(hw::cpu &cpu) { cpu.arg_write(0, cpu.arg_value(0) | cpu.arg_value(1)); }
    void i_cpu_xor(hw::cpu &cpu) { cpu.arg_write(0, cpu.arg_value(0) ^ cpu.arg_value(1)); }
    void i_cpu_neg(hw::cpu &cpu) { cpu.arg_write(0, ~cpu.arg_value(0) & cpu.word_mask()); }

    void i_cpu_sll(hw::cpu &cpu) {
        cpu.arg_write(0, (cpu.arg_value(0) << shift_amount(cpu)) & cpu.word_mask());
    }

    void i_cpu_srl(hw::cpu &cpu) {
        cpu.arg_write(0, cpu.arg_value(0) >> shift_amount(cpu));
    }

    void i_cpu_sra(hw::cpu &cpu) {
        // The sign bit is the top bit of the selected register part
        const auto value = static_cast<i64>(sign_extend(cpu.arg_value(0), cpu.arg_bits(0)));
        cpu.arg_write(0, static_cast<u64>(value >> shift_amount(cpu)) & cpu.word_mask());
    }

    void i_cpu_sext(hw::cpu &cpu) {
        // Sign-extend the selected part of the register to the full word
        const auto reg = cpu.arg_reg(0);
        cpu.reg_full_write(reg.n, sign_extend(cpu.arg_value(0), reg.bits) & cpu.word_mask());
    }
}
