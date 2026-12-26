#include <ssr/ssr.hpp>
#include <ssr/hardware/cpu.hpp>
#include <ssr/hardware/instruction/instruction.hpp>

namespace ssr {
    void i_cpu_int_(const instruction &ins) noexcept {
        ins.cpu->request_exception(eid_int_base + ins.cpu->r_read(ins.ra));
    }

    void i_cpu_mtcr0(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        u32 value = ins.cpu->r_read(ins.ra);
        if (!ins.cpu->valid_cr0(value)) {
            ins.cpu->request_exception(hw::cpu::exception_id::invalid_cr0_value);
            return;
        }
        ins.cpu->cr0.write(value);
    }

    void i_cpu_mtflags(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        u8 value = ins.cpu->r_read(ins.ra);
        ins.cpu->flags.write(value);
    }
    
    void i_cpu_mfflags(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->r_write(ins.ra, ins.cpu->flags.read());
    }

    void i_cpu_mtlr(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->lr = ins.cpu->r_read(ins.ra);
    }
    
    void i_cpu_mflr(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->r_write(ins.ra, ins.cpu->lr);
    }
    
    void i_cpu_mtspc(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->spc = ins.cpu->r_read(ins.ra);
    }
    
    void i_cpu_mfspc(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->r_write(ins.ra, ins.cpu->spc);
    }
    
    void i_cpu_mfcr0(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->r_write(ins.ra, ins.cpu->cr0.read());
    }

    void i_cpu_mfssp(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->r_write(ins.ra, ins.cpu->ssp);
    }

    void i_cpu_mfexci(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->r_write(ins.ra, ins.cpu->exci);
    }
    
    void i_cpu_mfhi(const instruction &ins) noexcept {
        ins.cpu->r_write(ins.ra, ins.cpu->hi);
    }
    
    void i_cpu_mflo(const instruction &ins) noexcept {
        ins.cpu->r_write(ins.ra, ins.cpu->lo);
    }
    
    void i_cpu_mthi(const instruction &ins) noexcept {
        ins.cpu->hi = ins.cpu->r_read(ins.ra);
    }
    
    void i_cpu_mtlo(const instruction &ins) noexcept {
        ins.cpu->lo = ins.cpu->r_read(ins.ra);
    }
    
    void i_cpu_mtksp(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->ksp = ins.cpu->r_read(ins.ra);
    }

    void i_cpu_cpuid(const instruction &ins) noexcept {
        ins.cpu->r_write(ins.ra, ins.cpu->cpuid(ins.cpu->r_read(ins.ra)));
    }

    void i_cpu_ei(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->cr0.ib = 1;
    }
    
    void i_cpu_di(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->cr0.ib = 0;
    }

    void i_cpu_iret(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        ins.cpu->iret();
    }

    void i_cpu_ret(const instruction &ins) noexcept {
        ins.cpu->pc = ins.cpu->lr;
    }

    void i_cpu_halt(const instruction &ins) noexcept {
        if (!ins.cpu->ensure_privileged()) {
            return;
        }

        // TODO: HALT
    }
}
