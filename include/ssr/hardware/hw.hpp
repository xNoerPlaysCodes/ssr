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

    namespace port {
        constexpr u32 dram_access = 0x0;
        constexpr u32 timer = 0x1;
        constexpr u32 serial_write = 0x2;
        constexpr u32 disk_read = 0x3;
        constexpr u32 disk_write = 0x4;
        constexpr u32 disk_ready = 0x5;
        constexpr u32 emu_sig = 0xFF;
    }

    constexpr u32 hw_irq_base = 16;

    namespace irq {
        constexpr u32 timer = hw_irq_base + 0x0;
    }
}
