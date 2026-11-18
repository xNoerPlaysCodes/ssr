#pragma once

#include <nutils/types.hpp>

namespace ssr::hw {
    struct cpu {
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

        union {
            f64 as_64[32];
            f32 as_32[64];
        } fregs = {};

        qw_dw_reg ssp = {},
                  spc = {};

        u8 exception = {};
        u8 flags = {};
    };
}
