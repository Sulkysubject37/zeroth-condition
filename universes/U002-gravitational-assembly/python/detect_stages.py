import numpy as np
import os
import glob
import gc
import json
import matplotlib.pyplot as plt
from PIL import Image
from render import load_frame, get_frame_files, create_density_grid, get_global_normalization, compute_robust_bounds

def compute_metrics(bodies, G=0.5):
    if bodies.size == 0:
        return {}
    
    x, y = bodies[:, 0], bodies[:, 1]
    vx, vy = bodies[:, 2], bodies[:, 3]
    m = bodies[:, 4]
    
    v_sq = vx*vx + vy*vy
    K = np.sum(0.5 * m * v_sq)
    v_disp = np.std(np.sqrt(v_sq))
    
    cell_size = 0.05
    grid = {}
    for i in range(len(bodies)):
        gx, gy = int(x[i]/cell_size), int(y[i]/cell_size)
        key = (gx, gy)
        if key not in grid: grid[key] = []
        grid[key].append(i)
    
    parent = list(range(len(bodies)))
    def find(i):
        root = i
        while parent[root] != root:
            root = parent[root]
        while parent[i] != root:
            new_p = parent[i]
            parent[i] = root
            i = new_p
        return root
    
    def union(i, j):
        root_i = find(i)
        root_j = find(j)
        if root_i != root_j: parent[root_i] = root_j

    threshold_sq = 0.02**2
    for (gx, gy), indices in grid.items():
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                neighbor_key = (gx + dx, gy + dy)
                if neighbor_key in grid:
                    for i in indices:
                        for j in grid[neighbor_key]:
                            if i >= j: continue
                            if (x[i]-x[j])**2 + (y[i]-y[j])**2 < threshold_sq:
                                union(i, j)
    
    clusters = {}
    for i in range(len(bodies)):
        root = find(i)
        if root not in clusters: clusters[root] = []
        clusters[root].append(i)
    
    cluster_masses = [np.sum(m[idx_list]) for idx_list in clusters.values()]
    lcm_ratio = max(cluster_masses) / np.sum(m) if cluster_masses else 0
    
    # Potential Energy Approximation
    sample_idx = np.linspace(0, len(bodies)-1, 400, dtype=int)
    sx, sy, sm = x[sample_idx], y[sample_idx], m[sample_idx]
    U = 0
    for i in range(len(sx)):
        dx_p = sx[i+1:] - sx[i]
        dy_p = sy[i+1:] - sy[i]
        U -= np.sum(G * sm[i] * sm[i+1:] / np.sqrt(dx_p**2 + dy_p**2 + 0.05))

    return {
        "K": float(K), "U": float(U), "cluster_count": int(len(cluster_masses)),
        "lcm_ratio": float(lcm_ratio), "v_disp": float(v_disp)
    }

def main():
    uA_files = get_frame_files("uA")
    uB_files = get_frame_files("uB")
    metrics_A, metrics_B = [], []
    
    print("Extracting metrics...")
    for fa, fb in zip(uA_files, uB_files):
        metrics_A.append(compute_metrics(load_frame(fa)))
        metrics_B.append(compute_metrics(load_frame(fb)))
        if len(metrics_A) % 20 == 0: print(f"Frame {len(metrics_A)}/{len(uA_files)}")

    stages = {0: 0}
    
    # Stage 1: Sustained cluster count increase (>= 3 frames)
    cc_A = [m["cluster_count"] for m in metrics_A]
    for i in range(1, len(cc_A)-2):
        if cc_A[i] > cc_A[0] and cc_A[i+1] > cc_A[0] and cc_A[i+2] > cc_A[0]:
            stages[1] = i
            break
    else: stages[1] = 10

    # Stage 2: Cluster Formation (lcm_ratio > 0.1)
    for i, m in enumerate(metrics_A):
        if m["lcm_ratio"] > 0.1:
            stages[2] = i
            break
    else: stages[2] = 25

    # Stage 3: Divergence Point
    for i in range(len(metrics_A)):
        if abs(metrics_A[i]["lcm_ratio"] - metrics_B[i]["lcm_ratio"]) > 0.05:
            stages[3] = i
            break
    else: stages[3] = 40

    # Stage 4: Collapse (Universe A) - Need 2 of 3
    lcm_A = np.array([m["lcm_ratio"] for m in metrics_A])
    cc_A = np.array([m["cluster_count"] for m in metrics_A])
    k_A = np.array([m["K"] for m in metrics_A])
    grad_lcm = np.gradient(lcm_A)
    peak_k_idx = np.argmax(k_A)
    
    for i in range(stages[3], len(metrics_A)):
        hits = 0
        if grad_lcm[i] > np.mean(grad_lcm) * 2: hits += 1
        if i > 0 and cc_A[i] < cc_A[i-1]: hits += 1
        if i > peak_k_idx and k_A[i] < k_A[i-1]: hits += 1
        if hits >= 2:
            stages[4] = i
            break
    else: stages[4] = 60

    # Stage 5: Convergence (Universe B)
    vd_B = np.array([m["v_disp"] for m in metrics_B])
    vd_grad = np.abs(np.gradient(vd_B))
    for i in range(len(vd_grad)//2, len(vd_grad)):
        if vd_grad[i] < np.mean(vd_grad) * 0.2:
            stages[5] = i
            break
    else: stages[5] = 80

    # Stage 6: First stable plateau (>= 5 frames)
    combined_metrics = np.array([m["lcm_ratio"] for m in metrics_A]) + np.array([m["lcm_ratio"] for m in metrics_B])
    c_grad = np.abs(np.gradient(combined_metrics))
    for i in range(stages[5], len(c_grad)-5):
        if np.all(c_grad[i:i+5] < np.mean(c_grad) * 0.1):
            stages[6] = i
            break
    else: stages[6] = len(uA_files) - 1

    # Ensure uniqueness and strict order with minimum gap
    sorted_stages_list = [0] * 7
    sorted_stages_list[0] = 0
    current = 0
    raw_keys = sorted(list(set(stages.values())))
    
    # Heuristic to spread them if they collapsed
    for i in range(1, 7):
        # Target for this stage from detection
        target = stages.get(i, current + 5)
        # Force minimum gap of 5 frames
        new_val = max(target, current + 5)
        # Cap at end
        new_val = min(new_val, len(uA_files) - (7 - i))
        sorted_stages_list[i] = int(new_val)
        current = new_val

    sorted_stages = {i: sorted_stages_list[i] for i in range(7)}
    print(f"Final Refined Stage Indices: {sorted_stages}")

    # Energy Profile
    plt.figure(figsize=(12, 6))
    time = np.arange(len(metrics_A))
    plt.plot(time, [m["K"] for m in metrics_A], label="K (A)", color="red", alpha=0.6)
    plt.plot(time, [m["K"] for m in metrics_B], label="K (B)", color="blue", alpha=0.6)
    plt.plot(time, [m["U"] for m in metrics_A], label="U (A)", color="darkred", linestyle="--")
    plt.plot(time, [m["U"] for m in metrics_B], label="U (B)", color="darkblue", linestyle="--")
    for s_idx, f_idx in sorted_stages.items():
        plt.axvline(x=f_idx, color="gray", alpha=0.3)
        plt.text(f_idx, plt.ylim()[1]*0.9, f"S{s_idx}", rotation=90)
    plt.legend()
    plt.savefig("outputs/final/U002_energy_profile.png")
    
    # Final Stage Export
    _, max_density, _ = get_global_normalization(uA_files, uB_files)
    stage_meta = {}
    for s_idx, f_idx in sorted_stages.items():
        da = load_frame(uA_files[f_idx])
        db = load_frame(uB_files[f_idx])
        bounds = compute_robust_bounds(da, db)
        frame = np.concatenate([create_density_grid(da, max_density, bounds), create_density_grid(db, max_density, bounds)], axis=1)
        Image.fromarray(frame).save(f"outputs/final/U002_stage_{s_idx:02d}.png")
        stage_meta[s_idx] = {"frame": f_idx, "A": metrics_A[f_idx], "B": metrics_B[f_idx]}
    
    with open("outputs/final/U002_metrics.json", "w") as f: json.dump(stage_meta, f, indent=2)

if __name__ == "__main__":
    main()
