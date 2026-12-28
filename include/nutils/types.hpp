#pragma once

#include <cstdint>

#define NUTILS_WEAK_TYPES
#ifndef NUTILS_WEAK_TYPES
#include <cstddef>
#include <concepts>
#include <type_traits>
template<typename T>
requires std::is_integral_v<T>
struct integer {
public:
    T value;
 
public:
    template<size_t Width>
    constexpr auto as() const noexcept {
        static_assert(Width == 8 || Width == 16 || Width == 32 || Width == 64);

        using U = std::conditional_t<Width == 8,  uint8_t,
                  std::conditional_t<Width == 16, uint16_t,
                  std::conditional_t<Width == 32, uint32_t, uint64_t>>>;

        using R = std::conditional_t<std::is_unsigned_v<T>,
                                     std::make_signed_t<U>, U>;

        return static_cast<R>(value);
    }

    constexpr auto& ref() noexcept {
        return value;
    }

    template<size_t Width>
    using uint_of = std::conditional_t<Width == 8,  uint8_t,
                    std::conditional_t<Width == 16, uint16_t,
                    std::conditional_t<Width == 32, uint32_t,
                    std::conditional_t<Width == 64, uint64_t, void>>>>;

    template<size_t Width>
    constexpr auto as_u() const noexcept {
        return static_cast<uint_of<Width>>(value);
    }

    template<size_t Width>
    constexpr auto as_s() const noexcept {
        return static_cast<std::make_signed_t<uint_of<Width>>>(value);
    }

    explicit constexpr integer(T _) noexcept
        : value(_)
    {}

    constexpr integer() noexcept = default;
};

template<typename T>
constexpr bool operator==(integer<T> lhs, T rhs) {
    return lhs.value == rhs;
}

template<typename T>
constexpr bool operator==(T lhs, integer<T> rhs) {
    return rhs.value == lhs;
}

template<typename T>
constexpr bool operator<=>(integer<T> lhs, T rhs) {
    return lhs.value <=> rhs;
}

template<typename T>
constexpr bool operator<=>(T lhs, integer<T> rhs) {
    return rhs.value <=> lhs;
}

using i8 = integer<int8_t>;
using i16 = integer<int16_t>;
using i32 = integer<int32_t>;
using i64 = integer<int64_t>;

using u8 = integer<uint8_t>;
using u16 = integer<uint16_t>;
using u32 = integer<uint32_t>;
using u64 = integer<uint64_t>;

using i8w = int8_t;
using i16w = int16_t;
using i32w = int32_t;
using i64w = int64_t;

using u8w = uint8_t;
using u16w = uint16_t;
using u32w = uint32_t;
using u64w = uint64_t;

#else // Weak Types

using i8 = int8_t;
using i16 = int16_t;
using i32 = int32_t;
using i64 = int64_t;

using u8 = uint8_t;
using u16 = uint16_t;
using u32 = uint32_t;
using u64 = uint64_t;

#endif

using f32 = float;
static_assert(sizeof(float) == 4);

using f64 = double;
static_assert(sizeof(double) == 8);
