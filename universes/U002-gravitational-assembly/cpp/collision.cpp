#include "collision.hpp"
#include <cmath>
#include <unordered_map>
#include <vector>

void handle_collisions(std::vector<Body>& bodies, double collision_radius) {
    if (collision_radius <= 0) return;

    double cell_size = collision_radius * 2.0;
    std::unordered_map<long long, std::vector<int>> grid;

    for (int i = 0; i < (int)bodies.size(); ++i) {
        if (!bodies[i].active) continue;
        long long gx = (long long)std::floor(bodies[i].x / cell_size);
        long long gy = (long long)std::floor(bodies[i].y / cell_size);
        long long key = (gx << 32) | (gy & 0xFFFFFFFFLL);
        grid[key].push_back(i);
    }

    for (int i = 0; i < (int)bodies.size(); ++i) {
        if (!bodies[i].active) continue;

        long long gx = (long long)std::floor(bodies[i].x / cell_size);
        long long gy = (long long)std::floor(bodies[i].y / cell_size);

        for (long long dx = -1; dx <= 1; ++dx) {
            for (long long dy = -1; dy <= 1; ++dy) {
                long long key = ((gx + dx) << 32) | ((gy + dy) & 0xFFFFFFFFLL);
                if (grid.find(key) == grid.end()) continue;

                for (int j : grid[key]) {
                    if (i == j || !bodies[j].active || !bodies[i].active) continue;

                    double dist_x = bodies[i].x - bodies[j].x;
                    double dist_y = bodies[i].y - bodies[j].y;
                    double dist_sq = dist_x * dist_x + dist_y * dist_y;

                    if (dist_sq < collision_radius * collision_radius) {
                        // Merge j into i
                        double total_mass = bodies[i].mass + bodies[j].mass;
                        bodies[i].vx = (bodies[i].vx * bodies[i].mass + bodies[j].vx * bodies[j].mass) / total_mass;
                        bodies[i].vy = (bodies[i].vy * bodies[i].mass + bodies[j].vy * bodies[j].mass) / total_mass;
                        bodies[i].x = (bodies[i].x * bodies[i].mass + bodies[j].x * bodies[j].mass) / total_mass;
                        bodies[i].y = (bodies[i].y * bodies[i].mass + bodies[j].y * bodies[j].mass) / total_mass;
                        bodies[i].mass = total_mass;
                        bodies[j].active = false;
                    }
                }
            }
        }
    }
}
