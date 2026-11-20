#pragma once

namespace ssr {
    namespace hw {
        struct cpu;
    }

    using i_cpu_handler = void(*)(hw::cpu *) noexcept;

#define CATI(x, y) x##y
#define CAT(x, y) CATI(x, y)
#define X(a) void CAT(i_cpu_, a) (hw::cpu *cpu) noexcept {}
#include <ssr/hardware/instruction/list.h>
#undef X
#undef CAT
#undef CATI
}
