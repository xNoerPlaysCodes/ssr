#include "ssr/hardware/disk_controller.hpp"
#include <ssr/hardware/memory_controller.hpp>
#include <ssr/assert.hpp>

namespace ssr::hw {
    void disk_controller::init(std::span<u8> data) noexcept {
        this->data = data;
    }

    u8 disk_controller::query_readiness() noexcept {
        return rd_fifo.size() == rd_words && rd_fifo.size() != 0;
    }

    void disk_controller::disk_prep_read(u32 data) noexcept {
        if (first_call_to_dpr) {
            first_call_to_dpr = false;
            rd_addr = data;
        } else {
            rd_words = data;
            first_call_to_dpr = true;
            ready_read = true;
        }
    }

    u32 disk_controller::read() noexcept {
        while (!query_readiness()) {
            tick();
        }

        u32 word = rd_fifo.front();
        rd_fifo.pop();
        if (rd_fifo.size() == 0) {
            ready_read = false;
            rd_words = {};
            rd_addr = {};
        }
        return word;
    }

    void disk_controller::tick() noexcept {
        SSR_Assert(ready_read);

        u32 word = data[rd_addr] | (data[rd_addr + 1] << 8)
                | (data[rd_addr + 2] << 16) | (data[rd_addr + 3] << 24);
        rd_fifo.push(word);
    }
}
