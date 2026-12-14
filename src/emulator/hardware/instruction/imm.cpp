#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_cpyi0(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.rd);
        u8 imm = ins.i_imm;
        val = (val & 0xFFFFFF00) | (imm);
        ins.cpu->r_write(ins.rd, val);
    }
    
    void i_cpu_cpyi1(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.rd);
        u8 imm = ins.i_imm;
        val = (val & 0xFFFF00FF) | (imm << 8);
        ins.cpu->r_write(ins.rd, val);
    }
    
    void i_cpu_cpyi2(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.rd);
        u8 imm = ins.i_imm;
        val = (val & 0xFF00FFFF) | (imm << 16);
        ins.cpu->r_write(ins.rd, val);
    }

    void i_cpu_cpyi3(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.rd);
        u8 imm = ins.i_imm;
        val = (val & 0x00FFFFFF) | (imm << 24);
        ins.cpu->r_write(ins.rd, val);
    }

    void i_cpu_addi(const instruction &ins) noexcept {
        u32 a = ins.cpu->r_read(ins.ra);
        u32 b = se_16_32(se_8_16(ins.i_imm));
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
