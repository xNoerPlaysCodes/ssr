#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

#include <algorithm>
#include <limits>
#include <spdlog/spdlog.h>
#include <stdexcept>

namespace ssr {
    namespace {
        constexpr std::array<instruction_info, 256> build_instruction_table() {
            std::array<instruction_info, 256> table{};
#define X(name, opcode, flags) table[opcode] = instruction_info{#name, &i_cpu_##name, (flags)};
#include <ssr/hardware/instruction/list.h>
#undef X
            return table;
        }

        constinit const std::array<instruction_info, 256> instruction_table = build_instruction_table();
    }

    const instruction_info &instruction_lookup(u8 opcode) noexcept {
        return instruction_table[opcode];
    }
}

namespace ssr::hw {
    namespace {
        /// SPECIAL (sel.N) opcodes occupy 0b111111xx
        constexpr u8 special_mask = 0b1111'1100;

        /// Minimum memory size: the exception vector table, INTID and the reset vector must exist
        constexpr std::size_t min_mem_size = 0x100;

        /// Maximum number of nested exceptions ignored before the CPU resets
        constexpr u8 max_nested_exceptions = 5;

        namespace port {
            constexpr u64 memory_controller = 0x00;
            constexpr u64 timer = 0x01;
            constexpr u64 serial = 0x02;
        }
    }

    const char *exception_name(exception_id id) noexcept {
        switch (id) {
            case exception_id::argument_ex: return "ArgumentEx";
            case exception_id::invalid_opcode_ex: return "InvalidOpcodeEx";
            case exception_id::reserved_opcode_ex: return "ReservedOpcodeEx";
            case exception_id::insufficient_privileges_ex: return "InsufficientPrivilegesEx";
            case exception_id::interrupt_ex: return "InterruptEx";
            case exception_id::bad_memory_access_ex: return "BadMemoryAccessEx";
            case exception_id::unmapped_page_ex: return "UnmappedPageEx";
            case exception_id::arithmetic_ex: return "ArithmeticEx";
            case exception_id::invalid_port_access_size_ex: return "InvalidPortAccessSizeEx";
            case exception_id::word_size_ex: return "WordSizeEx";
        }
        return "UnknownEx";
    }

    cpu::cpu(std::size_t mem_size) {
        if (mem_size < min_mem_size) {
            throw std::invalid_argument("memory size must be at least 256 bytes");
        }
        mem.resize(mem_size);
        reset();
    }

    void cpu::reset() noexcept {
        iregs = {};
        fregs = {};
        hwreg = {};
        istate = {};
        timer = {};
        halted = false;
        pc.as_64 = ssr::reset_vector;
    }

    // ---------------------------------------------------------------- flags

    bool cpu::plb() const noexcept {
        return flag_set(flag::plb);
    }

    void cpu::set_flag(u8 mask, bool value) noexcept {
        if (value) {
            hwreg.flags |= mask;
        } else {
            hwreg.flags &= static_cast<u8>(~mask);
        }
    }

    // ---------------------------------------------------------------- PC

    void cpu::pc_write(u64 address) noexcept {
        if (is_64()) {
            pc.as_64 = address;
        } else {
            pc.as_32 = static_cast<u32>(address);
        }
    }

    u64 cpu::pc_read() const noexcept {
        return is_64() ? pc.as_64 : pc.as_32;
    }

    // ---------------------------------------------------------------- registers

    u8 cpu::reg_bits(u8 width_code) const {
        static constexpr std::array<u8, 4> widths_64 = {64, 32, 16, 8};
        static constexpr std::array<u8, 4> widths_32 = {32, 16, 8, 0};

        const u8 bits = (is_64() ? widths_64 : widths_32).at(width_code & 0b11);
        if (bits == 0) {
            raise_fault(exception_id::argument_ex);
        }
        return bits;
    }

    u64 cpu::reg_full(u8 n) const noexcept {
        if (n == 0) {
            return 0;
        }
        return is_64() ? iregs.as_64[n & 0x1F] : iregs.as_32[n & 0x3F];
    }

    void cpu::reg_full_write(u8 n, u64 value) noexcept {
        if (n == 0) {
            return; // R0 ignores writes
        }
        if (is_64()) {
            iregs.as_64[n & 0x1F] = value;
        } else {
            iregs.as_32[n & 0x3F] = static_cast<u32>(value);
        }
    }

    u64 cpu::r_read(u8 width_code, u8 n) const {
        return reg_full(n) & low_mask(reg_bits(width_code));
    }

    void cpu::r_write(u8 width_code, u8 n, u64 value) {
        const u64 mask = low_mask(reg_bits(width_code));
        reg_full_write(n, (reg_full(n) & ~mask) | (value & mask));
    }

    // ---------------------------------------------------------------- arguments

    u64 cpu::arg_value(u8 i) const {
        const argument &arg = istate.args.at(i);

        u32 bits = 0;
        switch (arg.type) {
            case argument_type::reg: return r_read(arg.regwidth, arg.reg);
            case argument_type::imm8: bits = 8; break;
            case argument_type::imm16: bits = 16; break;
            case argument_type::imm32: bits = 32; break;
            case argument_type::imm64: bits = 64; break;
        }

        const u64 value = arg.imm_signed ? sign_extend(arg.imm, bits) : (arg.imm & low_mask(bits));
        return value & word_mask();
    }

    u32 cpu::arg_bits(u8 i) const {
        const argument &arg = istate.args.at(i);
        return arg.type == argument_type::reg ? reg_bits(arg.regwidth) : word_bits();
    }

    cpu::register_ cpu::arg_reg(u8 i) const {
        const argument &arg = istate.args.at(i);
        if (arg.type != argument_type::reg) {
            raise_fault(exception_id::argument_ex);
        }
        return {reg_bits(arg.regwidth), arg.reg};
    }

    void cpu::arg_write(u8 i, u64 value) {
        (void)arg_reg(i); // validates
        const argument &arg = istate.args.at(i);
        r_write(arg.regwidth, arg.reg, value);
    }

    // ---------------------------------------------------------------- memory

    u64 cpu::translate(u64 address, u8 bytes) const {
        address &= word_mask();
        if (address >= mem.size() || mem.size() - address < bytes) {
            raise_fault(exception_id::bad_memory_access_ex);
        }
        return address;
    }

    u64 cpu::mem_read(u64 address, u8 bytes) const {
        const u64 base = translate(address, bytes);
        u64 value = 0;
        for (u8 i = 0; i < bytes; ++i) {
            value |= static_cast<u64>(mem[base + i]) << (8 * i);
        }
        return value;
    }

    void cpu::mem_write(u64 address, u8 bytes, u64 value) {
        const u64 base = translate(address, bytes);
        for (u8 i = 0; i < bytes; ++i) {
            mem[base + i] = static_cast<u8>(value >> (8 * i));
        }
    }

    u8 cpu::fetch() {
        const u64 address = pc_read();
        const auto value = static_cast<u8>(mem_read(address, 1));
        pc_write(address + 1);
        return value;
    }

    // ---------------------------------------------------------------- ports

    u64 cpu::port_in(u64 port_id, u8 bytes) {
        switch (port_id) {
            case port::memory_controller: {
                if (bytes != 2) {
                    raise_fault(exception_id::invalid_port_access_size_ex);
                }
                // Usable memory in MiB (rounded up so that small memories still report "ready")
                constexpr u64 mib = 1024 * 1024;
                return std::min<u64>((mem.size() + mib - 1) / mib, 0xFFFF);
            }
            case port::timer:
                if (bytes == 4) {
                    return timer.counter & 0xFFFF'FFFF;
                }
                if (bytes == 8) {
                    return timer.counter;
                }
                raise_fault(exception_id::invalid_port_access_size_ex);
            case port::serial:
                // Write-only
                raise_fault(exception_id::invalid_port_access_size_ex);
            default:
                spdlog::warn("Read from unconnected port 0x{:X} at PC=0x{:X}", port_id, istate.instr_pc);
                return 0;
        }
    }

    void cpu::port_out(u64 port_id, u8 bytes, u64 value) {
        switch (port_id) {
            case port::memory_controller:
                if (bytes != 1) {
                    raise_fault(exception_id::invalid_port_access_size_ex);
                }
                // DRAM initialization is a no-op on a virtual CPU
                return;
            case port::timer:
                if (bytes != 1) {
                    raise_fault(exception_id::invalid_port_access_size_ex);
                }
                timer.interval_log2 = static_cast<u8>(std::min<u64>(value & 0xFF, 63));
                timer.counter = timer.interval_log2 == 0 ? 0 : (u64{1} << timer.interval_log2);
                return;
            case port::serial:
                if (bytes != 1) {
                    raise_fault(exception_id::invalid_port_access_size_ex);
                }
                std::fputc(static_cast<int>(value & 0xFF), serial_out);
                std::fflush(serial_out);
                return;
            default:
                spdlog::warn("Write to unconnected port 0x{:X} at PC=0x{:X}", port_id, istate.instr_pc);
                return;
        }
    }

    void cpu::tick_timer() {
        if (timer.interval_log2 == 0) {
            return;
        }
        if (--timer.counter != 0) {
            return;
        }
        timer.counter = u64{1} << timer.interval_log2;

        const bool in_exception = (hwreg.exception & exc_bit::exstate) == 0;
        if (flag_set(flag::ib) && !in_exception) {
            hwreg.intid = static_cast<u8>(port::timer);
            exception(exception_id::interrupt_ex);
        }
    }

    // ---------------------------------------------------------------- exceptions

    void cpu::save_regs() noexcept {
        hwreg.spc = pc;
        if (is_64()) {
            hwreg.ssp.as_64 = iregs.as_64[sp_idx];
        } else {
            hwreg.ssp.as_32 = iregs.as_32[sp_idx];
        }
    }

    void cpu::restore_regs() noexcept {
        pc = hwreg.spc;
        if (is_64()) {
            iregs.as_64[sp_idx] = hwreg.ssp.as_64;
        } else {
            iregs.as_32[sp_idx] = hwreg.ssp.as_32;
        }
    }

    u64 cpu::exc_vector(exception_id id) {
        const u64 base = ssr::exc_vector + static_cast<u64>(id) * ssr::exc_vector_stride;
        return mem_read(base, is_64() ? 8 : 4);
    }

    void cpu::exception(exception_id id) {
        const bool in_exception = (hwreg.exception & exc_bit::exstate) == 0;
        if (in_exception) {
            // Experimental (see SPEC.md): nested exceptions are ignored, too many cause a reset
            if (++istate.nested_exceptions > max_nested_exceptions) {
                spdlog::error("More than {} nested exceptions (last: {}), resetting", max_nested_exceptions, exception_name(id));
                reset();
            } else {
                spdlog::warn("Ignoring nested exception {} at PC=0x{:X}", exception_name(id), istate.instr_pc);
            }
            return;
        }

        spdlog::debug("Exception {} at PC=0x{:X}", exception_name(id), istate.instr_pc);

        save_regs();
        // ID in bits 7..4, pre-exception PLB in bit 3, EXSTATE (bit 2) cleared = in exception
        hwreg.exception = static_cast<u8>((static_cast<u8>(id) << exc_bit::id_shift) | (plb() ? exc_bit::plb : 0));
        set_flag(flag::plb, plb_state::privileged);
        pc_write(exc_vector(id));
    }

    void cpu::exreturn() noexcept {
        set_flag(flag::plb, (hwreg.exception & exc_bit::plb) != 0);
        restore_regs();
        hwreg.exception |= exc_bit::exstate;
        istate.nested_exceptions = 0;
    }

    // ---------------------------------------------------------------- execution

    void cpu::decode_select(u8 opcode) {
        const u8 sel_n = (opcode >> 1) & 0b1;
        const bool is_immediate = (opcode & 0b1) != 0;

        argument arg{};
        if (!is_immediate) {
            const u8 regsel = fetch();
            arg.type = argument_type::reg;
            arg.regwidth = (regsel >> 6) & 0b11;
            // 64-bit: bit 5 unused, 5-bit selector; 32-bit: 6-bit selector
            arg.reg = regsel & (is_64() ? 0x1F : 0x3F);
        } else {
            const u8 immwidth = fetch();
            arg.imm_signed = ((immwidth >> 7) & 0b1) != 0;

            const u8 bytes = immwidth & 0x7F;
            switch (bytes) {
                case 1: arg.type = argument_type::imm8; break;
                case 2: arg.type = argument_type::imm16; break;
                case 4: arg.type = argument_type::imm32; break;
                case 8: arg.type = argument_type::imm64; break;
                default: raise_fault(exception_id::argument_ex);
            }
            for (u8 i = 0; i < bytes; ++i) {
                arg.imm |= static_cast<u64>(fetch()) << (8 * i);
            }
        }

        arg.sel_pc = istate.instr_pc;
        arg.sel_end = pc_read();
        istate.args[sel_n] = arg;
    }

    bool cpu::step() {
        if (halted) {
            return false;
        }

        istate.instr_pc = pc_read();
        try {
            const u8 opcode = fetch();
            if ((opcode & special_mask) == special_mask) {
                decode_select(opcode);
            } else {
                const instruction_info &info = instruction_lookup(opcode);
                if (info.handler == nullptr) {
                    raise_fault(exception_id::invalid_opcode_ex);
                }
                if ((info.flags & instruction_flags::privileged) && plb() == plb_state::unprivileged) {
                    raise_fault(exception_id::insufficient_privileges_ex);
                }
                if ((info.flags & instruction_flags::only_64) && !is_64()) {
                    raise_fault(exception_id::word_size_ex);
                }
                spdlog::trace("0x{:08X}: {}", istate.instr_pc, info.mnemonic);
                info.handler(*this);
            }
        } catch (const fault &f) {
            exception(f.id);
        }

        ++cycles;
        tick_timer();
        return !halted;
    }

    void cpu::fde_cycle(u64 n) {
        if (n == 0) {
            n = std::numeric_limits<u64>::max();
        }
        while (n-- && step()) {
        }
    }

    void cpu::dump_state() const {
        spdlog::info("PC=0x{:X} WDSZ={} FLAGS=0b{:08b} EXCEPTION=0b{:08b} INTID=0x{:02X} cycles={}",
                     pc_read(), word_bits(), hwreg.flags, hwreg.exception, hwreg.intid, cycles);
        const u8 count = is_64() ? 32 : 64;
        for (u8 n = 1; n < count; ++n) {
            if (const u64 v = reg_full(n); v != 0) {
                spdlog::info("  R{:<2} = 0x{:X}", n, v);
            }
        }
    }
}
