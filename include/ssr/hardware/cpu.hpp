#pragma once

#include <array>
#include <nutils/types.hpp>
#include <vector>

namespace ssr::hw {
    struct cpu {
        enum class word_size {
            _64,
            _32
        };

        enum class argument_type {
            imm64,
            imm32,
            imm16,
            imm8,
            reg
        };

        struct argument {
            union {
                u64 imm64;
                u32 imm32;
                u16 imm16;
                u8 imm8;

                u8 reg;
            };
            u8 regwidth;
            bool imm_repr;
            argument_type type;
        };
    private:
        /// @brief Fetch and advance PC
        [[nodiscard]] u8 fetch() noexcept;

        /// @brief LE combine 2x8 -> 16
        u16 le_combine(u8 lo, u8 hi) noexcept;
        
        /// @brief LE combine 4x8 -> 32
        u32 le_combine(std::array<u8, 4> n) noexcept;

        /// @brief LE combine 8x8 -> 64
        u64 le_combine(std::array<u8, 8> n) noexcept;

        /// @brief Save Registers (PC -> SPC, SP -> SSP)
        void save_regs() noexcept;
    public:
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
        struct {
            /// @brief Saved Stack Pointer, Saved Program Counter
            qw_dw_reg ssp = {},
                      spc = {};
            /// @brief Hardware Register: EXCEPTION
            u8 exception = {};

            /// @brief Hardware Register: FLAGS
            u8 flags = {};
        } hwreg;

        qw_dw_reg pc = {};

        /// @brief Internal State
        struct {
            /// @brief Arguments selected by sel.N
            argument args[2] = {};

            /// @brief Word Size
            word_size wdsz;
        } istate;

        std::vector<u8> mem;

        /// @brief Fetch-Decode-Execute cycle
        /// @param n number of times (0 = indefinitely)
        void fde_cycle(u64 n = 0) noexcept;

        cpu(size_t mem_size) noexcept;
        ~cpu() = default;
    };
}
