#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_ldm(const instruction &ins) noexcept {
        u32 value;
        u32 offset = ins.ra; // field:ra
        u32 addr = ins.cpu->r_read(ins.rb);
        if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_32)) {
            offset *= 4;
            value = ins.cpu->m_read32(addr + offset);
        } else if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_16)) {
            offset *= 2;
            value = ins.cpu->m_read16(addr + offset);
        } else if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_8)) {
            offset *= 1;
            value = ins.cpu->m_read8(addr + offset);
        } else {
            offset *= 4;
            value = ins.cpu->m_read32(addr + offset);
        }
        ins.cpu->r_write(ins.rd, value);
    }
}
