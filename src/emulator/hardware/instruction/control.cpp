#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>
#include <spdlog/spdlog.h>

// Control flow. The target comes from arg0:
//   register  -> absolute address
//   immediate -> relative to the address of the next instruction (PC after the branch)

namespace ssr {
    namespace {
        using flag = hw::cpu::flag;
        using argument_type = hw::cpu::argument_type;

        void branch(hw::cpu &cpu, bool taken, bool link = false) {
            const auto &arg = cpu.istate.args[0];
            const u64 next = cpu.pc_read();
            const u64 value = cpu.arg_value(0);
            const u64 target = arg.type == argument_type::reg ? value : ((next + value) & cpu.word_mask());

            if (!taken) {
                return;
            }

            if (link) {
                cpu.reg_full_write(hw::cpu::lr_idx, next);
            }

            // `sel.0 imm(...); b` jumping back to its own sel with interrupts disabled can never exit
            const bool idle_loop = arg.type != argument_type::reg && target == arg.sel_pc &&
                                   arg.sel_end == cpu.istate.instr_pc && !cpu.flag_set(flag::ib);
            if (idle_loop) {
                spdlog::info("Idle loop at PC=0x{:X} with interrupts disabled, halting", target);
                cpu.halted = true;
            }

            cpu.pc_write(target);
        }
    }

    void i_cpu_b(hw::cpu &cpu) { branch(cpu, true); }
    void i_cpu_beq(hw::cpu &cpu) { branch(cpu, cpu.flag_set(flag::cmpeq)); }
    void i_cpu_bneq(hw::cpu &cpu) { branch(cpu, cpu.flag_set(flag::cmpneq)); }
    void i_cpu_bgr(hw::cpu &cpu) { branch(cpu, cpu.flag_set(flag::cmpgr)); }
    void i_cpu_bls(hw::cpu &cpu) { branch(cpu, cpu.flag_set(flag::cmpls)); }
    void i_cpu_bgreq(hw::cpu &cpu) { branch(cpu, cpu.flag_set(flag::cmpgreq)); }
    void i_cpu_blseq(hw::cpu &cpu) { branch(cpu, cpu.flag_set(flag::cmplseq)); }
    void i_cpu_bl(hw::cpu &cpu) { branch(cpu, true, true); }
}
