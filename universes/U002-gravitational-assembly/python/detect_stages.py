import numpy as np
import os
import glob
import gc
import json
from PIL import Image
from render import load_frame, get_frame_files, create_density_grid, get_global_normalization, compute_robust_bounds

def compute_metrics(bodies, G=0.5):
    if bodies.size == 0:
        return {}
    
    x, y = bodies[:, 0], bodies[:, 1]
    vx, vy = bodies[:, 2], bodies[:, 3]
    m = bodies[:, 4]
    
    # 1. Total Kinetic Energy
    v_sq = vx*vx + vy*vy
    K = np.sum(0.5 * m * v_sq)
    
    # 2. Velocity Dispersion
    v_mag = np.sqrt(v_sq)
    v_disp = np.std(v_mag)
    
    # 3. Cluster Detection (Simple distance threshold)
    # Using a subset for performance if needed, but 10k is manageable
    # We'll use a grid-based approach for speed
    cell_size = 0.05
    grid = {}
    for i in range(len(bodies)):
        gx, gy = int(x[i]/cell_size), int(y[i]/cell_size)
        key = (gx, gy)
        if key not in grid: grid[key] = []
        grid[key].append(i)
    
    # Union-Find for clustering
    parent = list(range(len(bodies)))
    def find(i):
        if parent[i] == i: return i
        parent[i] = find(parent[i])
        return parent[i]
    
    def union(i, j):
        root_i = find(i)
        root_j = find(j)
        if root_i != root_j: parent[root_i] = root_j

    threshold = 0.02
    threshold_sq = threshold**2
    
    # Only check neighboring cells
    for (gx, gy), indices in grid.items():
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                neighbor_key = (gx + dx, gy + dy)
                if neighbor_key in grid:
                    for i in indices:
                        for j in grid[neighbor_key]:
                            if i >= j: continue
                            dist_sq = (x[i]-x[j])**2 + (y[i]-y[j])**2
                            if dist_sq < threshold_sq:
                                union(i, j)
    
    clusters = {}
    for i in range(len(bodies)):
        root = find(i)
        if root not in clusters: clusters[root] = []
        clusters[root].append(i)
    
    cluster_masses = [np.sum(m[idx_list]) for idx_list in clusters.values()]
    cluster_count = len(cluster_masses)
    largest_cluster_mass = max(cluster_masses) if cluster_masses else 0
    total_mass = np.sum(m)
    lcm_ratio = largest_cluster_mass / total_mass
    
    # 4. Potential Energy (Approximate via 1/r)
    # Sample subset for speed
    sample_idx = np.linspace(0, len(bodies)-1, 500, dtype=int)
    sx, sy, sm = x[sample_idx], y[sample_idx], m[sample_idx]
    U = 0
    for i in range(len(sx)):
        dx_p = sx[i+1:] - sx[i]
        dy_p = sy[i+1:] - sy[i]
        r_p = np.sqrt(dx_p**2 + dy_p**2 + 0.01)
        U -= np.sum(G * sm[i] * sm[i+1:] / r_p)

    return {
        "K": float(K),
        "U": float(U),
        "cluster_count": int(cluster_count),
        "lcm_ratio": float(lcm_ratio),
        "v_disp": float(v_disp)
    }

def main():
    uA_files = get_frame_files("uA")
    uB_files = get_frame_files("uB")
    
    metrics_A = []
    metrics_B = []
    
    print("Extracting metrics from frames...")
    for fa, fb in zip(uA_files, uB_files):
        da = load_frame(fa)
        db = load_frame(fb)
        metrics_A.append(compute_metrics(da))
        metrics_B.append(compute_metrics(db))
        del da, db
        gc.collect()
        if len(metrics_A) % 10 == 0:
            print(f"Processed {len(metrics_A)}/{len(uA_files)} frames")

    # Stage Detection
    stages = {}
    
    # Stage 0: Initialization
    stages[0] = 0
    
    # Stage 1: Fluctuation Onset (Cluster count starts to deviate)
    base_clusters = metrics_A[0]["cluster_count"]
    for i, m in enumerate(metrics_A):
        if abs(m["cluster_count"] - base_clusters) > base_clusters * 0.05:
            stages[1] = i
            break
    else: stages[1] = len(uA_files) // 6

    # Stage 2: Cluster Formation (lcm_ratio > 0.05)
    for i, m in enumerate(metrics_A):
        if m["lcm_ratio"] > 0.05:
            stages[2] = i
            break
    else: stages[2] = len(uA_files) // 3

    # Stage 3: Divergence Point (A vs B mass ratio divergence)
    for i in range(len(metrics_A)):
        if abs(metrics_A[i]["lcm_ratio"] - metrics_B[i]["lcm_ratio"]) > 0.02:
            stages[3] = i
            break
    else: stages[3] = len(uA_files) // 2

    # Stage 4: Collapse (Universe A spikes in LCM ratio)
    lcm_A = [m["lcm_ratio"] for m in metrics_A]
    stages[4] = int(np.argmax(np.gradient(lcm_A)))

    # Stage 5: Convergence (Universe B velocity dispersion stabilizes)
    v_disp_B = [m["v_disp"] for m in metrics_B]
    v_grad = np.abs(np.gradient(v_disp_B))
    # Find point where gradient is low after initial chaos
    for i in range(len(v_grad)//2, len(v_grad)):
        if v_grad[i] < np.mean(v_grad) * 0.1:
            stages[5] = i
            break
    else: stages[5] = 5 * len(uA_files) // 6

    # Stage 6: Long-term Structure
    stages[6] = len(uA_files) - 1

    # Ensure uniqueness and order
    sorted_indices = sorted(list(set(stages.values())))
    # If we have fewer than 7, pad with interpolation
    while len(sorted_indices) < 7:
        for i in range(len(sorted_indices)-1):
            mid = (sorted_indices[i] + sorted_indices[i+1]) // 2
            if mid not in sorted_indices:
                sorted_indices.insert(i+1, mid)
                if len(sorted_indices) == 7: break
    
    detected_stages = {i: sorted_indices[i] for i in range(7)}
    print(f"Detected stage indices: {detected_stages}")

    # Re-render detected stages
    print("Generating stage images...")
    _, max_density, _ = get_global_normalization(uA_files, uB_files)
    
    stage_data = {}
    for s_idx, f_idx in detected_stages.items():
        fa, fb = uA_files[f_idx], uB_files[f_idx]
        da = load_frame(fa)
        db = load_frame(fb)
        
        shared_bounds = compute_robust_bounds(da, db)
        grid_a = create_density_grid(da, max_density, shared_bounds=shared_bounds)
        grid_b = create_density_grid(db, max_density, shared_bounds=shared_bounds)
        
        final_frame = np.concatenate([grid_a, grid_b], axis=1)
        img = Image.fromarray(final_frame)
        img.save(f"outputs/final/U002_stage_{s_idx:02d}.png")
        
        stage_data[s_idx] = {
            "frame_index": f_idx,
            "metrics_A": metrics_A[f_idx],
            "metrics_B": metrics_B[f_idx]
        }
        print(f"Saved Stage {s_idx} (frame {f_idx})")

    with open("outputs/final/U002_metrics.json", "w") as f:
        json.dump(stage_data, f, indent=2)

if __name__ == "__main__":
    main()
