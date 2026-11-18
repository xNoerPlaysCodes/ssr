#pragma once

#define NAssert_Log(x) spdlog::error("{}", x)
#define NAssert_Terminate std::terminate
#include <exception>
#include <nutils/assert.hpp>
#define SSR_Assert NAssert
