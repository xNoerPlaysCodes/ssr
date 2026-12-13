#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_stm(const instruction &ins) noexcept {
        u32 addr = ins.cpu->r_read(ins.ra);
        u32 value = ins.cpu->r_read(ins.rb);

        if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_32)) {
            ins.cpu->m_write32(addr, value);
        } else if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_16)) {
            ins.cpu->m_write16(addr, value);
        } else if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_8)) {
            ins.cpu->m_write8(addr, value);
        } else {
            ins.cpu->m_write32(addr, value);
        }
    }
}
