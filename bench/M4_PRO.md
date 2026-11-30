# M4 Pro CPU benchmark

Measured 2026-11-30 on an Apple M4 Pro (10 performance and 4 efficiency CPU
cores, 48 GiB RAM), macOS 27.3 build 26C5047e. BOINC work was paused during
the timed runs; other normal system activity remained. These are single-work-unit
latencies on one machine, not a throughput measurement at full CPU occupancy.

Both binaries were built from the same sources using `build/build-macos-arm64.sh`:
the baseline used `PDF_BLOCK_SIZE=64` and the candidate used 32. The build used
Homebrew gfortran 16.2.0 and Homebrew clang 23.1.4, with the script's existing
`-ffp-contract=off` settings. The upstream source and truth data were at commit
`638ca4e`; the Passiflora changes were based on commit `c90329b7348101a11fac08efb07265ff8957fb21`.
The build's dependencies were compiled for newer macOS versions than the script's
11.0 minimum, so these particular binaries establish results only on the test host.

`compare_cpu.py` ran each work unit twice per binary, in baseline, candidate,
candidate, baseline order. All eight runs exited successfully and their complete
outputs matched the upstream truth files after excluding the elapsed-time line.
Times below include process startup and shutdown; parenthesized values are process
user CPU seconds.

| Work unit | 64 lanes, wall seconds (CPU seconds) | 32 lanes, wall seconds (CPU seconds) | Median wall speedup |
|---|---|---|---|
| `sf3_DS-16x271-1_Grp99of2000000` | 39.076 (36.468), 39.682 (37.246) | 34.935 (32.428), 34.882 (32.489) | 1.128x |
| `sf3_DS-16x270_Grp74of3932160` | 56.708 (54.051), 56.623 (53.986) | 54.208 (51.584), 54.190 (51.563) | 1.046x |

SHA-256 of the tested binaries:

* 64 lanes: `a592f580e949889e678d89954dee3b39d26ce36ddf9d6f9194ecf3287297f17f`
* 32 lanes: `f396d424fc89c4190e4474e11895ab756b2efd113b3c8c1b230a23e800402cc2`

Input and truth SHA-256 values, in table order:

* `2ff37ba6eb3edf7067ea5c8ea8b9c25441ba2bc19cdbae9ad1e957876af07cdf`, `78dcd32f607f1f08795ccfeee35fb85d3cc7cafe373d259a4705d3dda0396aec`
* `1e8e340bf59f3007d8dc4844bc7fa2c79b9c2c97c5f5431c30e00a65d0ee12a3`, `5780cec52f00af86cd623a7689749f536167e73b833524027283ad7dee7a74e7`

After timing, the 32-lane binary was run against all 31 upstream work units with
`build/test-suite-unix.sh` at parallelism 6: 31 matched and 0 differed. This is
a reference-set check, not a proof for every possible input.

The M4 Pro OpenCL device reported `CL_DEVICE_DOUBLE_FP_CONFIG = 0`. The current
GPU search relies on double-precision arithmetic for its enumeration bounds, so
these measurements establish CPU performance only; they do not validate a GPU port.
See [BUILDING.md](../docs/BUILDING.md) for commands to repeat the comparison.
