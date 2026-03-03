cmake_minimum_required(VERSION 3.10)
project(ZerothCondition VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# External dependencies
include(FetchContent)
FetchContent_Declare(
  json
  URL https://github.com/nlohmann/json/releases/download/v3.11.2/json.tar.xz
)
FetchContent_MakeAvailable(json)

# Shared utilities
# add_subdirectory(core)

# Universes
add_subdirectory(universes/U001-emergent-instability)
