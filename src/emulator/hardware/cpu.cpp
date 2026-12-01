#include "ssr/ssr.hpp"
#include <exception>
#include <spdlog/spdlog.h>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>
#include <ssr/assert.hpp>

namespace ssr::hw {
    cpu::cpu(size_t mem_size) noexcept {
        mem.resize(mem_size);
        pc.as_64 = ssr::reset_vector; 
    }

    u8 cpu::fetch() noexcept {
        if (istate.wdsz == word_size::_64) {
            return mem.at(pc.as_64++);
        } else {
            return mem.at(pc.as_32++);
        }
    }

    bool cpu::plb() const noexcept {
        return hwreg.flags & (1 << 0);
    }

    void cpu::pc_write(u64 address) noexcept {
        if (istate.wdsz == word_size::_64) {
            pc.as_64 = address;
        } else {
            pc.as_32 = address & 0xFFFF'FFFF;
        }
    }

    u64 cpu::pc_read() noexcept {
        if (istate.wdsz == word_size::_64) {
            return pc.as_64;
        } else {
            return pc.as_32;
        }
    }

    void cpu::save_regs() noexcept {
        hwreg.spc = pc;
        if (istate.wdsz == word_size::_64) {
            hwreg.ssp.as_64 = iregs.as_64[31];
        } else {
            hwreg.ssp.as_32 = iregs.as_32[31];
        }
    }

    void cpu::restore_regs() noexcept {
        pc = hwreg.spc;
        if (istate.wdsz == word_size::_64) {
            iregs.as_64[31] = hwreg.ssp.as_64;
        } else {
            iregs.as_32[31] = hwreg.ssp.as_32;
        }
    }

    u64 cpu::exc_vector(exception_id eid) noexcept {
        u8 id = static_cast<u8>(eid);
        if (istate.wdsz == word_size::_64) {
            u64 base = ssr::exc_vector + id * 8;
            return le_combine(std::array<u8, 8>{
                mem.at(base),
                mem.at(base+1),
                mem.at(base+2),
                mem.at(base+3),
                mem.at(base+4),
                mem.at(base+5),
                mem.at(base+6),
                mem.at(base+7)
            });
        } else {
            u64 base = ssr::exc_vector + id * 8;
            return le_combine(std::array<u8, 4>{
                mem.at(base),
                mem.at(base+1),
                mem.at(base+2),
                mem.at(base+3),
            });
        }
    }

    void cpu::exception(exception_id id) noexcept {
        if (plb() == plb_state::unprivileged) {
            save_regs();
            // Set Ex.PLB
            hwreg.exception |= (1 << 3);
            // Unset PLB
            hwreg.flags &= ~(1 << 0);
            // Unset Ex.STATE
            hwreg.exception &= ~(1 << 2);
            pc_write(exc_vector(id));
        } else {
            if ((hwreg.exception & (1 << hwreg.exception)) == 0) {
                spdlog::warn("Ignoring nested exception");
                return;
            }

            // Unset Ex.PLB
            hwreg.exception &= ~(1 << 3);
            // Unset Ex.STATE
            hwreg.exception &= ~(1 << 2);
            pc_write(exc_vector(id));
        }
    }

    void cpu::exreturn() noexcept {
        if (hwreg.exception & (1 << 3)) {
            hwreg.flags |= (1 << 0);
        } else {
            hwreg.flags &= ~(1 << 0);
        }

        restore_regs();

        hwreg.exception |= (1 << 2);
    }

    std::array<i_cpu_handler, 64> opcode_dispatch_table = {
#define CATI(x, y) x##y
#define CAT(x, y) CATI(x, y)
#define X(a) CAT(i_cpu_, a),
#include <ssr/hardware/instruction/list.h>
#undef X
#undef CAT
#undef CATI
    };

    u16 cpu::le_combine(u8 lo, u8 hi) noexcept {
        return (hi << 8) | lo;
    }

    u32 cpu::le_combine(std::array<u8, 4> n) noexcept {
        return (n[3] << 24) | (n[2] << 16) | (n[1] << 8) | n[0];
    }

    u64 cpu::le_combine(std::array<u8, 8> n) noexcept {
        return (static_cast<u64>(n[7]) << 56) | 
            (static_cast<u64>(n[6]) << 48) | 
            (static_cast<u64>(n[5]) << 40) | 
            (static_cast<u64>(n[4]) << 32) |
            (n[3] << 24) | 
            (n[2] << 16) | 
            (n[1] << 8) | 
            n[0];
    }

    void cpu::fde_cycle(u64 n) noexcept {
        if (n == 0) {
            n = std::numeric_limits<u64>::max();
        }

        while (n--) {
            u8 opcode = fetch();
            switch (opcode) {
                case 0b111111'00:
                case 0b111111'01:
                case 0b111111'10:
                case 0b111111'11:
                {
                    u8 sel_n = (opcode >> 1) & 0b1;
                    u8 rimm = opcode & 0b1;
                    auto &arg = istate.args[sel_n];

                    if (rimm == 0) {
                        // Register
                        u8 regsel = fetch();
                        arg.regwidth = (regsel >> 6) & 0b11;
                        arg.reg = regsel & 0b111111;
                        arg.type = argument_type::reg;
                    } else {
                        u8 immwidth = fetch();
                        u8 bytes_to_read = immwidth & 0x7F;

                        // dream code here
                        switch (bytes_to_read) {
                            case 1:
                                arg.imm8 = fetch();
                                arg.type = argument_type::imm8;
                                break;
                            case 2:
                                arg.imm16 = le_combine(fetch(), fetch());
                                arg.type = argument_type::imm16;
                                break;
                            case 4:
                                arg.imm32 = le_combine(std::array<u8, 4>{fetch(), fetch(), fetch(), fetch()});
                                arg.type = argument_type::imm32;
                                break;
                            case 8:
                                arg.imm64 = le_combine(std::array<u8, 8>{fetch(), fetch(), fetch(), fetch(), fetch(), fetch(), fetch(), fetch()});
                                arg.type = argument_type::imm64;
                                break;
                        }

                        arg.imm_repr = (immwidth >> 7) & 0b1;
                    }
                    break;
                }
                case 0x01:
                {
                    spdlog::error("Prefix unimplemented: {:02X}", opcode);
                    std::terminate();
                }
                case 0x02:
                {
                    spdlog::error("Prefix unimplemented: {:02X}", opcode);
                    std::terminate();
                }
                default:
                {
                    opcode_dispatch_table[opcode](this);
                    break;
                }
            }
        }
    }
}
