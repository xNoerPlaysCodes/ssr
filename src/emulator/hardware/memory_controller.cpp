#include <ssr/hardware/memory_controller.hpp>

namespace ssr::hw {
    void memory_controller::write8(u8 value) noexcept {
        if (value != 0) {
            return;
        }

        if (ram_size == 0) {
            ram_size = init_ram_sz;
        }
    }

    u32 memory_controller::read32() noexcept {
        return ram_size;
    }

    void memory_controller::init(u32 ram_size) noexcept {
        init_ram_sz = ram_size;
    }
}
