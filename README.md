# 3302_prime

Computation & Complexity group project: **Randomization – Finding Prime Numbers**.

The real-life problem is generating two large primes for an RSA key pair. The code uses small-prime trial division and the Miller-Rabin randomized primality test.

## Files

| File | Purpose |
|---|---|
| `prime_tool.py` | Miller-Rabin, prime generation, RSA demo, command-line interface |
| `benchmark.py` | Timing experiments for bit length and round count |
| `test_prime_tool.py` | Unit tests |
| `results/` | Benchmark CSV files and environment details |

## Run

```text
python prime_tool.py test 561 --rounds 10
python prime_tool.py generate --bits 256 --rounds 40
python prime_tool.py rsa --bits 512 --rounds 25 --message 2026
```

The RSA command uses two 512-bit primes and textbook RSA without padding. It is a teaching demo, not a secure implementation.

## Tests

```text
python -m unittest -v test_prime_tool.py
```

All 8 tests should pass.

## Benchmark

```text
python benchmark.py --trials 20 --rounds 40 --round-repeats 30 --out-dir results
```

The committed benchmark results were produced on:

- Python 3.15.3
- AMD Ryzen 5 PRO 6650U
- Fedora Linux, kernel 7.3.9

Timings will differ on other hardware. The generator uses `secrets.SystemRandom()` in normal runs. The benchmark uses a seeded pseudo-random generator so results can be repeated.
