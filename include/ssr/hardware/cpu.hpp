#pragma once

#include "nutils/types.hpp"
#include "spdlog/spdlog.h"
#include "ssr/hardware/disk_controller.hpp"
#include "ssr/hardware/hw.hpp"
#include "ssr/hardware/instruction/instruction.hpp"
#include "ssr/hardware/memory_controller.hpp"
#include "ssr/hardware/serial_controller.hpp"
#include "ssr/hardware/timer.hpp"
#include "ssr/ssr.hpp"
#include <optional>
#include <string>
#include <unordered_map>
namespace ssr::hw {
    struct cpu {
        static constexpr u32 cpuid_cap_div_support = 1 << 0;

        enum class exception_id : u8 {
            illegal_instruction = 0,
            reserved_instruction,
            insufficient_privileges,
            division_error,
            arithmetic_error,
            invalid_pmio_device_access,
            misaligned_memory_access,
            invalid_cr0_value,
            invalid_mib_usage
        };

        bool mib_this_instr = 0;
        u8 *memory = nullptr;
        u32 memory_sz = {};
        u32 iregs[16] = {};
        u32 pc = ssr::reset_vector;
        u32 exci = ssr::exci_reset;
        u32 ssp = {};
        u32 spc = {};
        struct {
            u8 ib : 1 = 0;
            u8 plb : 1 = 0;

            constexpr u32 read() const noexcept {
                return (ib << 1) | plb;
            }

            constexpr void write(u32 value) noexcept {
                ib = (value >> 1) & 1;
                plb = value & 1;
            }
        } cr0;
        u32 hi = {};
        u32 lo = {};
        u32 lr = {};
        u32 ksp = {};
        std::optional<bool> mib_old_ib_state = std::nullopt;
        struct {
            u8 cgrb : 1 = 0;
            u8 clsb : 1 = 0;
            u8 ceb : 1 = 0;

            constexpr u8 read() const noexcept {
                return (clsb << 3) | (cgrb << 2)
                    | (ceb << 1);
            }

            constexpr void write(u8 value) noexcept {
                clsb = (value >> 3) & 1;
                cgrb = (value >> 2) & 1;
                ceb = (value >> 1) & 1;
            }
        } flags;

        hw::memory_controller memory_controller;
        hw::serial_controller serial_controller;
        hw::timer timer;
        hw::disk_controller disk_controller;

        std::unordered_map<u32, pmio_read8_f> pmio_read8_map;
        std::unordered_map<u32, pmio_read16_f> pmio_read16_map;
        std::unordered_map<u32, pmio_read32_f> pmio_read32_map;
        std::unordered_map<u32, pmio_write8_f> pmio_write8_map;
        std::unordered_map<u32, pmio_write16_f> pmio_write16_map;
        std::unordered_map<u32, pmio_write32_f> pmio_write32_map;

        enum class bhv_class : u8 {
            access_width = 1,
            overflow_type,
            comparison_type,
        };

        enum bhv_access_width : u8 {
            _32 = 1,
            _16,
            _8,
        };

        enum bhv_overflow_type : u8 {
            unsigned_ = 1,
            signed_,
        };
 
        struct {
            u8 class_ : 4 = 0;
            u8 bhv : 4 = 0;

            constexpr bool is(bhv_class class_, u8 bhv) const noexcept {
                return this->class_ == static_cast<u8>(class_)
                    && this->bhv == bhv;
            }
        } ins_bhv;
        
        bool sig_stop = false;

        constexpr u32 r_read(u8 idx) noexcept {
            iregs[0] = 0;
            return iregs[idx];
        }

        constexpr void r_write(u8 idx, u32 value) noexcept {
            iregs[idx] = value;
            iregs[0] = 0;
        }

        constexpr void call(u32 addr) noexcept {
            lr = pc;
            pc = addr;
        }

        constexpr void saveregs() noexcept {
            spc = pc;
            ssp = r_read(15);
        }

        void request_exception(u32 id, u16 argument = 0) noexcept;
        void request_exception(exception_id id, u16 argument = 0) noexcept;
        void iret() noexcept;

        [[nodiscard]] std::string regdump() noexcept;

        [[nodiscard]] i_cpu_handler decode_extra(const instruction &ins) noexcept;
        [[nodiscard]] i_cpu_handler decode_extra2(const instruction &ins) noexcept;

        u16 fetch() noexcept;
        [[nodiscard]] instruction decode(u16 op) noexcept;
        void execute(const instruction &ins) noexcept;

        void run(u64 n = 0) noexcept;

        [[nodiscard]] u32 m_read32(u32 addr) noexcept;
        [[nodiscard]] u16 m_read16(u32 addr) noexcept;
        [[nodiscard]] u8 m_read8(u32 addr) noexcept;
        
        void m_write32(u32 addr, u32 value) noexcept;
        void m_write16(u32 addr, u16 value) noexcept;
        void m_write8(u32 addr, u8 value) noexcept;
        
        [[nodiscard]] u32 p_read32(u32 port) noexcept;
        [[nodiscard]] u16 p_read16(u32 port) noexcept;
        [[nodiscard]] u8 p_read8(u32 port) noexcept;
        
        void p_write32(u32 port, u32 value) noexcept;
        void p_write16(u32 port, u16 value) noexcept;
        void p_write8(u32 port, u8 value) noexcept;

        /// @brief Throws exception, do not throw by caller
        void ensure_port_accessable(u32 port, const auto &pmio_map) noexcept {
            if (pmio_map.find(port) == pmio_map.end()) {
                request_exception(exception_id::invalid_pmio_device_access);
            }
        }

        [[nodiscard]] bool valid_cr0(u32 val) noexcept;
        /// @note Does NOT throw an exception, that's the caller's duty
        [[nodiscard]] bool ensure_privileged() noexcept;

        [[nodiscard]] u32 cpuid(u32 arg) noexcept;

        cpu(u8 *mem, u32 mem_sz) noexcept;
    };
}
