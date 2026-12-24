#include "ssr/hardware/serial_controller.hpp"
#include <iostream>
#include <ssr/hardware/memory_controller.hpp>

namespace ssr::hw {
    void serial_controller::write8(u8 value) noexcept {
        std::cerr << value << std::flush;
    }
}
