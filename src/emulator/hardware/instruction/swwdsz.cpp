#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_swwdsz(hw::cpu *cpu) noexcept {
        if (cpu->plb() != hw::cpu::plb_state::privileged) {
            cpu->exception(hw::cpu::exception_id::insufficient_privileges_ex);
            return;
        }

        if (cpu->istate.wdsz == hw::cpu::word_size::_64) {
            u64 sp64 = cpu->iregs.as_64[hw::cpu::sp_idx];
            cpu->pc.as_64 = cpu->pc.as_64 & 0xFFFF'FFFF;
            cpu->hwreg.ssp.as_64 = cpu->hwreg.ssp.as_64 & 0xFFFF'FFFF;
            cpu->hwreg.spc.as_64 = cpu->hwreg.spc.as_64 & 0xFFFF'FFFF;
            cpu->iregs = {};
            cpu->fregs = {};
            cpu->iregs.as_32[hw::cpu::sp_idx] = sp64 & 0xFFFF'FFFF;
            cpu->hwreg.flags = {};

            cpu->istate.wdsz = hw::cpu::word_size::_32;
        } else { // _32
            u32 sp32 = cpu->iregs.as_32[hw::cpu::sp_idx];
            cpu->iregs = {};
            cpu->fregs = {};
            cpu->iregs.as_64[hw::cpu::sp_idx] = sp32;
            cpu->hwreg.flags = {};

            cpu->istate.wdsz = hw::cpu::word_size::_64;
        }
    }
}
