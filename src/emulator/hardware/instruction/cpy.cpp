#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_cpy(hw::cpu *cpu) noexcept {
        if (cpu->istate.args[0].type != hw::cpu::argument_type::reg) {
            cpu->exception(hw::cpu::exception_id::argument_ex);
            return;
        }

        auto dst = cpu->istate.args[0].reg_();
        if (cpu->istate.wdsz == hw::cpu::word_size::_64) {
            cpu->r_write(dst.width, dst.n, cpu->istate.args[1].value<u64>());
        } else {
            cpu->r_write(dst.width, dst.n, cpu->istate.args[1].value<u32>());
        }
    }
}
