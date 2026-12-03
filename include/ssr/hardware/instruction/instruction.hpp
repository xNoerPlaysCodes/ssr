#pragma once

#include <nutils/types.hpp>

namespace ssr {
    namespace hw {
        struct cpu;
    }

    using i_cpu_handler = void (*)(hw::cpu &);

    namespace instruction_flags {
        constexpr u8 none = 0;
        constexpr u8 privileged = 1 << 0;
        constexpr u8 only_64 = 1 << 1;
    }

#define SSR_F_NONE ::ssr::instruction_flags::none
#define SSR_F_PRIV ::ssr::instruction_flags::privileged
#define SSR_F_64 ::ssr::instruction_flags::only_64

    struct instruction_info {
        const char *mnemonic = nullptr;
        i_cpu_handler handler = nullptr;
        u8 flags = SSR_F_NONE;
    };

#define X(name, opcode, flags) void i_cpu_##name(hw::cpu &cpu);
#include <ssr/hardware/instruction/list.h>
#undef X

    /// @brief Look up a NORMAL opcode; returns an entry with a null handler for undefined opcodes
    const instruction_info &instruction_lookup(u8 opcode) noexcept;
}
