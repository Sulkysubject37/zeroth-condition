add_executable(U001-emergent-instability
    cpp/main.cpp
    cpp/gray_scott.cpp
)

target_link_libraries(U001-emergent-instability
    PRIVATE
    nlohmann_json::nlohmann_json
)

target_include_directories(U001-emergent-instability
    PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/cpp
)

set_target_properties(U001-emergent-instability PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}"
)
