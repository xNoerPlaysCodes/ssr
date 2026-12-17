#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_cmp(const instruction &ins) noexcept {
        u32 a = ins.cpu->r_read(ins.ra);
        u32 b = ins.cpu->r_read(ins.rb);

        i32 s_a = std::bit_cast<i32>(a);
        i32 s_b = std::bit_cast<i32>(b);

        ins.cpu->flags.ceb = a == b;

        ins.cpu->flags.clsb = s_a < s_b;
        ins.cpu->flags.cgrb = s_a > s_b;
    }

    void i_cpu_cmpu(const instruction &ins) noexcept {
        u32 a = ins.cpu->r_read(ins.ra);
        u32 b = ins.cpu->r_read(ins.rb);

        ins.cpu->flags.ceb = a == b;

        ins.cpu->flags.clsb = a < b;
        ins.cpu->flags.cgrb = a > b;
    }

    void i_cpu_cmpi(const instruction &ins) noexcept {
        u32 a = ins.cpu->r_read(ins.ra);
        u32 imm;
        if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::comparison_type, hw::cpu::unsigned_)) {
            imm = ins.i_imm;
        } else if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::comparison_type, hw::cpu::signed_)) {
            imm = se_16_32(se_8_16(ins.i_imm));
        }
        else {
            imm = ins.i_imm;
        }

        ins.cpu->flags.ceb = a == imm;

        ins.cpu->flags.clsb = a < imm;
        ins.cpu->flags.cgrb = a > imm;
    }
}
