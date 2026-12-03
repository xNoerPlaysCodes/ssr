#pragma once

#include <array>
#include <cstddef>
#include <cstdio>
#include <nutils/types.hpp>
#include <ssr/ssr.hpp>
#include <vector>

namespace ssr::hw {
    enum class exception_id : u8 {
        argument_ex = 0x0,
        invalid_opcode_ex,
        reserved_opcode_ex,
        insufficient_privileges_ex,
        interrupt_ex,
        bad_memory_access_ex,
        unmapped_page_ex,
        arithmetic_ex,
        invalid_port_access_size_ex,
        word_size_ex,
    };

    [[nodiscard]] const char *exception_name(exception_id id) noexcept;

    /// @brief Thrown by instruction handlers / accessors to raise an architectural exception.
    /// Caught by the fetch-decode-execute loop, which then performs exception entry.
    struct fault {
        exception_id id;
    };

    [[noreturn]] inline void raise_fault(exception_id id) {
        throw fault{id};
    }

    struct cpu {
        static constexpr u8 sp_idx = 31;
        static constexpr u8 lr_idx = 30;

        enum class word_size : u8 {
            _64,
            _32
        };

        enum class argument_type : u8 {
            reg,
            imm8,
            imm16,
            imm32,
            imm64
        };

        /// @brief FLAGS bits
        struct flag {
            static constexpr u8 plb = 1 << 0;
            static constexpr u8 cmpeq = 1 << 1;
            static constexpr u8 cmpneq = 1 << 2;
            static constexpr u8 cmpgr = 1 << 3;
            static constexpr u8 cmpls = 1 << 4;
            static constexpr u8 cmpgreq = 1 << 5;
            static constexpr u8 cmplseq = 1 << 6;
            static constexpr u8 ib = 1 << 7;
            static constexpr u8 all_cmp = cmpeq | cmpneq | cmpgr | cmpls | cmpgreq | cmplseq;
        };

        /// @brief EXCEPTION register bits
        struct exc_bit {
            static constexpr u8 exstate = 1 << 2; ///< 1 = not in exception, 0 = in exception
            static constexpr u8 plb = 1 << 3;     ///< PLB state before the exception
            static constexpr u8 id_shift = 4;
        };

        struct plb_state {
            static constexpr bool privileged = false;
            static constexpr bool unprivileged = true;
        };

        /// @brief A decoded register selection
        struct register_ {
            u8 bits; ///< Width of the selected part, in bits
            u8 n;    ///< Register number
        };

        /// @brief An argument selected by sel.N
        struct argument {
            argument_type type = argument_type::reg;
            bool imm_signed = false;
            u8 regwidth = 0; ///< Raw REGSELECT width code
            u8 reg = 0;      ///< Register number
            u64 imm = 0;     ///< Raw immediate bits (not extended)
            u64 sel_pc = 0;  ///< Address of the sel instruction that set this argument
            u64 sel_end = 0; ///< Address right after that sel instruction
        };

        /// @brief A register available as both 64-bit and 32-bit
        union qw_dw_reg {
            u64 as_64;
            u32 as_32;
        };

        /// @brief Integer registers
        union {
            u64 as_64[32];
            u32 as_32[64];
        } iregs = {};

        /// @brief Floating-point registers
        union {
            f64 as_64[32];
            f32 as_32[64];
        } fregs = {};

        /// @brief Hardware Registers
        struct hw_registers {
            /// @brief Saved Stack Pointer, Saved Program Counter
            qw_dw_reg ssp = {}, spc = {};
            /// @brief Hardware Register: EXCEPTION
            u8 exception = exc_bit::exstate;
            /// @brief Hardware Register: FLAGS
            u8 flags = 0;
            /// @brief Hardware Register: INTID
            u8 intid = 0;
        } hwreg;

        qw_dw_reg pc = {};

        /// @brief Internal State
        struct internal_state {
            /// @brief Arguments selected by sel.N
            std::array<argument, 2> args = {};
            /// @brief Word Size
            word_size wdsz = word_size::_64;
            /// @brief Address of the instruction currently executing
            u64 instr_pc = 0;
            /// @brief Number of nested exceptions ignored since the last exception entry
            u8 nested_exceptions = 0;
        } istate;

        /// @brief Emulated timer device (port 0x01)
        struct timer_state {
            u8 interval_log2 = 0; ///< 0 = disabled
            u64 counter = 0;
        } timer;

        std::vector<u8> mem;

        /// @brief Where bytes written to the serial port go
        std::FILE *serial_out = stdout;

        /// @brief Set when the CPU can make no further progress (e.g. idle self-loop)
        bool halted = false;

        /// @brief Number of instructions executed
        u64 cycles = 0;

        explicit cpu(std::size_t mem_size);

        /// @brief Reset all CPU state (memory is preserved)
        void reset() noexcept;

        /// @brief Execute a single instruction; returns false once halted
        bool step();

        /// @brief Fetch-Decode-Execute cycle
        /// @param n maximum number of instructions (0 = until halted)
        void fde_cycle(u64 n = 0);

        // ---- Mode helpers ----
        [[nodiscard]] bool is_64() const noexcept { return istate.wdsz == word_size::_64; }
        [[nodiscard]] u32 word_bits() const noexcept { return is_64() ? 64 : 32; }
        [[nodiscard]] u64 word_mask() const noexcept { return low_mask(word_bits()); }

        /// @brief Get PLB state
        [[nodiscard]] bool plb() const noexcept;
        [[nodiscard]] bool flag_set(u8 mask) const noexcept { return (hwreg.flags & mask) != 0; }
        void set_flag(u8 mask, bool value) noexcept;

        // ---- Exceptions ----
        [[nodiscard]] u64 exc_vector(exception_id id);

        /// @brief Perform exception entry
        void exception(exception_id id);

        /// @brief Return from exception
        void exreturn() noexcept;

        /// @brief Save Registers (PC -> SPC, SP -> SSP)
        void save_regs() noexcept;

        /// @brief Restore Registers (SPC -> PC, SSP -> SP)
        void restore_regs() noexcept;

        // ---- Program counter ----
        /// @param address is masked to the lower 32 bits if in 32-bit mode
        void pc_write(u64 address) noexcept;
        [[nodiscard]] u64 pc_read() const noexcept;

        // ---- Registers ----
        /// @brief Translate a REGSELECT width code into a width in bits (raises ArgumentEx if invalid)
        [[nodiscard]] u8 reg_bits(u8 width_code) const;

        /// @brief Read the selected part of an integer register, zero-extended
        [[nodiscard]] u64 r_read(u8 width_code, u8 n) const;

        /// @brief Write the selected part of an integer register (other bits are preserved)
        void r_write(u8 width_code, u8 n, u64 value);

        /// @brief Full-width access to integer register n
        [[nodiscard]] u64 reg_full(u8 n) const noexcept;
        void reg_full_write(u8 n, u64 value) noexcept;

        // ---- Arguments ----
        /// @brief Value of argument i, extended and masked to the word size
        [[nodiscard]] u64 arg_value(u8 i) const;

        /// @brief Width of argument i in bits (register width, or the word size for immediates)
        [[nodiscard]] u32 arg_bits(u8 i) const;

        /// @brief Register selected by argument i (raises ArgumentEx if it is an immediate)
        [[nodiscard]] register_ arg_reg(u8 i) const;

        /// @brief Write to the register selected by argument i (raises ArgumentEx if it is an immediate)
        void arg_write(u8 i, u64 value);

        // ---- Memory ----
        [[nodiscard]] u64 mem_read(u64 address, u8 bytes) const;
        void mem_write(u64 address, u8 bytes, u64 value);

        // ---- Ports ----
        [[nodiscard]] u64 port_in(u64 port, u8 bytes);
        void port_out(u64 port, u8 bytes, u64 value);

        /// @brief Log the register state
        void dump_state() const;

    private:
        /// @brief Fetch and advance PC
        [[nodiscard]] u8 fetch();

        /// @brief Decode a SPECIAL (sel.N) instruction
        void decode_select(u8 opcode);

        /// @brief Advance the timer by one cycle and fire it if due
        void tick_timer();

        [[nodiscard]] u64 translate(u64 address, u8 bytes) const;
    };
}
