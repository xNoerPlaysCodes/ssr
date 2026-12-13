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
        ins.cpu->flags.cneb = a != b;

        ins.cpu->flags.clsb = s_a < s_b;
        ins.cpu->flags.cgrb = s_a > s_b;
        ins.cpu->flags.cleb = s_a <= s_b;
        ins.cpu->flags.cgeb = s_a >= s_b;
    }

    void i_cpu_cmpu(const instruction &ins) noexcept {
        u32 a = ins.cpu->r_read(ins.ra);
        u32 b = ins.cpu->r_read(ins.rb);

        ins.cpu->flags.ceb = a == b;
        ins.cpu->flags.cneb = a != b;

        ins.cpu->flags.clsb = a < b;
        ins.cpu->flags.cgrb = a > b;
        ins.cpu->flags.cleb = a <= b;
        ins.cpu->flags.cgeb = a >= b;
    }

    void i_cpu_cmpi(const instruction &ins) noexcept {
        u32 a = ins.cpu->r_read(ins.ra);
        u32 se_imm = se_16_32(se_8_16(ins.i_imm));

        ins.cpu->flags.ceb = a == se_imm;
        ins.cpu->flags.cneb = a != se_imm;

        ins.cpu->flags.clsb = a < se_imm;
        ins.cpu->flags.cgrb = a > se_imm;
        ins.cpu->flags.cleb = a <= se_imm;
        ins.cpu->flags.cgeb = a >= se_imm;
    }
}
