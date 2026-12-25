"""Benchmark the prime generator as bit size and round count change.

Example:
    python benchmark.py --trials 20 --out-dir results
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import random
import statistics
import sys
import time
from pathlib import Path

from prime_tool import generate_prime, miller_rabin


def cpu_name() -> str:
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def summarize(values: list[float]) -> dict:
    return {
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
        "min": min(values),
        "max": max(values),
    }


def run_case(bits: int, rounds: int, trials: int, seed_base: int) -> dict:
    times_ms = []
    candidates = []
    mr_calls = []

    for trial in range(trials):
        rng = random.Random(seed_base + trial)
        result = generate_prime(bits, rounds, rng)
        times_ms.append(result.elapsed * 1000)
        candidates.append(result.candidates)
        mr_calls.append(result.mr_calls)

    time_stats = summarize(times_ms)
    return {
        "bits": bits,
        "rounds": rounds,
        "trials": trials,
        "time_mean_ms": round(time_stats["mean"], 3),
        "time_median_ms": round(time_stats["median"], 3),
        "time_stdev_ms": round(time_stats["stdev"], 3),
        "time_min_ms": round(time_stats["min"], 3),
        "time_max_ms": round(time_stats["max"], 3),
        "candidates_mean": round(statistics.mean(candidates), 2),
        "candidates_min": min(candidates),
        "candidates_max": max(candidates),
        "mr_calls_mean": round(statistics.mean(mr_calls), 2),
        "error_bound": 4.0 ** (-rounds),
    }


def run_round_cost(
    bits: int, rounds_list: list[int], repeats: int, seed: int
) -> tuple[int, list[dict]]:
    """Time Miller-Rabin on one fixed prime for different numbers of rounds."""
    prime = generate_prime(bits, 40, random.Random(seed)).prime
    rows = []

    for rounds in rounds_list:
        times_ms = []
        for repeat in range(repeats):
            rng = random.Random(seed + rounds * 1000 + repeat)
            start = time.perf_counter()
            passed = miller_rabin(prime, rounds, rng)
            elapsed = (time.perf_counter() - start) * 1000
            if not passed:
                raise RuntimeError("Miller-Rabin rejected the fixed prime")
            times_ms.append(elapsed)

        time_stats = summarize(times_ms)
        rows.append(
            {
                "bits": bits,
                "rounds": rounds,
                "repeats": repeats,
                "time_mean_ms": round(time_stats["mean"], 4),
                "time_median_ms": round(time_stats["median"], 4),
                "time_stdev_ms": round(time_stats["stdev"], 4),
                "time_min_ms": round(time_stats["min"], 4),
                "time_max_ms": round(time_stats["max"], 4),
                "error_bound": 4.0 ** (-rounds),
            }
        )

    return prime, rows


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def print_table(title: str, rows: list[dict]) -> None:
    print(f"\n{title}")
    print("-" * len(title))
    header = (
        f"{'bits':>5} {'rounds':>6} {'mean ms':>9} {'median ms':>10} "
        f"{'candidates':>11} {'MR calls':>9}"
    )
    print(header)
    for row in rows:
        print(
            f"{row['bits']:>5} {row['rounds']:>6} {row['time_mean_ms']:>9.3f} "
            f"{row['time_median_ms']:>10.3f} {row['candidates_mean']:>11.2f} "
            f"{row['mr_calls_mean']:>9.2f}"
        )


def print_round_table(title: str, rows: list[dict]) -> None:
    print(f"\n{title}")
    print("-" * len(title))
    header = (
        f"{'bits':>5} {'rounds':>6} {'mean ms':>10} {'median ms':>10} "
        f"{'stdev ms':>9} {'error bound':>12}"
    )
    print(header)
    for row in rows:
        print(
            f"{row['bits']:>5} {row['rounds']:>6} {row['time_mean_ms']:>10.4f} "
            f"{row['time_median_ms']:>10.4f} {row['time_stdev_ms']:>9.4f} "
            f"{row['error_bound']:>12.3e}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark prime generation")
    parser.add_argument("--trials", type=int, default=20)
    parser.add_argument("--rounds", type=int, default=40)
    parser.add_argument("--round-repeats", type=int, default=30)
    parser.add_argument("--out-dir", type=Path, default=Path("results"))
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    if args.trials < 2:
        print("Use at least 2 trials so a standard deviation can be calculated.")
        sys.exit(1)

    bits_list = [64, 128, 256, 512, 1024]
    rounds_list = [1, 5, 10, 20, 40, 80]

    by_bits = []
    for bits in bits_list:
        row = run_case(bits, args.rounds, args.trials, args.seed + bits * 100)
        by_bits.append(row)

    fixed_prime, round_cost = run_round_cost(
        512, rounds_list, args.round_repeats, args.seed + 999
    )

    print_table(f"Prime generation by bit length (rounds={args.rounds})", by_bits)
    print_round_table("Miller-Rabin cost on one fixed 512-bit prime", round_cost)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.out_dir / "benchmark_by_bits.csv", by_bits)
    write_csv(args.out_dir / "benchmark_mr_rounds.csv", round_cost)

    environment = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu": cpu_name(),
        "trials_per_case": args.trials,
        "round_repeats": args.round_repeats,
        "fixed_prime_bits": fixed_prime.bit_length(),
        "seed": args.seed,
    }
    with (args.out_dir / "environment.json").open("w", encoding="utf-8") as f:
        json.dump(environment, f, indent=2)

    print(f"\nSaved CSV files and environment.json to {args.out_dir.resolve()}")


if __name__ == "__main__":
    main()
