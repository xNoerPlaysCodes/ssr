#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_clrcmp(hw::cpu *cpu) noexcept {
        cpu->hwreg.flags &= ~(0b1111110);
    }
}
