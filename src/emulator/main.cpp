#include <CLI/CLI.hpp>
#include <nutils/types.hpp>
#include <spdlog/sinks/stdout_color_sinks.h>
#include <spdlog/spdlog.h>
#include <ssr/hardware/cpu.hpp>

#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>

namespace {
    std::vector<u8> read_file(const std::filesystem::path &path) {
        std::ifstream f(path, std::ios::binary);
        if (!f) {
            throw std::runtime_error("couldn't open " + path.string());
        }
        return {std::istreambuf_iterator<char>(f), std::istreambuf_iterator<char>()};
    }
}

int main(int argc, char *argv[]) {
    CLI::App app("SSR reference emulator", "ssremu");

    std::filesystem::path program_path;
    u64 mem_size = 1024 * 1024;
    u64 load_address = ssr::reset_vector;
    u64 max_cycles = 0;
    std::string log_level = "info";
    bool dump_state = false;

    app.add_option("program", program_path, "Program image (raw binary)")->required()->check(CLI::ExistingFile);
    app.add_option("-m,--memory", mem_size, "Memory size in bytes")->capture_default_str();
    app.add_option("-l,--load-address", load_address, "Address the program is loaded at")->capture_default_str();
    app.add_option("-c,--max-cycles", max_cycles, "Stop after N instructions (0 = run until halted)")->capture_default_str();
    app.add_option("--log-level", log_level, "trace, debug, info, warn, error, critical, off")
        ->capture_default_str()
        ->check(CLI::IsMember({"trace", "debug", "info", "warn", "error", "critical", "off"}));
    app.add_flag("-d,--dump-state", dump_state, "Dump CPU state when execution stops");

    CLI11_PARSE(app, argc, argv);

    // Logs go to stderr so that stdout carries only the serial port output
    spdlog::set_default_logger(spdlog::stderr_color_mt("ssremu"));
    spdlog::set_level(spdlog::level::from_str(log_level));
    spdlog::set_pattern("[%H:%M:%S] [%^%l%$] %v");

    try {
        spdlog::info("Loading program from {}", program_path.string());
        const std::vector<u8> program = read_file(program_path);

        ssr::hw::cpu cpu(mem_size);
        if (load_address > cpu.mem.size() || cpu.mem.size() - load_address < program.size()) {
            spdlog::error("Program ({} bytes at 0x{:X}) does not fit in {} bytes of memory", program.size(),
                          load_address, cpu.mem.size());
            return 1;
        }
        std::ranges::copy(program, cpu.mem.begin() + static_cast<std::ptrdiff_t>(load_address));

        cpu.fde_cycle(max_cycles);

        spdlog::info("Stopped after {} instructions{}", cpu.cycles, cpu.halted ? " (halted)" : "");
        if (dump_state) {
            cpu.dump_state();
        }
    } catch (const std::exception &e) {
        spdlog::error("{}", e.what());
        return 1;
    }
    return 0;
}
