# Zeroth Condition

Deterministic computational art and research archive.

## Philosophy
Governed, Not Generated.

This project rejects the use of stochastic generation, neural networks, and diffusion models in favor of artifacts derived from explicit mathematical laws.

## Deterministic Policy
Numerical determinism is mandatory. All results must be reproducible from an initial condition, governing equations, and a deterministic parameter path. Code must be transparent and double-precision.

## Structure
- `core/`: Shared utilities.
- `universes/`: Individual simulation systems.
- `outputs/`: Artifact directory.

## Build Instructions
```bash
mkdir -p builds
cd builds
cmake ..
make
```

## Run Instructions (U001)
```bash
cd universes/U001-emergent-instability
../../builds/U001-emergent-instability configs/parameters.json
python3 python/visualize.py outputs/final_state.bin
```

## Reproducibility
Every output is reproducible. The exact state is defined by the governing equations and parameters specified in each universe's configuration file.
