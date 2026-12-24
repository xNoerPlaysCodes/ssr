#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_in(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }
        u32 value;
        u32 port = ins.cpu->r_read(ins.ra);
        spdlog::debug("Port: {}", port);
        if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_32)) {
            spdlog::debug("PRD 32");
            value = ins.cpu->p_read32(port);
        } else if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_16)) {
            spdlog::debug("PRD 16");
            value = ins.cpu->p_read16(port);
        } else if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::access_width, hw::cpu::_8)) {
            spdlog::debug("PRD 8");
            value = ins.cpu->p_read8(port);
        } else {
            spdlog::debug("PRD 32");
            value = ins.cpu->p_read32(port);
        }
        ins.cpu->r_write(ins.rb, value);
    }
}
