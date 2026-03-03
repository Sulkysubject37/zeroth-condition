import numpy as np
import matplotlib.pyplot as plt
import sys
import os
import glob
import subprocess

def render_video(output_dir, video_name="simulation.mp4"):
    # Find all frame_*.bin files
    frames = sorted(glob.glob(os.path.join(output_dir, "frame_*.bin")), key=lambda x: int(os.path.basename(x).split('_')[1].split('.')[0]))
    
    if not frames:
        print("No frames found.")
        return

    # Render each frame as PNG first
    png_frames = []
    for frame_bin in frames:
        png_frame = frame_bin.replace('.bin', '_temp.png')
        
        file_size = os.path.getsize(frame_bin)
        num_elements = file_size // 8
        grid_size = int(np.sqrt(num_elements))
        
        data = np.fromfile(frame_bin, dtype=np.float64).reshape((grid_size, grid_size))
        
        plt.imsave(png_frame, data, cmap='gray', origin='lower')
        png_frames.append(png_frame)

    # Use ffmpeg to combine into video
    input_pattern = os.path.join(output_dir, "frame_%d_temp.png")
    # We need to map the step numbers to sequential indices if they aren't sequential
    # But since we use glob and sort, we can just use a list of files with ffmpeg
    
    ffmpeg_cmd = [
        "ffmpeg", "-y", "-framerate", "10",
        "-i", os.path.join(output_dir, "frame_%d_temp.png"), # This might not work if step numbers are not 0, 1, 2...
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        os.path.join(output_dir, video_name)
    ]
    
    # Since steps are 0, 1000, 2000..., let's use a different ffmpeg approach
    with open(os.path.join(output_dir, "frames.txt"), "w") as f:
        for png in png_frames:
            f.write(f"file '{os.path.abspath(png)}'\n")

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-r", "10", "-f", "concat", "-safe", "0",
        "-i", os.path.join(output_dir, "frames.txt"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        os.path.join(output_dir, video_name)
    ]

    subprocess.run(ffmpeg_cmd)
    
    # Clean up temp PNGs
    for png in png_frames:
        os.remove(png)
    os.remove(os.path.join(output_dir, "frames.txt"))
    
    print(f"Video saved: {os.path.join(output_dir, video_name)}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <output_dir>")
        sys.exit(1)
    
    render_video(sys.argv[1])
