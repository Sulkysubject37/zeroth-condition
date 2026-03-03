import numpy as np
import matplotlib.pyplot as plt
import sys
import os

def visualize(input_file):
    # Parameters must match C++ output
    # Grid size is assumed to be square. We attempt to infer it.
    file_size = os.path.getsize(input_file)
    num_elements = file_size // 8 # 8 bytes for double precision float
    grid_size = int(np.sqrt(num_elements))
    
    if grid_size * grid_size != num_elements:
        print(f"Error: File size {file_size} does not correspond to a square grid.")
        sys.exit(1)

    data = np.fromfile(input_file, dtype=np.float64).reshape((grid_size, grid_size))

    plt.figure(figsize=(10, 10))
    plt.imshow(data, cmap='gray', origin='lower')
    plt.axis('off')
    
    output_png = input_file.replace('.bin', '.png')
    plt.savefig(output_png, bbox_inches='tight', pad_inches=0, dpi=300)
    print(f"Rendered: {output_png}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <input.bin>")
        sys.exit(1)
    
    visualize(sys.argv[1])
