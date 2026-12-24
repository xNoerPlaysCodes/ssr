#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_out(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        u32 port = ins.cpu->r_read(ins.rb);
        u32 value = ins.cpu->r_read(ins.ra);

        if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_32)) {
            ins.cpu->p_write32(port, value);
        } else if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_16)) {
            ins.cpu->p_write16(port, value);
        } else if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_8)) {
            ins.cpu->p_write8(port, value);
        } else {
            ins.cpu->p_write32(port, value);
        }
    }
}
