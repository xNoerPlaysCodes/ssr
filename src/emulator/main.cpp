#include "CLI/CLI.hpp"
#include "nutils/types.hpp"
#include "ssr/hardware/cpu.hpp"
#include "ssr/ssr.hpp"
#include <cstring>
#include <filesystem>
#include <fstream>
#include <spdlog/spdlog.h>
#include <CLI/CLI.hpp>

template<typename Dst, typename Src>
Dst transmute(const Src &src) noexcept {
    return reinterpret_cast<Dst>(src);
}

template<typename Dst, typename Src>
Dst as(const Src &src) noexcept {
    return static_cast<Dst>(src);
}

int main(i32 argc, char *argv[]) {
    spdlog::set_level(spdlog::level::trace);
    spdlog::set_pattern("[%H:%M:%S] [%^%l%$] %v");
    std::filesystem::path program_path;

    CLI::App app("SSR reference emulator", "ssremu");
    app.add_option("program", "Program Path")->required()->check(CLI::ExistingFile);

    CLI11_PARSE(app, argc, argv);

    program_path = app.get_option("program")->as<std::string>();

    spdlog::info("Loading program from {}", program_path.string());

    std::ifstream f(program_path, std::ios::binary);
    if (!f.is_open()) {
        spdlog::error("File couldn't be opened");
        return -1;
    }
    std::vector<u8> data;
    f.seekg(0, std::ios::end);
    data.resize(static_cast<u64>(f.tellg()));
    f.seekg(0, std::ios::beg);
    f.read((char*) data.data(), data.size());
    f.close();

    ssr::hw::cpu cpu { new u8[65536], 65536 };
    std::memcpy(cpu.memory + ssr::reset_vector, data.data(), std::min(data.size(), static_cast<size_t>(cpu.memory_sz)));

    cpu.run();
}
