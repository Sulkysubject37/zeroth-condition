#ifndef GRAY_SCOTT_HPP
#define GRAY_SCOTT_HPP

#include <vector>
#include <string>
#include <nlohmann/json.hpp>

class GrayScott {
public:
    struct Parameters {
        int grid_size;
        double dt;
        int steps;
        double Du;
        double Dv;
        double F_start;
        double F_end;
        double k;
        std::string output_dir;
        int intermediate_interval;
    };

    explicit GrayScott(const Parameters& params);
    void run();

private:
    Parameters params_;
    int N;
    std::vector<double> u_;
    std::vector<double> v_;
    std::vector<double> next_u_;
    std::vector<double> next_v_;

    void initialize();
    void step(int current_step);
    void save_state(const std::string& filename) const;
    double laplacian(const std::vector<double>& field, int x, int y) const;
};

#endif // GRAY_SCOTT_HPP
