#include "gray_scott.hpp"
#include <iostream>
#include <cmath>
#include <algorithm>
#include <stdexcept>

GrayScott::GrayScott(const Parameters& params) : params_(params), N(params.grid_size) {
    u_.resize(N * N, 1.0);
    v_.resize(N * N, 0.0);
    next_u_.resize(N * N, 1.0);
    next_v_.resize(N * N, 0.0);
    initialize();
}

void GrayScott::initialize() {
    int center_x = N / 2;
    int center_y = N / 2;
    auto perturb = [&](int cx, int cy, double amp, double sigma) {
        for (int i = 0; i < N; ++i) {
            for (int j = 0; j < N; ++j) {
                double dx = i - cx;
                double dy = j - cy;
                double dist_sq = dx * dx + dy * dy;
                double val = std::exp(-dist_sq / (2 * sigma * sigma));
                if (val > 0.85) val = 0.85;
                if (val > 0.005) {
                    u_[i * N + j] -= 0.5 * val * amp;
                    v_[i * N + j] += 0.25 * val * amp;
                }
            }
        }
    };
    perturb(center_x - 350, center_y - 200, 1.0, 40.0);
    perturb(center_x + 250, center_y + 300, 0.93, 50.0);
    for (int i = 0; i < N * N; ++i) {
        u_[i] = std::clamp(u_[i], 0.0, 1.0);
        v_[i] = std::clamp(v_[i], 0.0, 1.0);
    }
}

double GrayScott::laplacian(const std::vector<double>& field, int x, int y) const {
    int xm1 = (x - 1 + N) % N;
    int xp1 = (x + 1) % N;
    int ym1 = (y - 1 + N) % N;
    int yp1 = (y + 1) % N;
    int idx = x * N + y;
    double lx = 1.03 * (field[xm1 * N + y] + field[xp1 * N + y] - 2.0 * field[idx]);
    double ly = (field[x * N + ym1] + field[x * N + yp1] - 2.0 * field[idx]);
    return lx + ly;
}

void GrayScott::step(int current_step) {
    double s = static_cast<double>(current_step) / params_.steps;
    double current_F, current_k;
    double points[] = {0.0, 0.35, 0.50, 0.65, 0.75, 0.85, 0.95, 1.0};
    int i = 0;
    while (i < 7 && s > points[i+1]) i++;
    double t = (s - points[i]) / (points[i+1] - points[i]);
    current_F = params_.F_path[i] + t * (params_.F_path[i+1] - params_.F_path[i]);
    current_k = params_.k_path[i] + t * (params_.k_path[i+1] - params_.k_path[i]);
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
            next_v_[idx] = v + (Dv * lv + uvv - (current_F + current_k) * v) * dt;
        }
    }
    u_.swap(next_u_);
    v_.swap(next_v_);
}

void GrayScott::stream_frame(int current_step) const {
    uint32_t step_val = current_step;
    std::cout.write(reinterpret_cast<const char*>(&step_val), sizeof(step_val));
    std::vector<float> v_float(N * N);
    for (int i = 0; i < N * N; ++i) v_float[i] = static_cast<float>(v_[i]);
    std::cout.write(reinterpret_cast<const char*>(v_float.data()), v_float.size() * sizeof(float));
    std::cout.flush();
}

void GrayScott::run() {
    uint32_t width = N, height = N;
    std::cout.write(reinterpret_cast<const char*>(&width), sizeof(width));
    std::cout.write(reinterpret_cast<const char*>(&height), sizeof(height));
    std::cout.flush();
    for (int i = 0; i <= params_.steps; ++i) {
        if (i > 0) step(i);
        if (i % 10 == 0) stream_frame(i);
    }
}
