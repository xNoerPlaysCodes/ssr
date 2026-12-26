#include "nutils/types.hpp"
#include "spdlog/spdlog.h"
#include "ssr/hardware/hw.hpp"
#include "ssr/hardware/instruction/instruction.hpp"
#include <iostream>
#include <ssr/hardware/cpu.hpp>
#include <unordered_map>
#include <array>

namespace ssr::hw {
    cpu::cpu(u8 *mem, u32 sz) noexcept
        : memory(mem)
        , memory_sz(sz)
    {
        memory_controller.init(sz);
        disk_controller.init({});

        // Memory Controller
        pmio_read32_map[port::dram_access] = [&]() -> u32 {
            return memory_controller.read32();
        };

        pmio_write8_map[port::dram_access] = [&](u8 value) -> void {
            memory_controller.write8(value);
        };

        // Serial Controller
        pmio_write8_map[port::serial_write] = [&](u8 value) -> void {
            serial_controller.write8(value);
        };

        // Timer
        pmio_write8_map[port::timer] = [&](u8 value) -> void {
            timer.write8(value);
        };

        pmio_read32_map[port::timer] = [&]() -> u32 {
            return timer.value;
        };

        // Disk Controller
        pmio_read32_map[port::disk_read] = [&]() -> u32 {
            return disk_controller.read();
        };

        pmio_write32_map[port::disk_read] = [&](u32 data) -> void {
            disk_controller.disk_prep_read(data);
        };

        pmio_read8_map[port::disk_ready] = [&]() -> u8 {
            return disk_controller.query_readiness();
        };

        pmio_write8_map[port::emu_sig] = [&](u8 value) -> void {
            spdlog::debug("vPort Write: EMU_SIG");
            switch (value) {
                case 0:
                    spdlog::info("Exiting");
                    this->sig_stop = true;
                    break;
                case 1:
                    spdlog::info("Trigger Register Dump");
                    std::cout << regdump();
                    break;
            }
        };
    }

    u16 cpu::fetch() noexcept {
        if (pc % 2 != 0) {
            request_exception(exception_id::misaligned_memory_access);
        }
        u16 op = memory[pc] | (memory[pc + 1] << 8);
        pc += 2;
        return op;
    }

    std::string cpu::regdump() noexcept {
        return fmt::format(R"(r0: {:08X}, r1: {:08X}, r2: {:08X}, r3: {:08X},
r4: {:08X}, r5: {:08X}, r6: {:08X}, r7: {:08X}
r8: {:08X}, r9: {:08X}, r10: {:08X}, r11: {:08X}
r12: {:08X}, r13: {:08X}, r14: {:08X}, r15: {:08X}

PC: {:08X}
SSP: {:08X}
SPC: {:08X}
CR0: {:08X}
HI: {:08X}
LO: {:08X}
EXCI: {:08X}
LR: {:08X}
KSP: {:08X}
FLAGS: {:08b}
)", 0, iregs[1], iregs[2], iregs[3], iregs[4], iregs[5], iregs[6], iregs[7], iregs[8], iregs[9], iregs[10], iregs[11], iregs[12], iregs[13], iregs[14], iregs[15], pc, ssp, spc, cr0.read(), hi, lo, exci, lr, ksp, flags.read());
    }

    i_cpu_handler cpu::decode_extra(const instruction &ins) noexcept {
        switch (ins.rd) {
            default:
                return std::array<i_cpu_handler, 16> {
                    i_cpu_cmp,
                    i_cpu_cmpu,
                    nullptr,
                    i_cpu_je,
                    i_cpu_jne,
                    i_cpu_jgr,
                    i_cpu_jls,
                    i_cpu_jge,
                    i_cpu_jle,
                    i_cpu_in,
                    i_cpu_out,
                    i_cpu_xchg,
                    i_cpu_stm,
                    i_cpu_sll,
                    i_cpu_srl,
                    i_cpu_sra,
                }[ins.rd];
            case 0x2:
                switch (ins.rb) {
                    default:
                        return std::array<i_cpu_handler, 15>{
                            i_cpu_sextb,
                            i_cpu_sexth,
                            i_cpu_jmpr,
                            i_cpu_jalr,
                            i_cpu_int_,
                            i_cpu_mtcr0,
                            i_cpu_mfcr0,
                            i_cpu_mfssp,
                            i_cpu_mfexci,
                            i_cpu_mfhi,
                            i_cpu_mthi,
                            i_cpu_mflo,
                            i_cpu_mtlo,
                            i_cpu_mtksp,
                            i_cpu_cpuid,
                        }[ins.rb];
                    case 0xF:
                        return std::array<i_cpu_handler, 6>{
                            i_cpu_ei,
                            i_cpu_di,
                            i_cpu_iret,
                            i_cpu_ret,
                            i_cpu_halt,
                            i_cpu_nop,
                        }[ins.ra];
                }
                break;
        }
    }

    i_cpu_handler cpu::decode_extra2(const instruction &ins) noexcept {
        switch (ins.rd) {
            default:
                return std::array<i_cpu_handler, 11> {
                    i_cpu_modinsbhv,
                    i_cpu_not,
                    i_cpu_neg,
                    i_cpu_mul,
                    i_cpu_div,
                    i_cpu_divu,
                    i_cpu_clz,
                    i_cpu_popcnt,
                    i_cpu_sllv,
                    i_cpu_srlv,
                    i_cpu_srav
                }[ins.rd];
            case 0xF:
                return std::array<i_cpu_handler, 8> {
                    i_cpu_mtflags,
                    i_cpu_mfflags,
                    i_cpu_mtlr,
                    i_cpu_mflr,
                    i_cpu_mtspc,
                    i_cpu_mfspc,
                    i_cpu_zextb,
                    i_cpu_zexth
                }[ins.rb];
        }
    }

    void cpu::request_exception(exception_id id, u16 argument) noexcept {
        request_exception(static_cast<u32>(id), argument);
    }

    void cpu::request_exception(u32 id, u16 argument) noexcept {
        struct exception {
            u32 id;
            u16 argument;
        };
        static std::optional<exception> pending = std::nullopt;
        if (id > 1024) {
            spdlog::error("{0} / 0x{0:02X} is too high of an exception ID!", id);
            std::terminate();
        }

        if (cr0.ib == 0 && mib_old_ib_state.has_value()) {
            pending = exception {
                .id = id,
                .argument = argument
            };
            return;
        }

        if (pending.has_value()) {
            exception exc = pending.value();
            pending = std::nullopt;
            request_exception(exc.id, exc.argument); // Rerequest queued exception first
        }

        ssp = r_read(15);
        spc = pc;

        r_write(15, ksp);
        pc = m_read32(id * sizeof(u32));

        // Put argument bits into bits 31..16
        exci |= static_cast<u32>(static_cast<u32>(argument) << 16);
        exci |= 1u << 10; // Set ACTIVE bit
        exci |= id & 0x3FF; // Change low 10 bits of EXCI to EID

        cr0.ib = 0;
    }

    void cpu::iret() noexcept {
        pc = spc;
        r_write(15, ssp);
        exci &= ~(1u << 10); // Clear ACTIVE bit
        exci &= ~(0xFFFF0000u);
        cr0.ib = 1;
    }

    instruction cpu::decode(u16 op) noexcept {
        instruction ins;
        ins.cpu = this;
        ins.entire = op;
        ins.it_rt_bit = op >> 15;
        ins.opcode = (op >> 12) & 0b111;
        ins.rd = (op >> 8) & 0xF;
        ins.rb = (op >> 4) & 0xF;
        ins.ra = op & 0xF;
        ins.i_reg = (op >> 8) & 0xF;
        ins.i_imm = op & 0xFF;
        ins.j_off = op & 0xFFF;

        i_cpu_handler handler = nullptr;

        static const std::unordered_map<u8, i_cpu_handler> r_opcode_map = {
            { 0b010, i_cpu_add },
            { 0b011, i_cpu_sub },
            { 0b100, i_cpu_ldm },
            { 0b101, i_cpu_and },
            { 0b110, i_cpu_or },
            { 0b111, i_cpu_xor },
        }; 
        
        static const std::unordered_map<u8, i_cpu_handler> i_opcode_map = {
            { 0b000, i_cpu_cpyi0 },
            { 0b001, i_cpu_cpyi1 },
            { 0b010, i_cpu_cpyi2 },
            { 0b011, i_cpu_cpyi3 },
            { 0b100, i_cpu_addi },
            { 0b101, i_cpu_cmpi },
            { 0b110, i_cpu_jmp },
            { 0b111, i_cpu_jal },
        }; 

        if (ins.it_rt_bit == 1) {
            switch (ins.opcode) {
                case 0b000:
                    handler = decode_extra(ins);
                    break;
                case 0b001:
                    handler = decode_extra2(ins);
                    break;
                default:
                    handler = r_opcode_map.at(ins.opcode);
                    break;
            }
        } else {
            handler = i_opcode_map.at(ins.opcode);
        }

        ins.handler = handler;
        return ins;
    }

    void cpu::execute(const instruction &ins) noexcept {
        ins.handler(ins);
    }

    void cpu::run(u64 n) noexcept {
        if (n == 0) {
            n = std::numeric_limits<u64>::max();
        }
        
        while (n-- && !sig_stop) {
            u16 op = fetch();

            bool mib_this_instr_old = mib_this_instr;

            execute(decode(op));

            if (mib_this_instr_old && mib_this_instr) {
                mib_this_instr = false;
                cr0.ib = mib_old_ib_state.value();
                mib_old_ib_state = std::nullopt;
                ins_bhv = {};
            }

            ++timer.value;
            if (timer.fire_irq()) {
                request_exception(irq::timer, timer.value);
            }
        }
    }

    bool cpu::ensure_privileged() noexcept {
        if (cr0.plb == 0) {
            return true;
        } else {
            request_exception(exception_id::insufficient_privileges);
            return false;
        }
    }

    u32 cpu::m_read32(u32 addr) noexcept {
        return memory[addr] | (memory[addr + 1] << 8) | (memory[addr + 2] << 16) | (memory[addr + 3] << 24);
    }

    u16 cpu::m_read16(u32 addr) noexcept {
        return memory[addr] | (memory[addr + 1] << 8);
    }

    u8 cpu::m_read8(u32 addr) noexcept {
        return memory[addr];
    }
    
    void cpu::m_write32(u32 addr, u32 value) noexcept {
        memory[addr] = value & 0xFF;
        memory[addr + 1] = (value >> 8) & 0xFF;
        memory[addr + 2] = (value >> 16) & 0xFF;
        memory[addr + 3] = (value >> 24) & 0xFF;
    }

    void cpu::m_write16(u32 addr, u16 value) noexcept {
        memory[addr] = value & 0xFF;
        memory[addr + 1] = (value >> 8) & 0xFF;
    }

    void cpu::m_write8(u32 addr, u8 value) noexcept {
        memory[addr] = value;
    }
    
    u32 cpu::p_read32(u32 port) noexcept {
        ensure_port_accessable(port, pmio_read32_map);
        return pmio_read32_map.at(port)();
    }

    u16 cpu::p_read16(u32 port) noexcept {
        ensure_port_accessable(port, pmio_read16_map);
        return pmio_read16_map.at(port)();
    }

    u8 cpu::p_read8(u32 port) noexcept {
        ensure_port_accessable(port, pmio_read8_map);
        return pmio_read8_map.at(port)();
    }
    
    void cpu::p_write32(u32 port, u32 value) noexcept {
        ensure_port_accessable(port, pmio_write32_map);
        pmio_write32_map.at(port)(value);
    }

    void cpu::p_write16(u32 port, u16 value) noexcept {
        ensure_port_accessable(port, pmio_write16_map);
        pmio_write16_map.at(port)(value);
    }

    void cpu::p_write8(u32 port, u8 value) noexcept {
        ensure_port_accessable(port, pmio_write8_map);
        pmio_write8_map.at(port)(value);
    }

    bool cpu::valid_cr0([[maybe_unused]] u32 value) noexcept {
        // Bit 0: PLB
        // Privilege Bit (Privilege Selector)
        // 0 = Privileged
        // 1 = Unprivileged
        //
        // Bit 1: IB
        // Interrupt Bit (Master Interrupt Enable Bit)
        // 0 = Interrupts Disabled
        // 1 = Interrupts Enabled
        //
        // Bits 0, 1: No need for verification of values, not mutually
        // exclusive with any other bits
        
        return true;
    }

    u32 cpu::cpuid(u32 arg) noexcept {
        switch (arg) {
            case 0:
                return 0;
        }

        return 0xFFFF'FFFF;
    }
}
