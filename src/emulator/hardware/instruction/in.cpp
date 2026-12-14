#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_in(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }
        u32 value;
        u32 port = ins.cpu->r_read(ins.rb);
        if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_32)) {
            value = ins.cpu->p_read32(port);
        } else if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_16)) {
            value = ins.cpu->p_read16(port);
        } else if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_8)) {
            value = ins.cpu->p_read8(port);
        } else {
            value = ins.cpu->p_read32(port);
        }
        ins.cpu->r_write(ins.ra, value);
    }
}
