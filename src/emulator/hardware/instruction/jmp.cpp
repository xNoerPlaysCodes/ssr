#include "nutils/types.hpp"
#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_jmp(const instruction &ins) noexcept {
        u16 ins_off = ins.j_off;
        if (ins_off & (1u << 11)) {
            ins_off |= (0xFu << 12);
        }

        u32 se_imm = se_16_32(ins_off << 1);
        ins.cpu->pc = se_32_64(se_imm) + se_32_64(ins.cpu->pc);
    }
    
    void i_cpu_jal(const instruction &ins) noexcept {
        u16 ins_off = ins.j_off;
        if (ins_off & (1u << 11)) {
            ins_off |= (0xFu << 12);
        }
        u32 se_imm = se_16_32(ins_off << 1);
        u32 new_pc = se_32_64(se_imm) + se_32_64(ins.cpu->pc);
        ins.cpu->call(new_pc);
    }
    
    void i_cpu_jmpr(const instruction &ins) noexcept {
        u32 tgt = ins.cpu->r_read(ins.ra);
        ins.cpu->pc = tgt;
    }
    
    void i_cpu_jalr(const instruction &ins) noexcept {
        u32 tgt = ins.cpu->r_read(ins.ra);
        ins.cpu->call(tgt);
    }

    void j_branch(const instruction &ins) noexcept {
        ins.cpu->pc = (se_32_64(se_16_32(se_8_16(ins.i_imm))) << 1) + se_32_64(ins.cpu->pc);
    }

    void i_cpu_je(const instruction &ins) noexcept {
        if (ins.cpu->flags.ceb == 0) {
            return;
        }
 
        j_branch(ins);
    }
    
    void i_cpu_jne(const instruction &ins) noexcept {
        if (ins.cpu->flags.ceb == 1) {
            return;
        }

        j_branch(ins);
    }
    
    void i_cpu_jgr(const instruction &ins) noexcept {
        if (ins.cpu->flags.cgrb == 0 || ins.cpu->flags.ceb == 1) {
            return;
        }

        i_cpu_jmp(ins);
    }
    
    void i_cpu_jls(const instruction &ins) noexcept {
        if (ins.cpu->flags.clsb == 0 || ins.cpu->flags.ceb == 1) {
            return;
        }

        j_branch(ins);
    }
    
    void i_cpu_jge(const instruction &ins) noexcept {
        if (ins.cpu->flags.cgrb == 0 || ins.cpu->flags.ceb == 0) {
            return;
        }

        j_branch(ins);
    }
    
    void i_cpu_jle(const instruction &ins) noexcept {
        if (ins.cpu->flags.clsb == 0 || ins.cpu->flags.ceb == 0) {
            return;
        }

        j_branch(ins);
    }
}
