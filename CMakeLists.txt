set(CMAKE_OSX_ARCHITECTURES arm64)
set(CMAKE_OSX_SYSROOT macosx)
cmake_minimum_required(VERSION 3.30)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
set(PROJECT_NAME ssr)
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED TRUE)
set(BINARY_OUTPUT_DIRECTORY ${CMAKE_SOURCE_DIR}/bin)
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${BINARY_OUTPUT_DIRECTORY})
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY ${BINARY_OUTPUT_DIRECTORY})
set(CMAKE_ARCHIVE_OUTPUT_DIRECTORY ${BINARY_OUTPUT_DIRECTORY})
project(${PROJECT_NAME} CXX)
# Set CMake Build Type
set(CMAKE_BUILD_TYPE Debug)
option(SSR_BUILD_EXECUTABLE TRUE)
include(FetchContent)
FetchContent_Declare(
    spdlog
    GIT_REPOSITORY https://github.com/gabime/spdlog.git
    GIT_TAG v1.x
    GIT_SHALLOW TRUE
)
FetchContent_Declare(
    cli11
    GIT_REPOSITORY https://github.com/CLIUtils/CLI11.git
    GIT_TAG main
    GIT_SHALLOW TRUE
)
FetchContent_MakeAvailable(spdlog)
FetchContent_MakeAvailable(cli11)
find_package(fmt CONFIG REQUIRED)

set(COMPILER_FLAGS -Wall -Wextra -Wpedantic 
    -O0
)
set(INCLUDE_DIRS include)

file(GLOB_RECURSE INSTRUCTION_SOURCES CONFIGURE_DEPENDS
    src/emulator/hardware/instruction/*.cpp
)

set(EMULATOR_SOURCES
    src/emulator/hardware/cpu.cpp
    src/emulator/hardware/memory_controller.cpp
    src/emulator/hardware/serial_controller.cpp
    src/emulator/hardware/disk_controller.cpp
    src/emulator/hardware/timer.cpp
    ${INSTRUCTION_SOURCES}
)

if (SSR_BUILD_EXECUTABLE)
    add_executable(${PROJECT_NAME}emu
        src/emulator/main.cpp
        ${EMULATOR_SOURCES}
    )
else()
    add_executable(${PROJECT_NAME}emu
        ${EMULATOR_SOURCES}
    )
endif()
target_include_directories(${PROJECT_NAME}emu PRIVATE
    ${INCLUDE_DIRS}
)
target_link_libraries(${PROJECT_NAME}emu PRIVATE spdlog::spdlog CLI11::CLI11)
target_compile_options(${PROJECT_NAME}emu PRIVATE
    ${COMPILER_FLAGS}
)
