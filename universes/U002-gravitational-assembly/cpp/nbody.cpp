#include "nbody.hpp"
#include "barnes_hut.hpp"
#include "collision.hpp"
#include <fstream>
#include <cmath>
#include <iostream>
#include <thread>
#include <vector>

void init_universe(std::vector<Body>& bodies, const SimulationParams& params, bool universe_B) {
    bodies.clear();
    bodies.reserve(params.num_bodies);
    
    int num_major = 8;
    for (int i = 0; i < num_major; ++i) {
        double r = 0.6;
        double angle = i * 2.0 * M_PI / num_major;
        double x = r * std::cos(angle);
        double y = r * std::sin(angle);
        double mass = 50.0 * (1.0 + (i % 4)); // Balanced mass
        double vx = 0, vy = 0;
        if (universe_B) {
            // Tangential orbital velocity
            double v_mag = 4.0 * params.velocity_scale;
            vx = -y / r * v_mag;
            vy = x / r * v_mag;
        } else {
            // Random cluster drift
            vx = (i % 5 - 2) * 0.1;
            vy = (i % 7 - 3) * 0.1;
        }
        bodies.push_back({x, y, vx, vy, 0.0, 0.0, mass, true, i});
    }

    int remaining = params.num_bodies - num_major;
    for (int i = 0; i < remaining; ++i) {
        double phi = i * 2.39996;
        double radius = 1.8 * std::sqrt(static_cast<double>(i) / remaining);
        double x = radius * std::cos(phi);
        double y = radius * std::sin(phi);
        double mass = 0.02;
        double vx = 0, vy = 0;
        if (universe_B) {
            double r_eff = std::max(radius, 0.1);
            double v_mag = std::sqrt(params.G * 200.0 / r_eff) * params.velocity_scale;
            vx = -y / r_eff * v_mag + (i % 3 - 1) * 0.01;
            vy = x / r_eff * v_mag + (i % 5 - 2) * 0.01;
        } else {
            vx = (i % 11 - 5) * 0.005;
            vy = (i % 13 - 6) * 0.005;
        }
        bodies.push_back({x, y, vx, vy, 0.0, 0.0, mass, true, num_major + i});
    }
}

bool g_first_call = true;

void reset_simulation_state() {
    g_first_call = true;
}

void simulate_step(std::vector<Body>& bodies, const SimulationParams& params) {
    int n = bodies.size();
    unsigned int num_threads = 2; 

    if (g_first_call) {
        QuadTree qt(-5, -5, 5, 5, n * 4);
        for(int i=0; i<n; ++i) if(bodies[i].active) qt.insert(bodies, i);
        for(int i=0; i<n; ++i) {
            if(!bodies[i].active) continue;
            qt.compute_force(bodies[i], (float)params.G, (float)params.softening, 0.7f);
        }
        g_first_call = false;
    }

    auto kick_drift = [&](int start, int end) {
        for (int i = start; i < end; ++i) {
            if (!bodies[i].active) continue;
            bodies[i].vx += 0.5 * bodies[i].ax * params.dt;
            bodies[i].vy += 0.5 * bodies[i].ay * params.dt;
            bodies[i].x += bodies[i].vx * params.dt;
            bodies[i].y += bodies[i].vy * params.dt;
        }
    };

    std::vector<std::thread> threads;
    int chunk = n / num_threads;
    for (unsigned int i = 0; i < num_threads; ++i) {
        int start = i * chunk;
        int end = (i == num_threads - 1) ? n : (i + 1) * chunk;
        threads.emplace_back(kick_drift, start, end);
    }
    for (auto& t : threads) t.join();
    threads.clear();

    float min_x = 0, max_x = 0, min_y = 0, max_y = 0;
    bool first_b = true;
    for (const auto& b : bodies) {
        if (!b.active) continue;
        if (first_b) { min_x = max_x = (float)b.x; min_y = max_y = (float)b.y; first_b = false; }
        else {
            if (b.x < min_x) min_x = (float)b.x; if (b.x > max_x) max_x = (float)b.x;
            if (b.y < min_y) min_y = (float)b.y; if (b.y > max_y) max_y = (float)b.y;
        }
    }
    float size = std::max(max_x - min_x, max_y - min_y) * 1.1f + 0.1f;
    float cx = (min_x + max_x) / 2.0f;
    float cy = (min_y + max_y) / 2.0f;

    QuadTree qt(cx - size/2, cy - size/2, cx + size/2, cy + size/2, n * 4);
    for (int i=0; i<n; ++i) if (bodies[i].active) qt.insert(bodies, i);

    auto final_kick = [&](int start, int end) {
        for (int i = start; i < end; ++i) {
            if (!bodies[i].active) continue;
            bodies[i].ax = 0.0; bodies[i].ay = 0.0;
            qt.compute_force(bodies[i], (float)params.G, (float)params.softening, 0.7f);
            bodies[i].vx += 0.5 * bodies[i].ax * params.dt;
            bodies[i].vy += 0.5 * bodies[i].ay * params.dt;
        }
    };

    for (unsigned int i = 0; i < num_threads; ++i) {
        int start = i * chunk;
        int end = (i == num_threads - 1) ? n : (i + 1) * chunk;
        threads.emplace_back(final_kick, start, end);
    }
    for (auto& t : threads) t.join();

    handle_collisions(bodies, params.collision_radius);
}

void save_frame(const std::vector<Body>& bodies, const std::string& filename) {
    std::ofstream ofs(filename, std::ios::binary);
    if (!ofs) return;
    for (const auto& b : bodies) {
        if (b.active) {
            float buf[6] = {(float)b.x, (float)b.y, (float)b.vx, (float)b.vy, (float)b.mass, (float)b.id};
            ofs.write(reinterpret_cast<const char*>(buf), sizeof(float) * 6);
        }
    }
}
