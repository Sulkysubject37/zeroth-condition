#include "nbody.hpp"
#include "barnes_hut.hpp"
#include "collision.hpp"
#include <fstream>
#include <cmath>
#include <iostream>

void init_universe(std::vector<Body>& bodies, const SimulationParams& params, bool universe_B) {
    bodies.clear();
    bodies.reserve(params.num_bodies);
    int grid_size = static_cast<int>(std::ceil(std::sqrt(params.num_bodies)));
    double spacing = 2.0 / grid_size;

    for (int i = 0; i < params.num_bodies; ++i) {
        int r = i / grid_size;
        int c = i % grid_size;
        double x = -1.0 + c * spacing + 0.0001 * (i % 7);
        double y = -1.0 + r * spacing + 0.0001 * (i % 11);
        double mass = 1.0 + (i % 100) / 100.0 * params.mass_variance;

        double vx = 0.0;
        double vy = 0.0;

        if (universe_B) {
            double dist = std::sqrt(x * x + y * y);
            vx = -y / (dist + 0.1) * params.velocity_scale;
            vy = x / (dist + 0.1) * params.velocity_scale;
        } else {
            vx = -x * params.velocity_scale;
            vy = -y * params.velocity_scale;
        }

        bodies.push_back({x, y, vx, vy, 0.0, 0.0, mass, true});
    }
}

void simulate_step(std::vector<Body>& bodies, const SimulationParams& params) {
    // 1. Half-step velocity
    for (auto& b : bodies) {
        if (!b.active) continue;
        b.vx += 0.5 * b.ax * params.dt;
        b.vy += 0.5 * b.ay * params.dt;
    }

    // 2. Full-step position
    for (auto& b : bodies) {
        if (!b.active) continue;
        b.x += b.vx * params.dt;
        b.y += b.vy * params.dt;
    }

    // 3. Recompute acceleration using Barnes-Hut
    double min_x = 0, max_x = 0, min_y = 0, max_y = 0;
    bool first = true;
    for (const auto& b : bodies) {
        if (!b.active) continue;
        if (first) {
            min_x = max_x = b.x;
            min_y = max_y = b.y;
            first = false;
        } else {
            if (b.x < min_x) min_x = b.x;
            if (b.x > max_x) max_x = b.x;
            if (b.y < min_y) min_y = b.y;
            if (b.y > max_y) max_y = b.y;
        }
    }
    double size_x = max_x - min_x;
    double size_y = max_y - min_y;
    double size = std::max(size_x, size_y) * 1.1 + 0.1;
    double cx = (min_x + max_x) / 2.0;
    double cy = (min_y + max_y) / 2.0;

    QuadTree qt(cx - size / 2.0, cy - size / 2.0, cx + size / 2.0, cy + size / 2.0);
    for (const auto& b : bodies) {
        if (b.active) qt.insert(b);
    }
    for (auto& b : bodies) {
        if (!b.active) continue;
        b.ax = 0.0;
        b.ay = 0.0;
        qt.compute_force(b, params.G, params.softening, 0.5);
    }

    // 4. Final velocity
    for (auto& b : bodies) {
        if (!b.active) continue;
        b.vx += 0.5 * b.ax * params.dt;
        b.vy += 0.5 * b.ay * params.dt;
    }

    // 5. Collisions
    handle_collisions(bodies, params.collision_radius);
}

void save_frame(const std::vector<Body>& bodies, const std::string& filename) {
    std::ofstream ofs(filename, std::ios::binary);
    if (!ofs) return;
    for (const auto& b : bodies) {
        if (b.active) {
            ofs.write(reinterpret_cast<const char*>(&b.x), sizeof(double));
            ofs.write(reinterpret_cast<const char*>(&b.y), sizeof(double));
            ofs.write(reinterpret_cast<const char*>(&b.vx), sizeof(double));
            ofs.write(reinterpret_cast<const char*>(&b.vy), sizeof(double));
            ofs.write(reinterpret_cast<const char*>(&b.mass), sizeof(double));
        }
    }
}
