#pragma once

#include "nutils/types.hpp"
namespace ssr::hw {
    struct memory_controller {
        u32 ram_size = 0;

        u32 read32() noexcept;
        void write8(u8 value) noexcept;
    };
}
