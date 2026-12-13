#include <ssr/hardware/memory_controller.hpp>

namespace ssr::hw {
    void memory_controller::write8(u8 value) noexcept {
        if (value != 0) {
            return;
        }

        if (ram_size == 0) {
            ram_size = 16384;
        }
    }

    u32 memory_controller::read32() noexcept {
        return ram_size;
    }
}
