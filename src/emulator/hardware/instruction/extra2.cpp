#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_modinsbhv(const instruction &ins) noexcept {
        ins.cpu->mib_old_ib_state = static_cast<bool>(ins.cpu->cr0.ib);
        ins.cpu->mib_this_instr = true;
        ins.cpu->cr0.ib = 0;
        ins.cpu->ins_bhv.class_ = ins.ra; // field:ra
        ins.cpu->ins_bhv.bhv = ins.rb; // field:rb
    }

    void i_cpu_not(const instruction &ins) noexcept {
        ins.cpu->r_write(ins.rb, ~ins.cpu->r_read(ins.ra));
    }
    
    void i_cpu_neg(const instruction &ins) noexcept {
        ins.cpu->r_write(ins.rb, std::bit_cast<u32>(-std::bit_cast<i32>(ins.cpu->r_read(ins.ra))));
    }

    void i_cpu_mul(const instruction &ins) noexcept {
        u64 res = static_cast<u64>(ins.cpu->r_read(ins.ra)) * static_cast<u64>(ins.cpu->r_read(ins.rb));
        ins.cpu->hi = res >> 32;
        ins.cpu->lo = res & 0xFFFF'FFFF;
    }
    
    void i_cpu_div(const instruction &ins) noexcept {
        ins.cpu->request_exception(hw::cpu::exception_id::reserved_instruction);
        // TODO: Implement
    }
    
    void i_cpu_divu(const instruction &ins) noexcept {
        ins.cpu->request_exception(hw::cpu::exception_id::reserved_instruction);
        // TODO: Implement
    }

    void i_cpu_clz(const instruction &ins) noexcept {
        ins.cpu->r_write(ins.rb, std::countl_zero(ins.cpu->r_read(ins.ra)));
    }

    void i_cpu_popcnt(const instruction &ins) noexcept {
        ins.cpu->r_write(ins.rb, std::popcount(ins.cpu->r_read(ins.ra)));
    }
}
