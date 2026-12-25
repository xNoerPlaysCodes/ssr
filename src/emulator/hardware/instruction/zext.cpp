#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_zextb(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.ra);
        u8 val_byte = val & 0xFF;
        ins.cpu->r_write(ins.ra, val_byte);
    }
    
    void i_cpu_zexth(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.ra);
        u16 val_hw = val & 0xFFFF;
        ins.cpu->r_write(ins.ra, val_hw);
    }
}
