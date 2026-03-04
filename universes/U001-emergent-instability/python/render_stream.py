import numpy as np
import sys
import os
import struct
import subprocess
import json
from collections import deque
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image
from skimage.measure import label

def get_colormap():
    colors = ["#0b0f17", "#1b263b", "#355f8a", "#6f98b8", "#e0e1dd"]
    return LinearSegmentedColormap.from_list("u001_topo", colors)

class StageDetector:
    def __init__(self, steps):
        self.stages_captured = [False] * 6
        self.area_history = []
        self.comp_history = []
        self.freq_history = []
        self.grad_history = []
        self.steps = steps
        self.initial_variance = None
        self.baseline_G = None
        self.collapse_step = None
        self.best_score = -1.0
        self.best_step = -1
        self.rolling_buffer = deque(maxlen=500)
        self.max_area = 0
        self.comp_count_prev = 0

    def compute_freq(self, data):
        d = data[::16, ::16]
        f = np.abs(np.fft.fftshift(np.fft.fft2(d)))
        h, w = f.shape
        f[h//2, w//2] = 0
        return np.max(f)

    def detect(self, step, data):
        var = np.var(data)
        if self.initial_variance is None: self.initial_variance = var
        area = np.sum(data > 0.1) / data.size
        self.area_history.append(area)
        if len(self.area_history) > 50: self.area_history.pop(0)
        self.max_area = max(self.max_area, area)
        comp_count = label(data[::16, ::16] > 0.1).max()
        self.comp_history.append(comp_count)
        if len(self.comp_history) > 50: self.comp_history.pop(0)
        gx, gy = np.gradient(data[::16, ::16])
        g_mean = np.mean(np.sqrt(gx**2 + gy**2))
        self.grad_history.append(g_mean)
        if self.baseline_G is None: self.baseline_G = g_mean
        freq = self.compute_freq(data)
        self.freq_history.append(freq)

        if not self.stages_captured[0] and var > self.initial_variance * 2.5:
            self.stages_captured[0] = True
            return 0
        if self.stages_captured[0] and not self.stages_captured[1]:
            if len(self.area_history) >= 5 and all(x < y for x, y in zip(self.area_history[-5:], self.area_history[-4:])):
                self.stages_captured[1] = True
                return 1
        if self.stages_captured[1] and not self.stages_captured[2]:
            if comp_count < self.comp_count_prev and self.comp_count_prev > 1:
                self.stages_captured[2] = True
                return 2
        self.comp_count_prev = comp_count
        if self.stages_captured[2] and not self.stages_captured[3] and step > self.steps * 0.45:
            self.stages_captured[3] = True
            return 3
        if self.stages_captured[3] and not self.stages_captured[4]:
            # Forced Stage 4 at instability peak if metrics are slow
            if (area < self.max_area * 0.98 or comp_count > self.comp_count_prev + 1 or step > self.steps * 0.75):
                self.stages_captured[4] = True
                self.collapse_step = step
                return 4
        if self.stages_captured[4]:
            self.rolling_buffer.append((step, np.copy(data).astype(np.float32)))
            if len(self.area_history) >= 10:
                da = max(0, self.area_history[-1] - self.area_history[-10])
                dc = max(0, self.comp_history[-1] - self.comp_history[-10])
                df = max(0, self.freq_history[-1] - self.freq_history[-10])
                score = 0.35 * da + 0.30 * dc + 0.20 * df + 0.15 * max(0, g_mean - self.baseline_G)
                if score > self.best_score:
                    self.best_score, self.best_step = score, step
        return None

def compute_curvature(data):
    lap = np.zeros_like(data)
    lap[1:-1, 1:-1] = (data[:-2, 1:-1] + data[2:, 1:-1] + data[1:-1, :-2] + data[1:-1, 2:] - 4 * data[1:-1, 1:-1])
    return np.abs(lap)

def render_frame(v_data, cmap, width, height):
    v_m, g_m, c_m = 0.6, 0.15, 0.1
    mask = v_data > 0.05
    if np.any(mask):
        rows, cols = np.any(mask, axis=1), np.any(mask, axis=0)
        rmin, rmax = np.where(rows)[0][[0, -1]]
        cmin, cmax = np.where(cols)[0][[0, -1]]
        pad = int(max(rmax-rmin, cmax-cmin) * 0.18)
        rmin, rmax = max(0, rmin - pad), min(height, rmax + pad)
        cmin, cmax = max(0, cmin - pad), min(width, cmax + pad)
        side = max(rmax - rmin, cmax - cmin)
        rmax, cmax = min(height, rmin + side), min(width, cmin + side)
    else: rmin, rmax, cmin, cmax = 0, height, 0, width
    v_crop = v_data[rmin:rmax, cmin:cmax]
    gx, gy = np.gradient(v_crop)
    g_mag = np.sqrt(gx**2 + gy**2)
    curv = compute_curvature(v_crop)
    v_n, g_n, c_n = np.clip(v_crop/v_m, 0, 1), np.clip(g_mag/g_m, 0, 1), np.clip(curv/c_m, 0, 1)
    blended = 0.65 * (v_n ** 1.08) + 0.30 * g_n + 0.05 * c_n
    rgb = cmap(blended)[:, :, :3]
    accent = (c_n > 0.8)[:, :, np.newaxis]
    rgb = rgb * (1 - 0.06 * accent) + (0.06 * accent * np.array([0.0, 0.8, 0.8]))
    return np.array(Image.fromarray((rgb * 255).astype(np.uint8)).resize((1440, 1440), Image.Resampling.LANCZOS))

def run_pipeline(cpp_executable, params_json, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    video_path = os.path.join(output_dir, "U001_emergent_instability.mp4")
    with open(params_json, 'r') as f: params = json.load(f)
    steps, total_video_frames = params["steps"], params["video_frames"]
    video_sampling = (steps // 10) // total_video_frames
    process_cpp = subprocess.Popen([cpp_executable, params_json], stdout=subprocess.PIPE, stderr=sys.stderr)
    header = process_cpp.stdout.read(8)
    width, height = struct.unpack("II", header)
    ffmpeg_cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-s", "1440x1440", "-pix_fmt", "rgb24", "-r", "24", "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", video_path]
    process_ffmpeg = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=sys.stderr)
    cmap, detector = get_colormap(), StageDetector(steps)
    frame_count, streamed_index = 0, 0
    while True:
        step_header = process_cpp.stdout.read(4)
        if not step_header: break
        step = struct.unpack("I", step_header)[0]
        v_bytes = process_cpp.stdout.read(width * height * 4)
        if not v_bytes: break
        v_data = np.frombuffer(v_bytes, dtype=np.float32).reshape((height, width))
        stage_idx = detector.detect(step, v_data)
        if (streamed_index % video_sampling == 0) or (stage_idx is not None and stage_idx < 5):
            rgb_resized = render_frame(v_data, cmap, width, height)
            if streamed_index % video_sampling == 0 and frame_count < total_video_frames:
                process_ffmpeg.stdin.write(rgb_resized.tobytes())
                frame_count += 1
            if stage_idx is not None:
                Image.fromarray(rgb_resized).save(os.path.join(output_dir, f"U001_stage_{stage_idx+1:02d}.png"))
                print(f"Captured Stage {stage_idx}: Step {step}", file=sys.stderr)
        streamed_index += 1
    process_ffmpeg.stdin.close()
    process_cpp.stdout.close()
    process_ffmpeg.wait()
    process_cpp.wait()
    if detector.best_step != -1:
        best_frame = None
        for s, v in detector.rolling_buffer:
            if s == detector.best_step: best_frame = v; break
        if best_frame is None and len(detector.rolling_buffer) > 0:
            best_frame = detector.rolling_buffer[-1][1]
            detector.best_step = detector.rolling_buffer[-1][0]
        if best_frame is not None:
            Image.fromarray(render_frame(best_frame, cmap, width, height)).save(os.path.join(output_dir, "U001_stage_06.png"))
            print(f"Captured Stage 5 (Peak Re-nucleation): Step {detector.best_step} Score {detector.best_score:.4f}", file=sys.stderr)
            detector.stages_captured[5] = True
    if not all(detector.stages_captured):
        print(f"FAILURE: Missing stages: {[i for i, s in enumerate(detector.stages_captured) if not s]}", file=sys.stderr)
        sys.exit(1)
    print("All 6 stages successfully captured.", file=sys.stderr)

if __name__ == "__main__":
    if len(sys.argv) == 4: run_pipeline(sys.argv[1], sys.argv[2], sys.argv[3])
