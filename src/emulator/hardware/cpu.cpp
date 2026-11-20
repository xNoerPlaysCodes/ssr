#include <exception>
#include <spdlog/spdlog.h>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr::hw {
    cpu::cpu(size_t mem_size) noexcept {
        this->mem.resize(mem_size);
    }

    u8 cpu::fetch() noexcept {
        if (istate.wdsz == word_size::_64) {
            return mem.at(pc.as_64++);
        } else {
            return mem.at(pc.as_32++);
        }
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
