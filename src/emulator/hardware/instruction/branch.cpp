#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    static void branch32(hw::cpu *cpu, u32 value, bool signed_) noexcept {
        if (signed_) {
            cpu->pc.as_64 = cpu->pc.as_64 + value; // Value is SE'd offset
        } else {
            cpu->pc.as_64 = value;
        }
    }

    static void branch64(hw::cpu *cpu, u64 value, bool signed_) noexcept {
        if (signed_) {
            cpu->pc.as_64 = cpu->pc.as_64 + value; // Value is SE'd offset
        } else {
            cpu->pc.as_64 = value;
        }
    }

    void i_cpu_b(hw::cpu *cpu) noexcept {
        if (cpu->istate.wdsz == hw::cpu::word_size::_64) {
            branch64(cpu, cpu->istate.args[0].value<u64>(), cpu->istate.args[0].imm_signed().value_or(false));
        } else {
            branch32(cpu, cpu->istate.args[0].value<u32>(), cpu->istate.args[0].imm_signed().value_or(false));
        }
    }

    void i_cpu_bl(hw::cpu *cpu) noexcept {
        if (cpu->istate.wdsz == hw::cpu::word_size::_64) {
            cpu->iregs.as_64[hw::cpu::lr_idx] = cpu->pc.as_64;
        } else {
            cpu->iregs.as_32[hw::cpu::lr_idx] = cpu->pc.as_32;
        }

        i_cpu_b(cpu);
    }

    void i_cpu_beq(hw::cpu *cpu) noexcept {
        if ((cpu->hwreg.flags & (1 << 1)) == 0) {
            // CMPEQB
            return;
        }

        i_cpu_b(cpu);
    }
    
    void i_cpu_bneq(hw::cpu *cpu) noexcept {
        if ((cpu->hwreg.flags & (1 << 2)) == 0) {
            // CMPNEQB
            return;
        }

        i_cpu_b(cpu);
    }

    void i_cpu_bgr(hw::cpu *cpu) noexcept {
        if ((cpu->hwreg.flags & (1 << 3)) == 0) {
            // CMPGRB
            return;
        }

        i_cpu_b(cpu);
    }

    void i_cpu_bls(hw::cpu *cpu) noexcept {
        if ((cpu->hwreg.flags & (1 << 4)) == 0) {
            // CMPLSB
            return;
        }

        i_cpu_b(cpu);
    }

    void i_cpu_bgreq(hw::cpu *cpu) noexcept {
        if ((cpu->hwreg.flags & (1 << 5)) == 0) {
            // CMPGREQB
            return;
        }

        i_cpu_b(cpu);
    }

    void i_cpu_blseq(hw::cpu *cpu) noexcept {
        if ((cpu->hwreg.flags & (1 << 6)) == 0) {
            // CMPLSEQB
            return;
        }

        i_cpu_b(cpu);
    }
}
