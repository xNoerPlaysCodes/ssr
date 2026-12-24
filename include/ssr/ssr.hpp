#pragma once

#include <nutils/types.hpp>
#include <bit>
#include <optional>

namespace ssr {
    constexpr u32 exc_vector = 0;
    constexpr u32 eid_syscall_base = 512;
    constexpr u32 eid_int_base = 16;
    constexpr u32 reset_vector = 0x1000;
    constexpr u32 cr0_reset = 0x0;
    constexpr u32 exci_reset = 0x0;
    
    constexpr u32 se_8_16(u8 n) noexcept {
        return std::bit_cast<u16>(static_cast<i16>(std::bit_cast<i8>(n)));
    }

    constexpr u32 se_16_32(u16 n) noexcept {
        return std::bit_cast<u32>(static_cast<i32>(std::bit_cast<i16>(n)));
    }

    constexpr u64 se_32_64(u32 n) noexcept {
        return std::bit_cast<u64>(static_cast<i64>(std::bit_cast<i32>(n)));
    }
}
