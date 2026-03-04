import numpy as np
import matplotlib.pyplot as plt
import os
import struct
from matplotlib.colors import ListedColormap

def load_phase_data(filepath):
    with open(filepath, "rb") as f:
        res_f = struct.unpack("i", f.read(4))[0]
        res_k = struct.unpack("i", f.read(4))[0]
        data = np.fromfile(f, dtype=[('mean_v', 'f4'), ('var_v', 'f4'), ('area_v', 'f4')])
    return res_f, res_k, data.reshape((res_k, res_f))

def classify_regimes(grid):
    # grid has mean_v, var_v, area_v
    res_k, res_f = grid.shape
    regimes = np.zeros((res_k, res_f), dtype=int)
    
    for ik in range(res_k):
        for iff in range(res_f):
            m = grid[ik, iff]
            mean, var, area = m['mean_v'], m['var_v'], m['area_v']
            
            # 0: Homogeneous (Dead)
            if area < 0.001:
                regimes[ik, iff] = 0
            # 1: Collapse/Unstable
            elif area < 0.05:
                regimes[ik, iff] = 5 # Collapse
            # 2: Spots
            elif area < 0.15:
                regimes[ik, iff] = 1 # Spots
            # 3: Stripes
            elif area < 0.25:
                regimes[ik, iff] = 3 # Stripes
            # 4: Labyrinths
            elif area < 0.4:
                regimes[ik, iff] = 2 # Labyrinths
            # 5: Chaotic
            else:
                regimes[ik, iff] = 4 # Chaotic
                
    return regimes

def plot_phase_map(regimes, f_range, k_path_points, f_path_points, output_path):
    # Palette mapping:
    # 0: Homogeneous -> dark navy (#0b1a2a)
    # 1: Spots -> muted teal (#4a7c7a)
    # 2: Labyrinths -> slate blue (#415a77)
    # 3: Stripes -> desaturated cyan (#778da9)
    # 4: Chaotic -> warm gray (#e0e1dd)
    # 5: Collapse -> pale orange (#f4a261)
    
    colors = ['#0b1a2a', '#4a7c7a', '#415a77', '#778da9', '#e0e1dd', '#f4a261']
    cmap = ListedColormap(colors)
    
    plt.figure(figsize=(15, 15), dpi=200)
    plt.imshow(regimes, extent=[f_range[0], f_range[1], 0.03, 0.07], 
               origin='lower', cmap=cmap, interpolation='nearest', aspect='auto')
    
    # Trajectory
    plt.plot(f_path_points, k_path_points, color='white', linewidth=2, alpha=0.8, label='U001 Trajectory')
    
    # Markers
    plt.scatter(f_path_points[0], k_path_points[0], color='white', s=100, marker='o', label='Start')
    # Collapse region: Stage 4 is around Step 22510 (index 3-4 in path)
    plt.scatter(f_path_points[3], k_path_points[3], color='#ff4500', s=150, marker='x', label='Collapse zone')
    # Regeneration region: Stage 5 is Step 30000 (end of path)
    plt.scatter(f_path_points[-1], k_path_points[-1], color='#00ff7f', s=150, marker='+', label='Regeneration zone')

    plt.xlabel('Feed Rate (F)', fontsize=14, color='#333333')
    plt.ylabel('Kill Rate (k)', fontsize=14, color='#333333')
    plt.title('Gray-Scott Phase Map & U001 Transition Trajectory', fontsize=18, pad=20)
    
    # Legend
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], color=colors[0], lw=4, label='Homogeneous'),
        Line2D([0], [0], color=colors[1], lw=4, label='Spots'),
        Line2D([0], [0], color=colors[2], lw=4, label='Labyrinths'),
        Line2D([0], [0], color=colors[3], lw=4, label='Stripes'),
        Line2D([0], [0], color=colors[4], lw=4, label='Chaotic'),
        Line2D([0], [0], color=colors[5], lw=4, label='Collapse'),
        Line2D([0], [0], color='white', lw=2, label='U001 Path')
    ]
    plt.legend(handles=legend_elements, loc='upper right', framealpha=0.5)
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.savefig(output_path, bbox_inches='tight')
    print(f"Phase map saved to {output_path}")

if __name__ == "__main__":
    res_f, res_k, grid = load_phase_data("phase_data.bin")
    regimes = classify_regimes(grid)
    
    f_path = [0.048, 0.060, 0.085, 0.130, 0.130, 0.070, 0.064, 0.064]
    k_path = [0.062, 0.062, 0.058, 0.045, 0.045, 0.060, 0.062, 0.062]
    
    plot_phase_map(regimes, [0.02, 0.14], k_path, f_path, "outputs/U001_phase_map.png")
