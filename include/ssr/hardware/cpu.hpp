#pragma once

#include "nutils/types.hpp"
#include "spdlog/spdlog.h"
#include "ssr/hardware/instruction/instruction.hpp"
namespace ssr::hw {
    struct cpu {
        u8 *memory = nullptr;
        u32 memory_sz = {};
        u32 iregs[16] = {};
        u32 pc = {};
        u32 exci = {};
        u32 ssp = {};
        u32 spc = {};
        u32 cr0 = {};
        u32 hi = {};
        u32 lo = {};
        u32 lr = {};
        u32 ksp = {};
        struct {
            u8 ib : 1;
            u8 cleb : 1;
            u8 cgeb : 1;
            u8 clsb : 1;
            u8 cgrb : 1;
            u8 cneb : 1;
            u8 ceb : 1;
            u8 plb : 1;

            constexpr u8 as_u8() const noexcept {
                return (ib << 7) | (cleb << 6) | (cgeb << 5)
                    | (clsb << 4) | (cgrb << 3) | (cneb << 2)
                    | (ceb << 1) | plb;
            }
        } flags;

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

        constexpr u32 r_read(u8 idx) noexcept {
            iregs[0] = 0;
            return iregs[idx];
        }

        constexpr void r_write(u8 idx, u32 value) noexcept {
            iregs[idx] = value;
            iregs[0] = 0;
        }

        constexpr void call(u32 addr) noexcept {
            iregs[15] = pc;
            pc = addr;
        }

        constexpr void saveregs() noexcept {
            spc = pc;
            ssp = r_read(15);
        }

        i_cpu_handler decode_extra(const instruction &ins) noexcept;
        i_cpu_handler decode_extra2(const instruction &ins) noexcept;

        u16 fetch() noexcept;
        void fde_cycle() noexcept;

        u32 m_read32(u32 addr) noexcept;
        u16 m_read16(u32 addr) noexcept;
        u8 m_read8(u32 addr) noexcept;
        
        void m_write32(u32 addr, u32 value) noexcept;
        void m_write16(u32 addr, u16 value) noexcept;
        void m_write8(u32 addr, u8 value) noexcept;
        
        u32 p_read32(u32 port) noexcept;
        u16 p_read16(u32 port) noexcept;
        u8 p_read8(u32 port) noexcept;
        
        void p_write32(u32 port, u32 value) noexcept;
        void p_write16(u32 port, u16 value) noexcept;
        void p_write8(u32 port, u8 value) noexcept;

        bool valid_cr0(u32 val) noexcept;
        bool ensure_privileged() noexcept;

        u32 cpuid(u32 arg) noexcept;

        cpu(u8 *mem, u32 mem_sz) noexcept;
    };
}
