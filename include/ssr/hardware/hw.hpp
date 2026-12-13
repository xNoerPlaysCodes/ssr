#pragma once

#include "nutils/types.hpp"
#include <functional>
namespace ssr::hw {
    using pmio_write8_f = std::function<void(u8)>;
    using pmio_write16_f = std::function<void(u16)>;
    using pmio_write32_f = std::function<void(u32)>;

    using pmio_read8_f = std::function<u8()>;
    using pmio_read16_f = std::function<u16()>;
    using pmio_read32_f = std::function<u32()>;
}
