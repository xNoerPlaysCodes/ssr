#pragma once

#include "nutils/types.hpp"
namespace ssr {
    namespace hw {
        struct cpu;
    }

    struct instruction;

    using i_cpu_handler = void(*)(const instruction &ins) noexcept;
    
    struct instruction {
        i_cpu_handler handler = nullptr;
        hw::cpu *cpu = nullptr;
        u16 entire = 0;
        u8 it_rt_bit : 1;
        u8 opcode : 3;
        u8 rd : 4;
        u8 rb : 4;
        u8 ra : 4;
        u8 i_reg : 4;
        u8 i_imm;
        u16 j_off : 12;
    };

#define CATI(x, y) x##y
#define CAT(x, y) CATI(x, y)
#define X(a) void CAT(i_cpu_, a) (const instruction &ins) noexcept;
#include <ssr/hardware/instruction/list.h>
#undef X
#undef CAT
#undef CATI
}
