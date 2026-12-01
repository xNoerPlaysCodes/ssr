#pragma once

#include <nutils/types.hpp>
#include <bit>
#include <optional>

namespace ssr {
    using qword = u64;
    using dword = u32;
    using word = u16;
    using byte = u8;

    constexpr u64 exc_vector = 0x0;
    constexpr u64 intid_loc = 0x80;
    constexpr u64 reset_vector = 0x81;
    
    constexpr u32 se_8_16(u8 n) noexcept {
        return std::bit_cast<u16>(static_cast<i16>(std::bit_cast<i8>(n)));
    }

    constexpr u32 se_16_32(u16 n) noexcept {
        return std::bit_cast<u32>(static_cast<i32>(std::bit_cast<i16>(n)));
    }

    constexpr u64 se_32_64(u32 n) noexcept {
        return std::bit_cast<u64>(static_cast<i64>(std::bit_cast<i32>(n)));
    }

    template<typename UintT>
    std::optional<UintT> add_ovf(UintT a, UintT b) {
        UintT res = a + b;
        if (!((res - b == a) && (res - a == b))) {
            return std::nullopt;
        }

        return res;
    }
}
