#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

// Arithmetic: arg0 := arg0 OP arg1, computed at the CPU's word size.
// The *o variants raise ArithmeticEx on unsigned overflow (carry/borrow) instead of wrapping.

namespace ssr {
    namespace {
        using hw::exception_id;
        using hw::raise_fault;

        enum class op { add, sub, mul, div };

        /// @return true if `a OP b` overflows the word described by `mask`
        bool overflows(op o, u64 a, u64 b, u64 mask) noexcept {
            const bool full = mask == ~u64{0};
            switch (o) {
                case op::add: return full ? (a + b) < a : (a + b) > mask;
                case op::sub: return b > a;
                case op::mul:
                    if (full) {
                        return a != 0 && (a * b) / a != b;
                    }
                    return a * b > mask; // a, b < 2^32, so the product fits in 64 bits
                case op::div: return false;
            }
            return false;
        }

        void arith(hw::cpu &cpu, op o, bool check_overflow) {
            (void)cpu.arg_reg(0); // destination must be a register

            const u64 mask = cpu.word_mask();
            const u64 a = cpu.arg_value(0);
            const u64 b = cpu.arg_value(1);

            if (check_overflow && overflows(o, a, b, mask)) {
                raise_fault(exception_id::arithmetic_ex);
            }

            u64 result = 0;
            switch (o) {
                case op::add: result = a + b; break;
                case op::sub: result = a - b; break;
                case op::mul: result = a * b; break;
                case op::div:
                    if (b == 0) {
                        raise_fault(exception_id::arithmetic_ex);
                    }
                    result = a / b;
                    break;
            }
            cpu.arg_write(0, result & mask);
        }
    }

    void i_cpu_add(hw::cpu &cpu) { arith(cpu, op::add, false); }
    void i_cpu_addo(hw::cpu &cpu) { arith(cpu, op::add, true); }
    void i_cpu_sub(hw::cpu &cpu) { arith(cpu, op::sub, false); }
    void i_cpu_subo(hw::cpu &cpu) { arith(cpu, op::sub, true); }
    void i_cpu_mul(hw::cpu &cpu) { arith(cpu, op::mul, false); }
    void i_cpu_mulo(hw::cpu &cpu) { arith(cpu, op::mul, true); }
    void i_cpu_div(hw::cpu &cpu) { arith(cpu, op::div, false); }
    void i_cpu_divo(hw::cpu &cpu) { arith(cpu, op::div, true); }

    void i_cpu_inc(hw::cpu &cpu) {
        cpu.arg_write(0, (cpu.arg_value(0) + 1) & cpu.word_mask());
    }

    void i_cpu_dec(hw::cpu &cpu) {
        cpu.arg_write(0, (cpu.arg_value(0) - 1) & cpu.word_mask());
    }
}
