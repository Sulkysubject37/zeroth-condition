cmake_minimum_required(VERSION 3.15)
project(zeroth_condition)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(U001
    universes/U001-emergent-instability/cpp/main.cpp
    universes/U001-emergent-instability/cpp/gray_scott.cpp
)
