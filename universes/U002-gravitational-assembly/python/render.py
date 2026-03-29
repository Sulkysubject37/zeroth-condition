import numpy as np
import os
import glob
import gc

CANVAS_SIZE = 1440
DTYPE = np.float32 # Switched to float32 to match C++ output

def get_frame_files(universe_prefix):
    files = sorted(glob.glob(f"outputs/frames/{universe_prefix}_*.bin"))
    return files

def load_frame(filepath):
    data = np.fromfile(filepath, dtype=DTYPE)
    if data.size == 0: return np.zeros((0, 6), dtype=DTYPE)
    return data.reshape(-1, 6)

def compute_robust_bounds(bodies_a, bodies_b):
    all_bodies = np.concatenate([bodies_a, bodies_b], axis=0)
    if all_bodies.size == 0:
        return (0, 0, 6.0)
    
    cx = np.median(all_bodies[:, 0])
    cy = np.median(all_bodies[:, 1])
    dx = all_bodies[:, 0] - cx
    dy = all_bodies[:, 1] - cy
    dist = np.sqrt(dx*dx + dy*dy)
    
    # Core cluster (95%)
    robust_max_dist = np.percentile(dist, 95)
    size = robust_max_dist * 2.5 + 2.0
    size = max(size, 6.0)
    
    return (cx, cy, size)

def get_global_normalization(universe_a_files, universe_b_files, sample_rate=10):
    max_vel_sq, max_density, max_energy = 1e-6, 1e-6, 1e-6
    sampled = universe_a_files[::sample_rate] + universe_b_files[::sample_rate]
    for f in sampled:
        bodies = load_frame(f)
        if bodies.size == 0: continue
        cx, cy = np.median(bodies[:, 0]), np.median(bodies[:, 1])
        dx, dy = bodies[:, 0] - cx, bodies[:, 1] - cy
        dist = np.sqrt(dx*dx + dy*dy)
        sz = np.percentile(dist, 95) * 2.5 + 1.0
        sz = max(sz, 4.0)
        v_sq = bodies[:, 2]**2 + bodies[:, 3]**2
        max_vel_sq = max(max_vel_sq, np.max(v_sq))
        energy = 0.5 * bodies[:, 4] * v_sq
        e_grid, _, _ = np.histogram2d(bodies[:, 0], bodies[:, 1], bins=CANVAS_SIZE//4, range=[[cx-sz/2, cx+sz/2], [cy-sz/2, cy+sz/2]], weights=energy)
        max_energy = max(max_energy, np.max(e_grid))
        d_grid, _, _ = np.histogram2d(bodies[:, 0], bodies[:, 1], bins=CANVAS_SIZE//4, range=[[cx-sz/2, cx+sz/2], [cy-sz/2, cy+sz/2]], weights=bodies[:, 4])
        max_density = max(max_density, np.max(np.log1p(d_grid)))
        del bodies
        gc.collect()
    return max_vel_sq, max_density, max_energy

def create_density_grid(bodies, max_density, shared_bounds=None):
    grid = np.full((CANVAS_SIZE, CANVAS_SIZE, 3), 23, dtype=np.uint8) # BG
    if bodies.size == 0: return grid
    if shared_bounds: cx, cy, sz = shared_bounds
    else:
        cx, cy = np.median(bodies[:, 0]), np.median(bodies[:, 1])
        dist = np.sqrt((bodies[:, 0]-cx)**2 + (bodies[:, 1]-cy)**2)
        sz = np.percentile(dist, 95) * 2.5 + 1.0
        sz = max(sz, 4.0)

    # 1. Minor Bodies (White Glints)
    minor = bodies[bodies[:, 5] >= 8]
    px = ((minor[:, 0] - (cx - sz/2)) / sz * CANVAS_SIZE).astype(int)
    py = ((minor[:, 1] - (cy - sz/2)) / sz * CANVAS_SIZE).astype(int)
    mask = (px >= 0) & (px < CANVAS_SIZE) & (py >= 0) & (py < CANVAS_SIZE)
    grid[py[mask], px[mask]] = [255, 255, 255]
    # Add 1px offset glint for visibility
    for di, dj in [(1,0), (0,1)]:
        px2, py2 = px + di, py + dj
        mask2 = (px2 >= 0) & (px2 < CANVAS_SIZE) & (py2 >= 0) & (py2 < CANVAS_SIZE)
        grid[py2[mask2], px2[mask2]] = [180, 180, 180]

    # 2. Major Bodies (Colored Dots)
    major = bodies[bodies[:, 5] < 8]
    colors = [[255,80,80], [80,255,80], [80,80,255], [255,255,80], [255,80,255], [80,255,255], [255,150,50], [150,50,255]]
    for b in major:
        mx = int((b[0] - (cx - sz/2)) / sz * CANVAS_SIZE)
        my = int((b[1] - (cy - sz/2)) / sz * CANVAS_SIZE)
        if 5 <= mx < CANVAS_SIZE-5 and 5 <= my < CANVAS_SIZE-5:
            c = colors[int(b[5]) % len(colors)]
            grid[my-4:my+5, mx-4:mx+5] = c
            grid[my-2:my+3, mx-2:mx+3] = [255, 255, 255] # Core
    return grid
