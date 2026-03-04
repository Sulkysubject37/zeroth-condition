#include <vector>
#include <cmath>
#include <algorithm>
#include <iostream>
#include <fstream>
#include <string>
#include <thread>
#include <mutex>
#include <atomic>

struct Metrics {
    float mean_v;
    float var_v;
    float area_v;
};

void simulate(int N, int steps, double F, double K, double dt, double du, double dv, Metrics& m) {
    std::vector<double> u(N * N, 1.0);
    std::vector<double> v(N * N, 0.0);
    std::vector<double> next_u(N * N, 1.0);
    std::vector<double> next_v(N * N, 0.0);

    int center = N / 2;
    int r = 10;
    for (int i = center - r; i < center + r; ++i) {
        for (int j = center - r; j < center + r; ++j) {
            u[i * N + j] = 0.5;
            v[i * N + j] = 0.25;
        }
    }

    for (int s = 0; s < steps; ++s) {
        for (int i = 0; i < N; ++i) {
            int im1 = (i - 1 + N) % N;
            int ip1 = (i + 1) % N;
            for (int j = 0; j < N; ++j) {
                int idx = i * N + j;
                int jm1 = (j - 1 + N) % N;
                int jp1 = (j + 1) % N;

                double lu = 1.03 * (u[im1 * N + j] + u[ip1 * N + j] - 2.0 * u[idx]) +
                            (u[i * N + jm1] + u[i * N + jp1] - 2.0 * u[idx]);
                double lv = 1.03 * (v[im1 * N + j] + v[ip1 * N + j] - 2.0 * v[idx]) +
                            (v[i * N + jm1] + v[i * N + jp1] - 2.0 * v[idx]);

                double uvv = u[idx] * v[idx] * v[idx];
                next_u[idx] = u[idx] + (du * lu - uvv + F * (1.0 - u[idx])) * dt;
                next_v[idx] = v[idx] + (dv * lv + uvv - (F + K) * v[idx]) * dt;
            }
        }
        u.swap(next_u);
        v.swap(next_v);

        if (s % 500 == 0 && s > 0) {
            double sum_v = 0;
            for (double val : v) sum_v += val;
            if (sum_v < 1e-6 || sum_v > (N * N * 0.99)) break; 
        }
    }

    double sum_v = 0, sq_sum_v = 0, area = 0;
    for (double val : v) {
        sum_v += val;
        sq_sum_v += val * val;
        if (val > 0.1) area += 1.0;
    }
    double mean = sum_v / (N * N);
    m.mean_v = static_cast<float>(mean);
    m.var_v = static_cast<float>((sq_sum_v / (N * N)) - (mean * mean));
    m.area_v = static_cast<float>(area / (N * N));
}

int main() {
    const int resolution = 150; // Reduced resolution to fit in time
    const int sim_grid = 128; // Reduced grid size for faster exploration
    const int sim_steps = 3000; // Slightly fewer steps
    const double dt = 0.8, du = 0.16, dv = 0.06;
    const double f_min = 0.02, f_max = 0.14, k_min = 0.03, k_max = 0.07;

    std::vector<Metrics> data(resolution * resolution);
    std::atomic<int> current_row(0);
    int num_threads = std::thread::hardware_concurrency();
    if (num_threads == 0) num_threads = 4;

    std::cerr << "Starting phase exploration (" << resolution << "x" << resolution << ") with " << num_threads << " threads..." << std::endl;

    std::vector<std::thread> threads;
    for (int t = 0; t < num_threads; ++t) {
        threads.emplace_back([&]() {
            int r;
            while ((r = current_row.fetch_add(1)) < resolution) {
                for (int if_ = 0; if_ < resolution; ++if_) {
                    double f = f_min + (f_max - f_min) * if_ / (resolution - 1);
                    double k = k_min + (k_max - k_min) * r / (resolution - 1);
                    simulate(sim_grid, sim_steps, f, k, dt, du, dv, data[r * resolution + if_]);
                }
                std::cerr << "." << std::flush;
            }
        });
    }

    for (auto& th : threads) th.join();
    std::cerr << std::endl;

    std::ofstream out("phase_data.bin", std::ios::binary);
    int res = resolution;
    out.write(reinterpret_cast<const char*>(&res), sizeof(int));
    out.write(reinterpret_cast<const char*>(&res), sizeof(int));
    out.write(reinterpret_cast<const char*>(data.data()), data.size() * sizeof(Metrics));

    return 0;
}
