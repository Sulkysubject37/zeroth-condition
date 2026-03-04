# Universe 001: Emergent Instability

## Mathematical Definition
Gray–Scott reaction–diffusion:
∂u/∂t = Du∇²u − u v² + F(1 − u)
∂v/∂t = Dv∇²v + u v² − (F + k)v

## Numerical Configuration
- **Grid**: 2048 × 2048
- **Steps**: 30000
- **dt**: 0.8
- **Diffusion**: Du=0.16, Dv=0.06 (spatial anisotropy: 1.03x x-Laplacian)
- **Seeds**: Asymmetric Gaussian plateaus with clamped peaks.

## 2D Parameter Choreography (F, k)
The system traverses a choreographed path in (F,k) space to force topological collapse and regeneration:
1. **Organized Growth**: F: 0.048→0.060, k: 0.062
2. **Destabilization**: F: 0.060→0.085, k: 0.062→0.058
3. **Collapse Entry**: F: 0.085→0.110, k: 0.058→0.048
4. **Collapse Hold**: F: 0.110, k: 0.048 (Maintain for 15% steps)
5. **Recovery**: F: 0.110→0.070, k: 0.048→0.060
6. **Stabilization**: F: 0.070→0.064, k: 0.060→0.062

## Dynamic Stage Detection
Observed via real-time physical metrics:
- **Stage 1**: Symmetry breaking (Variance > 2.5x baseline)
- **Stage 2**: Localized growth (Monotonic area increase)
- **Stage 3**: Domain collision (Connected component mergers)
- **Stage 4**: Bifurcation crossing (Mid-simulation transition)
- **Stage 5**: Topological collapse (Maximum topology rupture)
- **Stage 6**: Peak Re-nucleation (Maximum structural growth score post-collapse)

## Peak Re-nucleation Score
Post-collapse frames are evaluated using a weighted growth metric:
$S(t) = 0.35 \cdot \dot{A} + 0.30 \cdot \dot{C} + 0.20 \cdot \dot{Freq} + 0.15 \cdot \Delta G$
Where $\dot{x}$ is the positive temporal slope of active area, component count, and spatial frequency.

## Reproducibility
```bash
# 1. Build
cd builds && cmake -DCMAKE_BUILD_TYPE=Release .. && make -j

# 2. Execute
cd universes/U001-emergent-instability
../../zero/bin/python3 python/render_stream.py ../../builds/U001-emergent-instability configs/parameters.json outputs/
```
