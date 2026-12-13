#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_and(const instruction &ins) noexcept {
        ins.cpu->r_write(ins.rd, ins.cpu->r_read(ins.rb) & ins.cpu->r_read(ins.ra));
    }
}
