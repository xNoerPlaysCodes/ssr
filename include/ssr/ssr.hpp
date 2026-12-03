#pragma once

#include <nutils/types.hpp>

namespace ssr {
    using qword = u64;
    using dword = u32;
    using word = u16;
    using byte = u8;

    /// @brief Base address of the exception vector table (16 entries, 8 bytes each)
    constexpr u64 exc_vector = 0x0;
    /// @brief Stride between two entries of the exception vector table
    constexpr u64 exc_vector_stride = 8;
    constexpr u64 intid_loc = 0x80;
    /// @brief Address execution starts from after reset
    constexpr u64 reset_vector = 0x81;

    /// @brief Mask with the low `bits` bits set (bits in [0, 64])
    constexpr u64 low_mask(u32 bits) noexcept {
        return bits >= 64 ? ~u64{0} : ((u64{1} << bits) - 1);
    }

    /// @brief Sign-extend the low `bits` bits of `n` to 64 bits (bits in [1, 64])
    constexpr u64 sign_extend(u64 n, u32 bits) noexcept {
        if (bits >= 64) {
            return n;
        }
        const u64 sign = u64{1} << (bits - 1);
        n &= low_mask(bits);
        return (n ^ sign) - sign;
    }

    static_assert(sign_extend(0xFF, 8) == ~u64{0});
    static_assert(sign_extend(0x7F, 8) == 0x7F);
    static_assert(sign_extend(0x8000, 16) == 0xFFFF'FFFF'FFFF'8000);
}
