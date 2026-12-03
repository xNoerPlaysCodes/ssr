#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>
#include <utility>

// Data movement, memory and stack.
//   cpy    arg0 := arg1
//   ldN    arg1 := mem[arg0]   (N bits, zero-extended)
//   stN    mem[arg0] := arg1   (low N bits)
//   push   SP -= WDSZ/8; mem[SP] := arg0
//   pop    arg0 := mem[SP]; SP += WDSZ/8

namespace ssr {
    namespace {
        void load(hw::cpu &cpu, u8 bytes) {
            (void)cpu.arg_reg(1);
            cpu.arg_write(1, cpu.mem_read(cpu.arg_value(0), bytes));
        }

        void store(hw::cpu &cpu, u8 bytes) {
            cpu.mem_write(cpu.arg_value(0), bytes, cpu.arg_value(1));
        }

        u8 word_bytes(const hw::cpu &cpu) {
            return static_cast<u8>(cpu.word_bits() / 8);
        }
    }

    void i_cpu_cpy(hw::cpu &cpu) { cpu.arg_write(0, cpu.arg_value(1)); }

    void i_cpu_xchgsel(hw::cpu &cpu) {
        std::swap(cpu.istate.args[0], cpu.istate.args[1]);
    }

    void i_cpu_xchg(hw::cpu &cpu) {
        (void)cpu.arg_reg(0);
        (void)cpu.arg_reg(1);
        const u64 a = cpu.arg_value(0);
        const u64 b = cpu.arg_value(1);
        cpu.arg_write(0, b);
        cpu.arg_write(1, a);
    }

    void i_cpu_ld8(hw::cpu &cpu) { load(cpu, 1); }
    void i_cpu_ld16(hw::cpu &cpu) { load(cpu, 2); }
    void i_cpu_ld32(hw::cpu &cpu) { load(cpu, 4); }
    void i_cpu_ld64(hw::cpu &cpu) { load(cpu, 8); }

    void i_cpu_st8(hw::cpu &cpu) { store(cpu, 1); }
    void i_cpu_st16(hw::cpu &cpu) { store(cpu, 2); }
    void i_cpu_st32(hw::cpu &cpu) { store(cpu, 4); }
    void i_cpu_st64(hw::cpu &cpu) { store(cpu, 8); }

    void i_cpu_push(hw::cpu &cpu) {
        const u8 bytes = word_bytes(cpu);
        const u64 sp = (cpu.reg_full(hw::cpu::sp_idx) - bytes) & cpu.word_mask();
        cpu.mem_write(sp, bytes, cpu.arg_value(0));
        cpu.reg_full_write(hw::cpu::sp_idx, sp);
    }

    void i_cpu_pop(hw::cpu &cpu) {
        (void)cpu.arg_reg(0);
        const u8 bytes = word_bytes(cpu);
        const u64 sp = cpu.reg_full(hw::cpu::sp_idx);
        const u64 value = cpu.mem_read(sp, bytes);
        cpu.reg_full_write(hw::cpu::sp_idx, (sp + bytes) & cpu.word_mask());
        cpu.arg_write(0, value);
    }
}
