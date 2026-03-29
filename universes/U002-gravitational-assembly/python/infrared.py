import numpy as np
from render import CANVAS_SIZE, DTYPE

def create_infrared_grid(bodies, max_energy, shared_bounds=None):
    grid = np.full((CANVAS_SIZE, CANVAS_SIZE, 3), 23, dtype=np.uint8) # BG
    if bodies.size == 0: return grid
    if shared_bounds: cx, cy, sz = shared_bounds
    else:
        cx, cy = np.median(bodies[:, 0]), np.median(bodies[:, 1])
        dist = np.sqrt((bodies[:, 0]-cx)**2 + (bodies[:, 1]-cy)**2)
        sz = np.percentile(dist, 95) * 2.5 + 1.0
        sz = max(sz, 4.0)

    # E = 0.5 * m * v_sq
    v_sq = bodies[:, 2]**2 + bodies[:, 3]**2
    energy = 0.5 * bodies[:, 4] * v_sq
    
    e_grid, _, _ = np.histogram2d(bodies[:, 0], bodies[:, 1], bins=CANVAS_SIZE, range=[[cx-sz/2, cx+sz/2], [cy-sz/2, cy+sz/2]], weights=energy)
    
    # 1. Apply intense logarithmic scaling
    norm = np.log1p(e_grid) / np.log1p(max_energy * 0.05)
    norm = np.clip(norm, 0, 1)
    
    # 2. Thermal Glow (Multi-scale blur via roll)
    glow = norm.copy()
    for d in [1, 2, 4]:
        for di, dj in [(-d,0), (d,0), (0,-d), (0,d)]:
            glow += np.roll(norm, (di, dj), axis=(0,1)) * (0.2 / d)
    norm = np.clip(glow, 0, 1)
    
    # 3. Fire Map: Dark Blue -> Red -> Orange -> Yellow -> White
    r = (np.clip(norm * 1.5, 0, 1) * 255).astype(np.uint8)
    g = (np.clip(norm - 0.2, 0, 1) / 0.8 * 255).astype(np.uint8)
    b = (np.clip(norm - 0.6, 0, 1) / 0.4 * 255).astype(np.uint8)
    
    r_bg, g_bg, b_bg = 11, 15, 23
    alpha = np.clip(norm * 5, 0, 1)
    r = (r_bg + alpha * (r - r_bg)).astype(np.uint8)
    g = (g_bg + alpha * (g - g_bg)).astype(np.uint8)
    b = (b_bg + alpha * (b - b_bg)).astype(np.uint8)

    grid = np.stack([r, g, b], axis=-1)
    return grid
