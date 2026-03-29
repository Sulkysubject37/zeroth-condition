# U002 — Gravitational Assembly

## Overview
U002 is a deterministic N-body simulation exploring the bifurcation of gravitational systems into two distinct regimes: topological collapse and orbital convergence. The system is governed strictly by Newtonian mechanics, implemented via a Barnes-Hut quadtree for O(N log N) force computation.

## Governing Equations
The acceleration $\mathbf{a}_i$ of body $i$ is defined by:
$$\mathbf{a}_i = \sum_{j \neq i} \frac{G m_j (\mathbf{r}_j - \mathbf{r}_i)}{(|\mathbf{r}_j - \mathbf{r}_i|^2 + \epsilon^2)^{3/2}}$$
where:
- $G$: Gravitational constant
- $m_j$: Mass of body $j$
- $\mathbf{r}$: Position vector
- $\epsilon$: Softening parameter to prevent singularities

Integration follows the Leapfrog (Kick-Drift-Kick) method for time-reversibility and energy conservation.

## System Design
The simulation initializes two parallel universes from near-identical spatial distributions:
- **Universe A (Collapse)**: Low initial tangential velocity. Dominated by potential energy dissipation and rapid mass aggregation.
- **Universe B (Convergence)**: High initial tangential velocity (orbital regime). Characterized by the emergence of stable rotational structures and spiral patterns.

## Event-Driven Staging
Stages are detected via system observables rather than temporal sampling:
- **Stage 0**: Initialization (Initial state)
- **Stage 1**: Fluctuation Onset (Sustained cluster count deviation)
- **Stage 2**: Cluster Formation (Largest cluster mass ratio > 0.1)
- **Stage 3**: Divergence Point (Bifurcation between A and B trajectories)
- **Stage 4**: Collapse (Topological collapse in Universe A; LCM ratio spike)
- **Stage 5**: Convergence (Orbital stabilization in Universe B; velocity dispersion plateau)
- **Stage 6**: Long-term Structure (System equilibrium/plateau)

## Artifacts
Outputs are stored in `outputs/final/`:
- `U002_gravitational_assembly.mp4`: Side-by-side density evolution with stage pauses.
- `U002_infrared.mp4`: Kinetic energy distribution (Thermal mapping).
- `U002_energy_profile.png`: Phase-space energy landscape showing divergence.
- `U002_stage_0X.png`: High-fidelity captures of detected physical transitions.
