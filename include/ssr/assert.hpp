#pragma once

#include <exception>
#include <spdlog/spdlog.h>

#define NAssert_Log(x) spdlog::error("{}", x)
#define NAssert_Terminate std::terminate
#include <nutils/assert.hpp>
#define SSR_Assert NAssert
