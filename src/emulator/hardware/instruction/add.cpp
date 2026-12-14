#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_add(const instruction &ins) noexcept {
        u32 a = ins.cpu->r_read(ins.ra);
        u32 b = ins.cpu->r_read(ins.rb);
        u32 val = a + b;
        i64 val64 = static_cast<i64>(std::bit_cast<i64>(se_32_64(a)) + std::bit_cast<i64>(se_32_64(b)));
        bool overflow = val64 < -(1ll << 31) || val64 > ((1ll << 31) - 1);
        if (ins.cpu->ins_bhv.is(hw::cpu::bhv_class::overflow_type, hw::cpu::bhv_overflow_type::signed_) && overflow) {
            ins.cpu->ins_bhv = {};
            ins.cpu->request_exception(hw::cpu::exception_id::arithmetic_error);
            return;
        }
        ins.cpu->r_write(ins.rd, val);
    }
}
