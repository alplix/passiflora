#!/usr/bin/env python3
"""Compare two CPU binaries on upstream work units, checking every result."""

import argparse
import hashlib
import os
from pathlib import Path
import platform
import re
import resource
import statistics
import subprocess
import sys
import tempfile
import time


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            sha.update(chunk)
    return sha.hexdigest()


def result_bytes(path):
    return b"".join(line for line in path.read_bytes().splitlines(keepends=True)
                    if b"Elapsed Time" not in line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True, help="upstream Test/dataFiles")
    parser.add_argument("--repetitions", type=int, default=2, help="runs per binary and work unit")
    parser.add_argument("--timeout", type=int, default=3600, help="maximum seconds per run")
    parser.add_argument("work_units", nargs="+", help="input names without .dat")
    args = parser.parse_args()
    if args.repetitions < 1 or args.timeout < 1:
        parser.error("repetitions and timeout must be positive")
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+", name) for name in args.work_units):
        parser.error("work-unit names must contain only letters, digits, underscores and hyphens")

    binaries = {"baseline": args.baseline.resolve(strict=True),
                "candidate": args.candidate.resolve(strict=True)}
    data = args.data.resolve(strict=True)
    environment = {key: value for key, value in os.environ.items() if not key.startswith("NF_")}
    print(f"platform: {platform.platform()} ({platform.machine()})", flush=True)
    for label, binary in binaries.items():
        if not binary.is_file() or not os.access(binary, os.X_OK):
            raise ValueError(f"{label} is not an executable file: {binary}")
        print(f"{label}: {binary} sha256={digest(binary)}", flush=True)

    for name in args.work_units:
        source = data / (name + ".dat")
        truth = data / ("wu_" + name + ".out.truth")
        expected = result_bytes(truth)
        if not expected:
            raise ValueError(f"empty reference output: {truth}")
        print(f"work unit: {name} input_sha256={digest(source)} truth_sha256={digest(truth)}", flush=True)
        durations = {"baseline": [], "candidate": []}
        for repetition in range(args.repetitions):
            order = ("baseline", "candidate") if repetition % 2 == 0 else ("candidate", "baseline")
            for label in order:
                with tempfile.TemporaryDirectory(prefix="passiflora-bench-") as directory:
                    work = Path(directory)
                    (work / "in").write_bytes(source.read_bytes())
                    before = resource.getrusage(resource.RUSAGE_CHILDREN)
                    start = time.perf_counter()
                    result = subprocess.run([str(binaries[label])], cwd=work,
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                            env=environment, timeout=args.timeout, check=False)
                    wall = time.perf_counter() - start
                    after = resource.getrusage(resource.RUSAGE_CHILDREN)
                    output = work / "out"
                    if result.returncode != 0 or not output.is_file() or result_bytes(output) != expected:
                        raise RuntimeError(f"{name} {label}: exit={result.returncode} or output differs from truth")
                    cpu = after.ru_utime - before.ru_utime
                    durations[label].append(wall)
                    print(f"  {label} wall={wall:.3f}s user_cpu={cpu:.3f}s truth=MATCH", flush=True)
        baseline = statistics.median(durations["baseline"])
        candidate = statistics.median(durations["candidate"])
        print(f"  median wall: baseline={baseline:.3f}s candidate={candidate:.3f}s "
              f"speedup={baseline / candidate:.3f}x", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"benchmark failed: {exc}", file=sys.stderr)
        sys.exit(1)
