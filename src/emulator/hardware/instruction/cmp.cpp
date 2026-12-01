#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_cmpeq(hw::cpu *cpu) noexcept {
        auto arg0 = cpu->istate.args[0];
        auto arg1 = cpu->istate.args[1];

        u64 a, b;
        if (cpu->istate.wdsz == hw::cpu::word_size::_32) { 
            a = arg0.value<u32>();
            b = arg1.value<u32>();
            a = { (u32)1 };
            a = { static_cast<u32>(1) };
        } else {
            a = arg0.value<u64>();
            b = arg1.value<u64>();
        }

        if (a == b) {
            cpu->hwreg.flags |= (1 << 1);
        } else {
            cpu->hwreg.flags &= ~(1 << 1);
        }
    }
    
    void i_cpu_cmpneq(hw::cpu *cpu) noexcept {
        auto arg0 = cpu->istate.args[0];
        auto arg1 = cpu->istate.args[1];

        u64 a, b;
        if (cpu->istate.wdsz == hw::cpu::word_size::_32) { 
            a = arg0.value<u32>();
            b = arg1.value<u32>();
        } else {
            a = arg0.value<u64>();
            b = arg1.value<u64>();
        }

        if (a != b) {
            cpu->hwreg.flags |= (1 << 2);
        } else {
            cpu->hwreg.flags &= ~(1 << 2);
        }
    }
    
    void i_cpu_cmpgr(hw::cpu *cpu) noexcept {
        auto arg0 = cpu->istate.args[0];
        auto arg1 = cpu->istate.args[1];

        u64 a, b;
        if (cpu->istate.wdsz == hw::cpu::word_size::_32) { 
            a = arg0.value<u32>();
            b = arg1.value<u32>();
        } else {
            a = arg0.value<u64>();
            b = arg1.value<u64>();
        }

        if (a > b) {
            cpu->hwreg.flags |= (1 << 3);
        } else {
            cpu->hwreg.flags &= ~(1 << 3);
        }
    }

    void i_cpu_cmpls(hw::cpu *cpu) noexcept {
        auto arg0 = cpu->istate.args[0];
        auto arg1 = cpu->istate.args[1];

        u64 a, b;
        if (cpu->istate.wdsz == hw::cpu::word_size::_32) { 
            a = arg0.value<u32>();
            b = arg1.value<u32>();
        } else {
            a = arg0.value<u64>();
            b = arg1.value<u64>();
        }

        if (a < b) {
            cpu->hwreg.flags |= (1 << 4);
        } else {
            cpu->hwreg.flags &= ~(1 << 4);
        }
    }
    
    void i_cpu_cmpgreq(hw::cpu *cpu) noexcept {
        auto arg0 = cpu->istate.args[0];
        auto arg1 = cpu->istate.args[1];

        u64 a, b;
        if (cpu->istate.wdsz == hw::cpu::word_size::_32) { 
            a = arg0.value<u32>();
            b = arg1.value<u32>();
        } else {
            a = arg0.value<u64>();
            b = arg1.value<u64>();
        }

        if (a >= b) {
            cpu->hwreg.flags |= (1 << 5);
        } else {
            cpu->hwreg.flags &= ~(1 << 5);
        }
    }
    
    void i_cpu_cmplseq(hw::cpu *cpu) noexcept {
        auto arg0 = cpu->istate.args[0];
        auto arg1 = cpu->istate.args[1];

        u64 a, b;
        if (cpu->istate.wdsz == hw::cpu::word_size::_32) { 
            a = arg0.value<u32>();
            b = arg1.value<u32>();
        } else {
            a = arg0.value<u64>();
            b = arg1.value<u64>();
        }

        if (a <= b) {
            cpu->hwreg.flags |= (1 << 6);
        } else {
            cpu->hwreg.flags &= ~(1 << 6);
        }
    }
}
