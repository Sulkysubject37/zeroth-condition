#ifndef BARNES_HUT_HPP
#define BARNES_HUT_HPP

#include "nbody.hpp"
#include <vector>

struct QTNode {
    float x_min, y_min, x_max, y_max;
    float cx, cy, total_mass;
    int children[4]; // Indices into the pool
    int body_idx;    // Index into bodies vector if leaf
    bool leaf;

    QTNode() : x_min(0), y_min(0), x_max(0), y_max(0), cx(0), cy(0), total_mass(0), body_idx(-1), leaf(true) {
        for (int i = 0; i < 4; ++i) children[i] = -1;
    }
};

class QuadTree {
public:
    QuadTree(float x1, float y1, float x2, float y2, int capacity);
    void insert(const std::vector<Body>& bodies, int b_idx);
    void compute_force(Body& b, float G, float softening, float theta) const;

private:
    std::vector<QTNode> pool;
    int root_idx;
    int next_free;
    const std::vector<Body>* bodies_ptr;

    void insert_recursive(int node_idx, int b_idx, int depth);
    void compute_force_recursive(int node_idx, Body& b, float G, float softening, float theta) const;
};

#endif
