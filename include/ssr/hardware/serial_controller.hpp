#pragma once

#include "nutils/types.hpp"

namespace ssr::hw {
    struct serial_controller {
        void write8(u8 value) noexcept;
    };
}
