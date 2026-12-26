# Provenance

This repository contains a cleaned headless port of the original BNOT `ibnot` code.

Original reference:

- Fernando de Goes, `bnot: Blue Noise through Optimal Transport` (2012)
- Original legacy tree name: `bnot-src/ibnot`

The current `ibnot_cli` folder keeps the geometric core and capacity-constrained optimization logic, while removing the legacy Qt/OpenGL GUI path.

Linear solver of the weight Newton step (`--sparse-solver`): `suitesparse_qr` (default) uses SuiteSparseQR, the solver library of the original code; `eigen_qr` uses Eigen's `SparseQR`, which this port used exclusively at first to avoid the SuiteSparse dependency. Both return the same point sets, but `eigen_qr` is far slower beyond about 2000 sites. See the README.

The original license text is preserved in [`COPYING`](COPYING).
