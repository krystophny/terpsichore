\# Copyright 2025 SPC-EPFL, Licensed under the Apache License, Version 2.0 (the ["License"](LICENSE))

## Installation and test

### To compile, simply:
cd srcs<br>
\#make clean<br>
make<br>

### To compile and test:

cd tests/QAS3_fx_cur_bench_n1/<br>
./run_QAS3_fx_cur_bench_n1.sh<br>
*# It compares the output with expected values, only CPU time should be different*<br>

The CMake build enables OpenMP for the independent radial matrix-assembly
loops. TERPSICHORE uses the OpenMP runtime's default available-thread limit,
capped by the number of radial iterations; no thread-count environment
variable is required. Diagnostic matrix-print modes and the legacy Green's
function path remain serial because their writes are not independent.
The historical `NPROCS` deck field is retained for input compatibility but is
not a thread-count control.

For a byte-level serial/OpenMP comparison of the QAS3 benchmark:

```sh
cmake -S . -B build-serial -DTERPSICHORE_ENABLE_OPENMP=OFF
cmake -S . -B build-openmp -DTERPSICHORE_ENABLE_OPENMP=ON
cmake --build build-serial --parallel
cmake --build build-openmp --parallel
python tests/compare_openmp_serial.py build-serial/tpr_ap build-openmp/tpr_ap
```

`NEV=1` is the only supported eigensolver count. Use separate reproducible
runs with distinct `AL0` shifts to obtain additional eigenvalues. Values above
one are rejected because the legacy loop repeats the converged eigenpair
without deflation.

### Equilibrium file-mode safety fixes

The `fix/geometric-current-reconstruction` branch contains four independent
repairs for equilibrium reconstruction when the Fourier table in `fort.18` is
larger than the retained stability table:

1. geometric-current runs reconstruct pointwise `SIGBS` from the filtered
   Fourier span used to construct `PARKUR`;
2. `FVJAC` is sized and indexed by the equilibrium file-mode count `LMNV`;
3. the `TCOS` and `TSIN` reconstruction workspaces use `LMNV`; and
4. `INTEXT` interpolates file modes into local scalars instead of writing them
   through the smaller retained-mode `FR` and `FZ` arrays.

The QAS3 regression independently reconstructs `SIGBS` and requires a relative
error below `5e-13`. The complete release, bounds-checking, and AddressSanitizer
test configurations pass. A W7-X `MODELK=2`, `LCURRF=1`, `DELTAJP=0.04` control
retains the same equilibrium primitives as commit `07d940a`: `FPP`, `FTP`,
pressure slope, `BJAC`, `SIGBS`, `GPARP`, `GPERP`, `SIGMAB`, and `TAUB` are
bitwise identical. The interpolated metric fields change by at most
`2.2e-13` in relative L2 norm, and `PARKUR` and `PARJP` change by `1.6e-15`.
These differences are the expected floating-point consequence of removing the
out-of-bounds retained-mode workspace.

### To convert VMEC text output

The `vmecv92terps` target converts a stellarator-symmetric VMEC text `wout`
file into the `fort.18` equilibrium read by TERPSICHORE and a companion BASPL
file. It accepts both the VMEC 8 layout and the VMEC 9 layout with explicit
`JS:` surface markers:

```sh
fo exec vmecv92terps wout_case.txt fort.18 fort.73
```

With no arguments, the converter retains the historical `fort.8` input and
`fort.18`/`fort.73` output names. One or two output names may be omitted. Input
and output paths must differ. Malformed headers, unsupported asymmetric
equilibria, missing or duplicate Fourier modes, truncated input, allocation
failures, and I/O failures terminate with a nonzero status and a diagnostic on
standard error. The converter reads and validates the complete input before it
creates either output file.

## License
The code is open source with Apache 2.0 license, see [`License`](LICENSE)

## Contributing
You are very welcome to contribute to the code, see [`CONTRIBUTING.md`](CONTRIBUTING.md)

## Repository
TERPSICHORE is presently maintained at https://gitlab.epfl.ch/spc/public/terpsichore

## References
* Anderson, D.V., Cooper, W.A., Gruber, R., Merazzi, S., Schwenn, U. (1990). TERPSICHORE: A Three-Dimensional Ideal Magnetohydrodynamic Stability Program. In: Devreese, J.T., Van Camp, P.E. (eds) Scientific Computing on Supercomputers II. Springer, Boston, MA. [https://doi.org/10.1007/978-1-4613-0659-7_8]

## Contact person
Jonathan Graves, SPC-EPFL: jonathan.graves@epfl.ch
