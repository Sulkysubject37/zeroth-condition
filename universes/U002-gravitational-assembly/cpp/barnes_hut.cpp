#include "barnes_hut.hpp"
#include <cmath>
#include <algorithm>

QuadTree::QuadTree(float x1, float y1, float x2, float y2, int capacity) {
    pool.resize(capacity);
    root_idx = 0;
    next_free = 1;
    pool[0] = QTNode();
    pool[0].x_min = x1; pool[0].y_min = y1;
    pool[0].x_max = x2; pool[0].y_max = y2;
}

void QuadTree::insert(const std::vector<Body>& bodies, int b_idx) {
    bodies_ptr = &bodies;
    insert_recursive(root_idx, b_idx, 0);
}

void QuadTree::insert_recursive(int node_idx, int b_idx, int depth) {
    QTNode& node = pool[node_idx];
    const Body& b = (*bodies_ptr)[b_idx];

    if (node.total_mass == 0.0f) {
        node.body_idx = b_idx;
        node.cx = (float)b.x;
        node.cy = (float)b.y;
        node.total_mass = (float)b.mass;
        return;
    }

    if (node.leaf && depth < 32) {
        float mid_x = (node.x_min + node.x_max) * 0.5f;
        float mid_y = (node.y_min + node.y_max) * 0.5f;
        
        // Allocate 4 children
        if (next_free + 4 > (int)pool.size()) return; // Should not happen with enough capacity
        
        int start = next_free;
        next_free += 4;
        
        for(int i=0; i<4; ++i) {
            node.children[i] = start + i;
            pool[node.children[i]] = QTNode();
        }
        
        pool[node.children[0]].x_min = node.x_min; pool[node.children[0]].y_min = node.y_min;
        pool[node.children[0]].x_max = mid_x;      pool[node.children[0]].y_max = mid_y;
        
        pool[node.children[1]].x_min = mid_x;      pool[node.children[1]].y_min = node.y_min;
        pool[node.children[1]].x_max = node.x_max; pool[node.children[1]].y_max = mid_y;
        
        pool[node.children[2]].x_min = node.x_min; pool[node.children[2]].y_min = mid_y;
        pool[node.children[2]].x_max = mid_x;      pool[node.children[2]].y_max = node.y_max;
        
        pool[node.children[3]].x_min = mid_x;      pool[node.children[3]].y_min = mid_y;
        pool[node.children[3]].x_max = node.x_max; pool[node.children[3]].y_max = node.y_max;

        int old_b_idx = node.body_idx;
        node.body_idx = -1;
        node.leaf = false;
        
        // Insert old body into appropriate child
        const Body& old_b = (*bodies_ptr)[old_b_idx];
        int idx = (old_b.x >= mid_x ? 1 : 0) + (old_b.y >= mid_y ? 2 : 0);
        insert_recursive(node.children[idx], old_b_idx, depth + 1);
    }

    if (!node.leaf) {
        float mid_x = (node.x_min + node.x_max) * 0.5f;
        float mid_y = (node.y_min + node.y_max) * 0.5f;
        int idx = (b.x >= mid_x ? 1 : 0) + (b.y >= mid_y ? 2 : 0);
        insert_recursive(node.children[idx], b_idx, depth + 1);
    }
    
    // Update center of mass
    float new_mass = node.total_mass + (float)b.mass;
    node.cx = (node.cx * node.total_mass + (float)b.x * (float)b.mass) / new_mass;
    node.cy = (node.cy * node.total_mass + (float)b.y * (float)b.mass) / new_mass;
    node.total_mass = new_mass;
}

void QuadTree::compute_force(Body& b, float G, float softening, float theta) const {
    compute_force_recursive(root_idx, b, G, softening, theta);
}

void QuadTree::compute_force_recursive(int node_idx, Body& b, float G, float softening, float theta) const {
    const QTNode& node = pool[node_idx];
    if (node.total_mass == 0.0f) return;
    if (node.leaf && node.body_idx != -1 && &(*bodies_ptr)[node.body_idx] == &b) return;

    float dx = node.cx - (float)b.x;
    float dy = node.cy - (float)b.y;
    float dist_sq = dx * dx + dy * dy + softening * softening;
    float dist = std::sqrt(dist_sq);
    float size = node.x_max - node.x_min;

    if (node.leaf || (size / dist < theta)) {
        float f = G * node.total_mass / (dist_sq * dist);
        b.ax += f * dx;
        b.ay += f * dy;
    } else {
        for (int i = 0; i < 4; ++i) {
            if (node.children[i] != -1) compute_force_recursive(node.children[i], b, G, softening, theta);
        }
    }
}
