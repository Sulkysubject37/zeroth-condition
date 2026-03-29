import subprocess
import os
import gc
import numpy as np
from PIL import Image
from render import get_frame_files, load_frame, get_global_normalization, create_density_grid, CANVAS_SIZE, compute_robust_bounds
from infrared import create_infrared_grid

def stream_to_ffmpeg(output_file, width, height, fps=24):
    command = [
        'ffmpeg', '-y',
        '-f', 'rawvideo',
        '-vcodec', 'rawvideo',
        '-pix_fmt', 'rgb24',
        '-s', f'{width}x{height}',
        '-r', str(fps),
        '-i', '-',
        '-c:v', 'libx264',
        '-preset', 'slow',
        '-crf', '16',
        '-pix_fmt', 'yuv420p',
        output_file
    ]
    return subprocess.Popen(command, stdin=subprocess.PIPE)

def compose_frames(frame_a, frame_b):
    # Width 2880 (1440 + 1440), Height 1440
    return np.concatenate([frame_a, frame_b], axis=1)

def main():
    uA_files = get_frame_files("uA")
    uB_files = get_frame_files("uB")
    
    num_frames = len(uA_files)
    stage_indices = [int(i * (num_frames - 1) / 6) for i in range(7)]
    
    # 1. Normalization
    print("Scanning frames for global normalization...")
    max_vel_sq, max_density, max_energy = get_global_normalization(uA_files, uB_files)
    
    # 2. Main Video: Gravitational Assembly
    print("Generating U002_gravitational_assembly.mp4 and stage images...")
    p1 = stream_to_ffmpeg("outputs/final/U002_gravitational_assembly.mp4", 2880, 1440)
    for idx, (fa, fb) in enumerate(zip(uA_files, uB_files)):
        bodies_a = load_frame(fa)
        bodies_b = load_frame(fb)
        
        shared_bounds = compute_robust_bounds(bodies_a, bodies_b)

        grid_a = create_density_grid(bodies_a, max_density, shared_bounds=shared_bounds)
        grid_b = create_density_grid(bodies_b, max_density, shared_bounds=shared_bounds)
        
        final_frame = compose_frames(grid_a, grid_b)
        
        # Save Stage Images
        if idx in stage_indices:
            s_idx = stage_indices.index(idx)
            img = Image.fromarray(final_frame)
            img.save(f"outputs/final/U002_stage_{s_idx:02d}.png")
            print(f"Saved Stage {s_idx} image.")

        # 6x interpolation for ~25s duration
        for _ in range(6):
            p1.stdin.write(final_frame.tobytes())
        
        del bodies_a, bodies_b, grid_a, grid_b, final_frame
        gc.collect()
    p1.stdin.close()
    p1.wait()
    
    # 3. Infrared Video
    print("Generating U002_infrared.mp4...")
    p2 = stream_to_ffmpeg("outputs/final/U002_infrared.mp4", 2880, 1440)
    for idx, (fa, fb) in enumerate(zip(uA_files, uB_files)):
        bodies_a = load_frame(fa)
        bodies_b = load_frame(fb)
        
        shared_bounds = compute_robust_bounds(bodies_a, bodies_b)

        grid_a = create_infrared_grid(bodies_a, max_energy, shared_bounds=shared_bounds)
        grid_b = create_infrared_grid(bodies_b, max_energy, shared_bounds=shared_bounds)
        
        final_frame = compose_frames(grid_a, grid_b)
        
        # 6x interpolation for ~25s duration
        for _ in range(6):
            p2.stdin.write(final_frame.tobytes())
        
        del bodies_a, bodies_b, grid_a, grid_b, final_frame
        gc.collect()
    p2.stdin.close()
    p2.wait()

    print("Generation complete.")

if __name__ == "__main__":
    main()
