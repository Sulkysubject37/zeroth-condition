#include "gray_scott.hpp"
#include <iostream>
#include <fstream>
#include <cmath>
#include <algorithm>
#include <filesystem>

namespace fs = std::filesystem;

GrayScott::GrayScott(const Parameters& params) : params_(params), N(params.grid_size) {
    u_.resize(N * N, 1.0);
    v_.resize(N * N, 0.0);
    next_u_.resize(N * N, 1.0);
    next_v_.resize(N * N, 0.0);
    initialize();
}

void GrayScott::initialize() {
    int center = N / 2;
    int offset = N / 4;
    double sigma = N / 20.0;
    
    // Two symmetric Gaussian perturbations
    auto perturb = [&](int cx, int cy) {
        for (int i = 0; i < N; ++i) {
            for (int j = 0; j < N; ++j) {
                double dx = i - cx;
                double dy = j - cy;
                double val = std::exp(-(dx * dx + dy * dy) / (2 * sigma * sigma));
                if (val > 0.01) {
                    u_[i * N + j] -= 0.5 * val;
                    v_[i * N + j] += 0.25 * val;
                }
            }
        }
    };

    perturb(center - offset, center - offset);
    perturb(center + offset, center + offset);

    // Ensure u, v are clamped to [0, 1]
    for (int i = 0; i < N * N; ++i) {
        u_[i] = std::clamp(u_[i], 0.0, 1.0);
        v_[i] = std::clamp(v_[i], 0.0, 1.0);
    }
}

double GrayScott::laplacian(const std::vector<double>& field, int x, int y) const {
    double l = 0.0;
    
    // Explicit finite difference Laplacian with periodic boundary conditions
    int xm1 = (x - 1 + N) % N;
    int xp1 = (x + 1) % N;
    int ym1 = (y - 1 + N) % N;
    int yp1 = (y + 1) % N;

    l += field[xm1 * N + y];
    l += field[xp1 * N + y];
    l += field[x * N + ym1];
    l += field[x * N + yp1];
    l -= 4.0 * field[x * N + y];

    return l;
}

void GrayScott::step(int current_step) {
    double F_progress = static_cast<double>(current_step) / params_.steps;
    double current_F = params_.F_start + F_progress * (params_.F_end - params_.F_start);
    double k = params_.k;
    double dt = params_.dt;
    double Du = params_.Du;
    double Dv = params_.Dv;

    for (int i = 0; i < N; ++i) {
        for (int j = 0; j < N; ++j) {
            int idx = i * N + j;
            double u = u_[idx];
            double v = v_[idx];
            double uvv = u * v * v;
            double lu = laplacian(u_, i, j);
            double lv = laplacian(v_, i, j);

            next_u_[idx] = u + (Du * lu - uvv + current_F * (1.0 - u)) * dt;
            next_v_[idx] = v + (Dv * lv + uvv - (current_F + k) * v) * dt;
        }
    }

    u_.swap(next_u_);
    v_.swap(next_v_);
}

void GrayScott::save_state(const std::string& filename) const {
    fs::path p(params_.output_dir);
    if (!fs::exists(p)) {
        fs::create_directories(p);
    }
    std::ofstream out(p / filename, std::ios::binary);
    if (!out) {
        throw std::runtime_error("Cannot open output file: " + (p / filename).string());
    }
    out.write(reinterpret_cast<const char*>(v_.data()), v_.size() * sizeof(double));
}

void GrayScott::run() {
    for (int i = 0; i <= params_.steps; ++i) {
        if (i > 0) step(i);
        
        if (i % params_.intermediate_interval == 0 && i < params_.steps) {
            std::string filename = "frame_" + std::to_string(i) + ".bin";
            save_state(filename);
            std::cout << "Step " << i << "/" << params_.steps << " saved." << std::endl;
        }
    }
    save_state("final_state.bin");
    std::cout << "Simulation complete. Final state saved." << std::endl;
}
