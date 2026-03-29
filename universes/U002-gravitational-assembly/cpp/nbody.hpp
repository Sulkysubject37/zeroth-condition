#ifndef NBODY_HPP
#define NBODY_HPP

#include <vector>
#include <string>

struct Body {
    double x, y;
    double vx, vy;
    double ax, ay;
    double mass;
    bool active;
    int id;
};

struct SimulationParams {
    int num_bodies;
    int time_steps;
    double dt;
    double G;
    double softening;
    double collision_radius;
    int output_interval;
    double velocity_scale;
    double mass_variance;
};

void init_universe(std::vector<Body>& bodies, const SimulationParams& params, bool universe_B);
void simulate_step(std::vector<Body>& bodies, const SimulationParams& params);
void save_frame(const std::vector<Body>& bodies, const std::string& filename);
void reset_simulation_state();

#endif
