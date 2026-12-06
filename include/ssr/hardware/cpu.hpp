#pragma once

#include "spdlog/spdlog.h"
#include "ssr/ssr.hpp"
#include <array>
#include <nutils/types.hpp>
#include <type_traits>
#include <utility>
#include <vector>

namespace ssr::hw {
    struct cpu {
        static constexpr u8 sp_idx = 31;
        static constexpr u8 lr_idx = 30;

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

        struct register_ {
            u8 width;
            u8 n;
        };

        struct argument {
            union {
                u64 imm64;
                u32 imm32;
                u16 imm16;
                u8 imm8;

                u8 reg;
            };
            cpu *cpu = nullptr;
            u8 regwidth;
            bool imm_repr;
            argument_type type;

            template<typename T>
            [[nodiscard]] T value() noexcept {
                static_assert(std::is_same_v<u32, T> || std::is_same_v<u64, T>, "T must be u32 or u64");

                if (type == argument_type::reg) {
                    auto register_ = reg_();
                    return cpu->r_read(register_.width, register_.n);
                }

                if (imm_repr == 0) {
                    switch (type) {
                        case argument_type::reg:
                            std::unreachable();
                        case argument_type::imm8:
                            return imm8;
                        case argument_type::imm16:
                            return imm16;
                        case argument_type::imm32:
                            return imm32;
                        case argument_type::imm64:
                            return imm64;
                    }
                } else {
                    switch (type) {
                        case argument_type::reg:
                            std::unreachable();
                        case argument_type::imm8:
                            if constexpr (std::is_same_v<T, u32>) {
                                return se_16_32(se_8_16(imm8));
                            } else {
                                return se_32_64(se_16_32(se_8_16(imm8)));
                            }
                        case argument_type::imm16:
                            if constexpr (std::is_same_v<T, u32>) {
                                return se_16_32(imm16);
                            } else {
                                return se_32_64(se_16_32(imm16));
                            }
                        case argument_type::imm32:
                            if constexpr (std::is_same_v<T, u32>) {
                                return imm32;
                            } else {
                                return se_32_64(imm8);
                            }
                        case argument_type::imm64:
                            return imm64;
                    }
                }
            }

            [[nodiscard]] register_ reg_() const noexcept {
                return {
                    static_cast<u8>(reg >> 6), 
                    static_cast<u8>(reg & 0b111111)
                };
            }

            bool is_imm() const noexcept {
                switch (type) {
                    case argument_type::reg:
                        return false;
                    default:
                        return true;
                }
            }

            std::optional<bool> imm_signed() const noexcept {
                if (!is_imm()) {
                    return std::nullopt;
                }
                return this->imm_repr; // 0, 1 : false, true
            }
        };
        
        struct plb_state {
            static constexpr bool privileged = 0;
            static constexpr bool unprivileged = 1;
        };

        struct imm_repr_bit {
            static constexpr bool unsigned_ = 0;
            static constexpr bool signed_ = 1;
        };

        enum class exception_id : u8 {
            argument_ex = 0x0,
            invalid_opcode_ex,
            reserved_opcode_ex,
            insufficient_privileges_ex,
            interrupt_ex,
            bad_memory_access_ex,
            unmapped_page_ex,
            arithmetic_ex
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

        /// @brief Restore Registers (SPC -> PC, SSP -> SP)
        void restore_regs() noexcept;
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
            u8 exception = 0b0000'0'1'00;

            /// @brief Hardware Register: FLAGS
            u8 flags = {};

            /// @brief Hardware Register: INTID
            u8 intid = {};
        } hwreg;

        /// @note Initialized in constructor
        qw_dw_reg pc;

        /// @brief Internal State
        struct {
            /// @brief Arguments selected by sel.N
            argument args[2] = {};

            /// @brief Word Size
            word_size wdsz;
        } istate;
        
        std::vector<u8> mem;

        [[nodiscard]] u64 exc_vector(exception_id id) noexcept;

        /// @brief Get PLB state
        [[nodiscard]] bool plb() const noexcept;

        /// @brief Throw an exception
        void exception(exception_id id) noexcept;

        /// @brief Return from exception
        void exreturn() noexcept;

        /// @brief Fetch-Decode-Execute cycle
        /// @param n number of times (0 = indefinitely)
        void fde_cycle(u64 n = 0) noexcept;

        /// @brief PC Write
        /// @param address is masked lower 32 bits if in 32-bit
        void pc_write(u64 address) noexcept;

        /// @brief PC Read
        [[nodiscard]] u64 pc_read() noexcept;

        /// @brief Register Read
        u64 r_read(u8 width, u8 n) noexcept;
        
        /// @brief Register Write
        void r_write(u8 width, u8 n, u64 value) noexcept;

        cpu(size_t mem_size) noexcept;
        ~cpu() = default;
    };
}
