#include "barnes_hut.hpp"
#include <cmath>

QuadTree::Node::Node(double x1, double y1, double x2, double y2)
    : x_min(x1), y_min(y1), x_max(x2), y_max(y2), cx(0.0), cy(0.0), total_mass(0.0), leaf(true), body(nullptr) {
    for (int i = 0; i < 4; ++i) children[i] = nullptr;
}

void QuadTree::Node::insert(const Body& b, int depth) {
    if (total_mass == 0.0) {
        body = &b;
        cx = b.x;
        cy = b.y;
        total_mass = b.mass;
        return;
    }

    if (leaf && depth < 32) {
        double mid_x = (x_min + x_max) / 2.0;
        double mid_y = (y_min + y_max) / 2.0;
        children[0] = std::make_unique<Node>(x_min, y_min, mid_x, mid_y);
        children[1] = std::make_unique<Node>(mid_x, y_min, x_max, mid_y);
        children[2] = std::make_unique<Node>(x_min, mid_y, mid_x, y_max);
        children[3] = std::make_unique<Node>(mid_x, mid_y, x_max, y_max);
        
        const Body* old_body = body;
        body = nullptr;
        leaf = false;
        
        insert_into_child(*old_body, depth + 1);
    }

    if (!leaf) {
        insert_into_child(b, depth + 1);
    }
    
    // Update center of mass
    cx = (cx * total_mass + b.x * b.mass) / (total_mass + b.mass);
    cy = (cy * total_mass + b.y * b.mass) / (total_mass + b.mass);
    total_mass += b.mass;
}

void QuadTree::Node::insert_into_child(const Body& b, int depth) {
    double mid_x = (x_min + x_max) / 2.0;
    double mid_y = (y_min + y_max) / 2.0;
    int idx = (b.x >= mid_x ? 1 : 0) + (b.y >= mid_y ? 2 : 0);
    children[idx]->insert(b, depth);
}

void QuadTree::Node::compute_force(Body& b, double G, double softening, double theta) const {
    if (total_mass == 0.0 || (body && body == &b)) return;

    double dx = cx - b.x;
    double dy = cy - b.y;
    double dist_sq = dx * dx + dy * dy + softening * softening;
    double dist = std::sqrt(dist_sq);
    double size = x_max - x_min;

    if (leaf || (size / dist < theta)) {
        double f = G * total_mass / (dist_sq * dist);
        b.ax += f * dx;
        b.ay += f * dy;
    } else {
        for (int i = 0; i < 4; ++i) {
            if (children[i]) children[i]->compute_force(b, G, softening, theta);
        }
    }
}

QuadTree::QuadTree(double x1, double y1, double x2, double y2) {
    root = std::make_unique<Node>(x1, y1, x2, y2);
}

void QuadTree::insert(const Body& b) {
    root->insert(b, 0);
}

void QuadTree::compute_force(Body& b, double G, double softening, double theta) const {
    root->compute_force(b, G, softening, theta);
}
