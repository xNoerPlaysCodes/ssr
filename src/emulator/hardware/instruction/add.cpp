#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_add(hw::cpu *cpu) noexcept {
        if (cpu->istate.args[0].type != hw::cpu::argument_type::reg) {
            cpu->exception(hw::cpu::exception_id::argument_ex);
            return;
        }

        if (cpu->istate.wdsz == hw::cpu::word_size::_64) {
            u64 a = cpu->istate.args[0].value<u64>();
            u64 b = cpu->istate.args[1].value<u64>();

            u64 res = a + b;
            auto reg = cpu->istate.args[0].reg_();
            cpu->r_write(reg.width, reg.n, res);
        } else {
            u32 a = cpu->istate.args[0].value<u32>();
            u32 b = cpu->istate.args[1].value<u32>();

            u32 res = a + b;
            auto reg = cpu->istate.args[0].reg_();
            cpu->r_write(reg.width, reg.n, res);
        }
    }
}
