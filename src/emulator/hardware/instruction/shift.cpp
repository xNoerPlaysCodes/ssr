#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_sll(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.rb);
        u8 sa = ins.ra == 0 ? 16 : ins.ra;
        ins.cpu->r_write(ins.rb, val << sa);
    }

    void i_cpu_srl(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.rb);
        u8 sa = ins.ra == 0 ? 16 : ins.ra;
        ins.cpu->r_write(ins.rb, val >> sa);
    }
    
    void i_cpu_sra(const instruction &ins) noexcept {
        i32 val = std::bit_cast<i32>(ins.cpu->r_read(ins.rb)); 
        val >>= ins.ra == 0 ? 16 : ins.ra; // field:ra 
        ins.cpu->r_write(ins.rb, std::bit_cast<u32>(val));
    }

    void i_cpu_sllv(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.rb);
        ins.cpu->r_write(ins.rb, val << (ins.cpu->r_read(ins.ra) & 0b11111));
    }

    void i_cpu_srlv(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.rb);
        ins.cpu->r_write(ins.rb, val >> (ins.cpu->r_read(ins.ra) & 0b11111));
    }
    
    void i_cpu_srav(const instruction &ins) noexcept {
        i32 val = std::bit_cast<i32>(ins.cpu->r_read(ins.rb)); 
        val >>= ins.cpu->r_read(ins.ra) & 0b11111; // field:ra 
        ins.cpu->r_write(ins.rb, std::bit_cast<u32>(val));
    }
}
