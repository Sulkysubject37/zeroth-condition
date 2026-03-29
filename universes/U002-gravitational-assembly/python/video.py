import subprocess
import os
import gc
import numpy as np
import json
from PIL import Image
from render import get_frame_files, load_frame, get_global_normalization, create_density_grid, CANVAS_SIZE, compute_robust_bounds
from infrared import create_infrared_grid

# 1920x960 for high mobile compatibility (2:1 aspect ratio)
TARGET_WIDTH = 1920
TARGET_HEIGHT = 960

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
        '-crf', '18', # Slightly higher CRF for smaller mobile-friendly files
        '-pix_fmt', 'yuv420p',
        '-profile:v', 'high',
        '-level:v', '4.2',
        '-movflags', '+faststart', # Essential for mobile/web playback
        output_file
    ]
    return subprocess.Popen(command, stdin=subprocess.PIPE)

def compose_frames(frame_a, frame_b):
    # Side-by-side
    combined = np.concatenate([frame_a, frame_b], axis=1)
    # Resize to TARGET_WIDTH x TARGET_HEIGHT for compatibility
    img = Image.fromarray(combined)
    img_resized = img.resize((TARGET_WIDTH, TARGET_HEIGHT), Image.LANCZOS)
    return np.array(img_resized)

def main():
    uA_files = get_frame_files("uA")
    uB_files = get_frame_files("uB")
    
    metrics_path = "outputs/final/U002_metrics.json"
    if not os.path.exists(metrics_path):
        print("Metrics not found. Run detect_stages.py first.")
        return
    with open(metrics_path, "r") as f:
        stage_data = json.load(f)
    stage_indices = [v["frame"] for v in stage_data.values()]
    
    print("Scanning frames for global normalization...")
    max_vel_sq, max_density, max_energy = get_global_normalization(uA_files, uB_files)
    
    print(f"Generating U002_gravitational_assembly.mp4 at {TARGET_WIDTH}x{TARGET_HEIGHT}...")
    p1 = stream_to_ffmpeg("outputs/final/U002_gravitational_assembly.mp4", TARGET_WIDTH, TARGET_HEIGHT)
    for idx, (fa, fb) in enumerate(zip(uA_files, uB_files)):
        da, db = load_frame(fa), load_frame(fb)
        bounds = compute_robust_bounds(da, db)
        ga, gb = create_density_grid(da, max_density, bounds), create_density_grid(db, max_density, bounds)
        final_frame = compose_frames(ga, gb)
        
        # 6x interpolation for ~25s base duration
        for _ in range(6):
            p1.stdin.write(final_frame.tobytes())
        
        # Additional 0.5s pause at stages
        if idx in stage_indices:
            for _ in range(12):
                p1.stdin.write(final_frame.tobytes())
        
        del da, db, ga, gb, final_frame
        gc.collect()
    p1.stdin.close()
    p1.wait()
    
    print(f"Generating U002_infrared.mp4 at {TARGET_WIDTH}x{TARGET_HEIGHT}...")
    p2 = stream_to_ffmpeg("outputs/final/U002_infrared.mp4", TARGET_WIDTH, TARGET_HEIGHT)
    for idx, (fa, fb) in enumerate(zip(uA_files, uB_files)):
        da, db = load_frame(fa), load_frame(fb)
        bounds = compute_robust_bounds(da, db)
        ga, gb = create_infrared_grid(da, max_energy, bounds), create_infrared_grid(db, max_energy, bounds)
        final_frame = compose_frames(ga, gb)
        
        for _ in range(6):
            p2.stdin.write(final_frame.tobytes())
        
        if idx in stage_indices:
            for _ in range(12):
                p2.stdin.write(final_frame.tobytes())
        
        del da, db, ga, gb, final_frame
        gc.collect()
    p2.stdin.close()
    p2.wait()

    print("Generation complete.")

if __name__ == "__main__":
    main()
