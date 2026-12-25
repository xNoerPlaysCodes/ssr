#pragma once

#include "nutils/types.hpp"

namespace ssr::hw {
    struct timer {
        u32 value = 0;
        u8 fire_every_pot = 0;
        
        [[nodiscard]] bool fire_irq() noexcept;
        void write8(u8 pot) noexcept;
    };
}
