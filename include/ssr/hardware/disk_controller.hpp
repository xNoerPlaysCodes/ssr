#pragma once

#include "nutils/types.hpp"
#include <queue>
#include <span>

namespace ssr::hw {
    struct disk_controller {
        std::span<u8> data = {};
        std::queue<u32> rd_fifo = {};

        u32 rd_addr = {};
        u32 rd_words = {};
        
        bool first_call_to_dpr = true;
        bool ready_read = false;

        void init(std::span<u8> disk_data) noexcept;

        u32 read() noexcept;
        void disk_prep_read(u32 data) noexcept;
        u8 query_readiness() noexcept;

        void tick() noexcept;
    };
}
