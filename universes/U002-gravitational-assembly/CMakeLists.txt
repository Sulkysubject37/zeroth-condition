cmake_minimum_required(VERSION 3.10)
project(U002_Gravitational_Assembly)

set(CMAKE_CXX_STANDARD 17)

include_directories(../../core/include)

add_executable(u002_sim
    cpp/main.cpp
    cpp/nbody.cpp
    cpp/barnes_hut.cpp
    cpp/collision.cpp
)

target_include_directories(u002_sim PRIVATE cpp)
