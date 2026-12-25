#include "ssr/hardware/serial_controller.hpp"
#include <ssr/hardware/timer.hpp>

namespace ssr::hw {
    void timer::write8(u8 pot) noexcept {
        fire_every_pot = pot;
    }

    bool timer::fire_irq() noexcept {
        if (fire_every_pot == 0) {
            return false;
        }

        if (value % fire_every_pot == 0) {
            return true;
        }

        return false;
    }
}
