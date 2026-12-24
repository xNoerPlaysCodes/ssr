#pragma once

#include "nutils/types.hpp"

namespace ssr::hw {
    struct memory_controller {
        u32 init_ram_sz = 0;
        u32 ram_size = 0;

        void init(u32 ram_size) noexcept;

        u32 read32() noexcept;
        void write8(u8 value) noexcept;
    };
}
