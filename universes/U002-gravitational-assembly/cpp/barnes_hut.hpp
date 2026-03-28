#ifndef BARNES_HUT_HPP
#define BARNES_HUT_HPP

#include "nbody.hpp"
#include <memory>
#include <vector>

class QuadTree {
public:
    struct Node {
        double x_min, y_min, x_max, y_max;
        double cx, cy, total_mass;
        bool leaf;
        std::unique_ptr<Node> children[4];
        const Body* body;

        Node(double x1, double y1, double x2, double y2);
        void insert(const Body& b, int depth);
        void insert_into_child(const Body& b, int depth);
        void compute_force(Body& b, double G, double softening, double theta) const;
    };

    QuadTree(double x1, double y1, double x2, double y2);
    void insert(const Body& b);
    void compute_force(Body& b, double G, double softening, double theta) const;

private:
    std::unique_ptr<Node> root;
};

#endif
