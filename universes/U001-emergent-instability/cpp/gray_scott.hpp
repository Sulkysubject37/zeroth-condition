#ifndef GRAY_SCOTT_HPP
#define GRAY_SCOTT_HPP

#include <vector>
#include <cstdint>

class GrayScott {
public:
    struct Parameters {
        int grid_size;
        double dt;
        int steps;
        double Du;
        double Dv;
        std::vector<double> F_path;
        std::vector<double> k_path;
        int video_frames;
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
    void stream_frame(int current_step) const;
    double laplacian(const std::vector<double>& field, int x, int y) const;
};

#endif // GRAY_SCOTT_HPP
