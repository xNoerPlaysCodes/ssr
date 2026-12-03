#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

// Comparison: set/clear one FLAGS bit from an unsigned comparison of arg0 and arg1.

namespace ssr {
    namespace {
        using flag = hw::cpu::flag;

        template<typename Cmp>
        void compare(hw::cpu &cpu, u8 flag_bit, Cmp cmp) {
            const u64 a = cpu.arg_value(0);
            const u64 b = cpu.arg_value(1);
            cpu.set_flag(flag_bit, cmp(a, b));
        }
    }

    void i_cpu_clrcmp(hw::cpu &cpu) {
        cpu.set_flag(flag::all_cmp, false);
    }

    void i_cpu_cmpeq(hw::cpu &cpu) { compare(cpu, flag::cmpeq, [](u64 a, u64 b) { return a == b; }); }
    void i_cpu_cmpneq(hw::cpu &cpu) { compare(cpu, flag::cmpneq, [](u64 a, u64 b) { return a != b; }); }
    void i_cpu_cmpgr(hw::cpu &cpu) { compare(cpu, flag::cmpgr, [](u64 a, u64 b) { return a > b; }); }
    void i_cpu_cmpls(hw::cpu &cpu) { compare(cpu, flag::cmpls, [](u64 a, u64 b) { return a < b; }); }
    void i_cpu_cmpgreq(hw::cpu &cpu) { compare(cpu, flag::cmpgreq, [](u64 a, u64 b) { return a >= b; }); }
    void i_cpu_cmplseq(hw::cpu &cpu) { compare(cpu, flag::cmplseq, [](u64 a, u64 b) { return a <= b; }); }
}
