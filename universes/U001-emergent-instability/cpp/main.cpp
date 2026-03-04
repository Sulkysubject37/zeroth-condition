#include "gray_scott.hpp"
#include <iostream>
#include <fstream>
#include <nlohmann/json.hpp>

using json = nlohmann::json;

int main(int argc, char* argv[]) {
    if (argc != 2) {
        std::cerr << "Usage: " << argv[0] << " <parameters.json>" << std::endl;
        return 1;
    }

    std::ifstream f(argv[1]);
    if (!f) {
        std::cerr << "Error: Cannot open " << argv[1] << std::endl;
        return 1;
    }

    try {
        json data = json::parse(f);

        GrayScott::Parameters params;
        params.grid_size = data.at("grid_size").get<int>();
        params.dt = data.at("dt").get<double>();
        params.steps = data.at("steps").get<int>();
        params.Du = data.at("Du").get<double>();
        params.Dv = data.at("Dv").get<double>();
        params.F_path = data.at("F_path").get<std::vector<double>>();
        params.k_path = data.at("k_path").get<std::vector<double>>();
        params.video_frames = data.at("video_frames").get<int>();

        GrayScott simulation(params);
        simulation.run();

    } catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << std::endl;
        return 1;
    }

    return 0;
}
