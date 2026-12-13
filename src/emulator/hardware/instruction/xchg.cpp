#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_xchg(const instruction &ins) noexcept {
        u32 ra = ins.cpu->r_read(ins.ra);
        u32 rb = ins.cpu->r_read(ins.rb);
        ins.cpu->r_write(ins.rb, ra);
        ins.cpu->r_write(ins.ra, rb);
    }
}
