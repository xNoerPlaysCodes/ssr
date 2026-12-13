#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_sextb(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.ra);
        u8 val_byte = val & 0xFF;
        ins.cpu->r_write(ins.ra, se_16_32(se_8_16(val_byte)));
    }
    
    void i_cpu_sexth(const instruction &ins) noexcept {
        u32 val = ins.cpu->r_read(ins.ra);
        u16 val_hw = val & 0xFFFF;
        ins.cpu->r_write(ins.ra, se_16_32(val_hw));
    }
}
