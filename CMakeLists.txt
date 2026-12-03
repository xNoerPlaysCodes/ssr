cmake_minimum_required(VERSION 3.24)

if(CMAKE_HOST_APPLE AND NOT CMAKE_OSX_ARCHITECTURES)
    set(CMAKE_OSX_ARCHITECTURES arm64 CACHE STRING "")
endif()

project(ssr CXX)

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
    set(CMAKE_BUILD_TYPE Debug CACHE STRING "Build type" FORCE)
endif()

set(BINARY_OUTPUT_DIRECTORY ${CMAKE_SOURCE_DIR}/bin)
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${BINARY_OUTPUT_DIRECTORY})
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY ${BINARY_OUTPUT_DIRECTORY})
set(CMAKE_ARCHIVE_OUTPUT_DIRECTORY ${BINARY_OUTPUT_DIRECTORY})

include(FetchContent)
FetchContent_Declare(
    spdlog
    GIT_REPOSITORY https://github.com/gabime/spdlog.git
    GIT_TAG v1.15.3
    GIT_SHALLOW TRUE
)
FetchContent_Declare(
    cli11
    GIT_REPOSITORY https://github.com/CLIUtils/CLI11.git
    GIT_TAG v2.5.0
    GIT_SHALLOW TRUE
)
FetchContent_MakeAvailable(spdlog cli11)

file(GLOB_RECURSE INSTRUCTION_SOURCES CONFIGURE_DEPENDS
    ${CMAKE_SOURCE_DIR}/src/emulator/hardware/instruction/*.cpp
)

add_executable(ssremu
    src/emulator/main.cpp
    src/emulator/hardware/cpu.cpp
    ${INSTRUCTION_SOURCES}
)
target_include_directories(ssremu PRIVATE include)
target_link_libraries(ssremu PRIVATE spdlog::spdlog CLI11::CLI11)

if(MSVC)
    target_compile_options(ssremu PRIVATE /W4 /permissive-)
else()
    target_compile_options(ssremu PRIVATE -Wall -Wextra -Wpedantic)
endif()

# ---- Tests (assembler + end-to-end emulator programs) ----
enable_testing()
find_package(Python3 COMPONENTS Interpreter)
if(Python3_FOUND)
    add_test(NAME ssr_tests
        COMMAND ${Python3_EXECUTABLE} ${CMAKE_SOURCE_DIR}/tests/run_tests.py --emulator $<TARGET_FILE:ssremu>
    )
endif()
