#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

// Hardware / system instructions and port I/O.
// Privilege and word-size requirements are enforced by the dispatcher (see list.h).
//   outN   port[arg0] := arg1
//   inN    arg1 := port[arg0]

namespace ssr {
    namespace {
        using hw::exception_id;
        using hw::raise_fault;
        using flag = hw::cpu::flag;

        void port_out(hw::cpu &cpu, u8 bytes) {
            cpu.port_out(cpu.arg_value(0), bytes, cpu.arg_value(1) & low_mask(bytes * 8u));
        }

        void port_in(hw::cpu &cpu, u8 bytes) {
            (void)cpu.arg_reg(1);
            cpu.arg_write(1, cpu.port_in(cpu.arg_value(0), bytes));
        }
    }

    void i_cpu_nop(hw::cpu &) {}

    void i_cpu_reserved1(hw::cpu &) { raise_fault(exception_id::reserved_opcode_ex); }
    void i_cpu_reserved2(hw::cpu &) { raise_fault(exception_id::reserved_opcode_ex); }

    void i_cpu_swwdsz(hw::cpu &cpu) {
        const u64 sp = cpu.reg_full(hw::cpu::sp_idx) & 0xFFFF'FFFF;
        const u64 pc = cpu.pc_read() & 0xFFFF'FFFF;

        cpu.iregs = {};
        cpu.fregs = {};
        cpu.hwreg.flags = 0;
        cpu.hwreg.ssp.as_64 &= 0xFFFF'FFFF;
        cpu.hwreg.spc.as_64 &= 0xFFFF'FFFF;

        cpu.istate.wdsz = cpu.is_64() ? hw::cpu::word_size::_32 : hw::cpu::word_size::_64;

        cpu.pc.as_64 = pc;
        cpu.reg_full_write(hw::cpu::sp_idx, sp);
    }

    void i_cpu_swpl(hw::cpu &cpu) {
        // Unprivileged code cannot elevate itself: it traps into the kernel's
        // InsufficientPrivilegesEx handler, which acts as the syscall gate.
        if (cpu.plb() == hw::cpu::plb_state::unprivileged) {
            raise_fault(exception_id::insufficient_privileges_ex);
        }
    }

    void i_cpu_swupl(hw::cpu &cpu) {
        cpu.set_flag(flag::plb, hw::cpu::plb_state::unprivileged);
    }

    void i_cpu_svrg(hw::cpu &cpu) { cpu.save_regs(); }

    void i_cpu_sis(hw::cpu &cpu) { cpu.set_flag(flag::ib, cpu.arg_value(0) != 0); }

    void i_cpu_out8(hw::cpu &cpu) { port_out(cpu, 1); }
    void i_cpu_out16(hw::cpu &cpu) { port_out(cpu, 2); }
    void i_cpu_out32(hw::cpu &cpu) { port_out(cpu, 4); }
    void i_cpu_out64(hw::cpu &cpu) { port_out(cpu, 8); }

    void i_cpu_in8(hw::cpu &cpu) { port_in(cpu, 1); }
    void i_cpu_in16(hw::cpu &cpu) { port_in(cpu, 2); }
    void i_cpu_in32(hw::cpu &cpu) { port_in(cpu, 4); }
    void i_cpu_in64(hw::cpu &cpu) { port_in(cpu, 8); }
}
