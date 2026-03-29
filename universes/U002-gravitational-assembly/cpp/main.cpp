#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <iomanip>
#include <sstream>
#include "nbody.hpp"
#include "../../core/include/nlohmann/json.hpp"

using json = nlohmann::json;

void run_universe(const std::string& name, const SimulationParams& params, bool universe_B) {
    std::vector<Body> bodies;
    init_universe(bodies, params, universe_B);

    for (int t = 0; t <= params.time_steps; ++t) {
        if (t % params.output_interval == 0) {
            std::ostringstream oss;
            oss << "outputs/frames/" << (universe_B ? "uB_" : "uA_") << std::setfill('0') << std::setw(4) << t << ".bin";
            save_frame(bodies, oss.str());
            std::cout << name << " frame " << t << " saved." << std::endl;
        }
        simulate_step(bodies, params);
    }
}

int main() {
    std::ifstream ifs("configs/params.json");
    if (!ifs) {
        std::cerr << "Could not open configs/params.json" << std::endl;
        return 1;
    }
    json j;
    ifs >> j;

    SimulationParams common_params;
    common_params.num_bodies = j["num_bodies"];
    common_params.time_steps = j["time_steps"];
    common_params.dt = j["dt"];
    common_params.G = j["G"];
    common_params.softening = j["softening"];
    common_params.collision_radius = j["collision_radius"];
    common_params.output_interval = j["output_interval"];

    SimulationParams params_A = common_params;
    params_A.velocity_scale = j["universe_A"]["velocity_scale"];
    params_A.mass_variance = j["universe_A"]["mass_variance"];

    SimulationParams params_B = common_params;
    params_B.velocity_scale = j["universe_B"]["velocity_scale"];
    params_B.mass_variance = j["universe_B"]["mass_variance"];

    std::cout << "Starting Universe A simulation..." << std::endl;
    reset_simulation_state();
    run_universe("Universe A", params_A, false);

    std::cout << "Starting Universe B simulation..." << std::endl;
    reset_simulation_state();
    run_universe("Universe B", params_B, true);

    return 0;
}
