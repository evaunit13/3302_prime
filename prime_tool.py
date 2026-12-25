"""Randomized prime generation with Miller-Rabin, plus a small RSA demo.

Run examples:
    python prime_tool.py test 561 --rounds 10
    python prime_tool.py generate --bits 256 --rounds 40
    python prime_tool.py rsa --bits 512 --rounds 40 --message 2026
"""

from __future__ import annotations

import argparse
import math
import secrets
import time
from dataclasses import dataclass


SMALL_PRIME_LIMIT = 1000


def sieve(limit: int) -> list[int]:
    """Return all primes up to limit using the sieve of Eratosthenes."""
    is_prime = [True] * (limit + 1)
    is_prime[0] = is_prime[1] = False
    for p in range(2, int(limit**0.5) + 1):
        if is_prime[p]:
            for multiple in range(p * p, limit + 1, p):
                is_prime[multiple] = False
    return [i for i, flag in enumerate(is_prime) if flag]


SMALL_PRIMES = sieve(SMALL_PRIME_LIMIT)


@dataclass
class PrimeResult:
    prime: int
    candidates: int
    mr_calls: int
    elapsed: float


def miller_rabin(n: int, rounds: int = 40, rng=None) -> bool:
    """Return False if n is definitely composite, True if it passes all rounds.

    n should be an odd integer greater than 3. Use is_probable_prime() for
    general input because that function also checks small factors.
    """
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0:
        return False
    if rounds < 1:
        raise ValueError("rounds must be at least 1")

    rng = rng or secrets.SystemRandom()

    # Write n - 1 as d * 2^s with d odd.
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1

    for _ in range(rounds):
        a = rng.randrange(2, n - 1)
        x = pow(a, d, n)

        if x == 1 or x == n - 1:
            continue

        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False

    return True


def is_probable_prime(n: int, rounds: int = 40, rng=None) -> bool:
    """Test whether n is probably prime using trial division and Miller-Rabin."""
    if n < 2:
        return False

    for p in SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False

    return miller_rabin(n, rounds, rng)


def generate_prime(bits: int, rounds: int = 40, rng=None) -> PrimeResult:
    """Generate a random odd prime with exactly the requested bit length."""
    if bits < 2:
        raise ValueError("bits must be at least 2")
    if rounds < 1:
        raise ValueError("rounds must be at least 1")

    rng = rng or secrets.SystemRandom()
    start = time.perf_counter()
    low = 1 << (bits - 1)
    high = (1 << bits) - 1

    candidates = 0
    mr_calls = 0

    while True:
        candidate = rng.randrange(low, high + 1)
        if candidate > 2:
            candidate |= 1  # force an odd number
        candidates += 1

        for p in SMALL_PRIMES:
            if candidate == p:
                return PrimeResult(
                    candidate, candidates, mr_calls, time.perf_counter() - start
                )
            if candidate % p == 0:
                break
        else:
            mr_calls += 1
            if miller_rabin(candidate, rounds, rng):
                return PrimeResult(
                    candidate, candidates, mr_calls, time.perf_counter() - start
                )


def rsa_demo(
    bits: int = 512,
    rounds: int = 25,
    e: int = 65537,
    message: int = 2026,
    rng=None,
) -> dict:
    """Generate two primes and use them in a toy RSA encryption/decryption."""
    rng = rng or secrets.SystemRandom()
    start = time.perf_counter()

    p_result = generate_prime(bits, rounds, rng)
    p = p_result.prime
    candidates = p_result.candidates
    mr_calls = p_result.mr_calls

    while True:
        q_result = generate_prime(bits, rounds, rng)
        q = q_result.prime
        candidates += q_result.candidates
        mr_calls += q_result.mr_calls
        phi = (p - 1) * (q - 1)
        if q != p and math.gcd(e, phi) == 1:
            break

    n = p * q
    if message < 1 or message >= n:
        raise ValueError("message must be a positive integer smaller than n")

    d = pow(e, -1, phi)
    ciphertext = pow(message, e, n)
    decrypted = pow(ciphertext, d, n)

    return {
        "p": p,
        "q": q,
        "n": n,
        "e": e,
        "d": d,
        "message": message,
        "ciphertext": ciphertext,
        "decrypted": decrypted,
        "verified": decrypted == message,
        "candidates": candidates,
        "mr_calls": mr_calls,
        "elapsed": time.perf_counter() - start,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Miller-Rabin prime generation demo")
    sub = parser.add_subparsers(dest="command", required=True)

    test_parser = sub.add_parser("test", help="test whether a number is probably prime")
    test_parser.add_argument("number", type=int)
    test_parser.add_argument("--rounds", type=int, default=40)

    gen_parser = sub.add_parser("generate", help="generate a random prime")
    gen_parser.add_argument("--bits", type=int, default=256)
    gen_parser.add_argument("--rounds", type=int, default=40)

    rsa_parser = sub.add_parser("rsa", help="run the toy RSA demo")
    rsa_parser.add_argument("--bits", type=int, default=512)
    rsa_parser.add_argument("--rounds", type=int, default=25)
    rsa_parser.add_argument("--message", type=int, default=2026)

    args = parser.parse_args()

    if args.command == "test":
        result = is_probable_prime(args.number, args.rounds)
        if result:
            print(f"{args.number} passed {args.rounds} Miller-Rabin rounds.")
            print("It is probably prime, but the test is not a proof.")
        else:
            print(f"{args.number} is composite.")
        return

    if args.command == "generate":
        result = generate_prime(args.bits, args.rounds)
        print(f"Prime: {result.prime}")
        print(f"Bit length: {result.prime.bit_length()}")
        print(f"Candidates tested: {result.candidates}")
        print(f"Miller-Rabin calls: {result.mr_calls}")
        print(f"Rounds per call: {args.rounds}")
        print(f"Time: {result.elapsed * 1000:.2f} ms")
        return

    if args.command == "rsa":
        result = rsa_demo(args.bits, args.rounds, message=args.message)
        print(f"p = {result['p']}")
        print(f"q = {result['q']}")
        print(f"n = {result['n']} ({result['n'].bit_length()} bits)")
        print(f"e = {result['e']}")
        print(f"d = {result['d']}")
        print(f"message   = {result['message']}")
        print(f"encrypted = {result['ciphertext']}")
        print(f"decrypted = {result['decrypted']}")
        print(f"round trip ok: {result['verified']}")
        print(f"candidates tested: {result['candidates']}")
        print(f"Miller-Rabin calls: {result['mr_calls']}")
        print(f"time: {result['elapsed'] * 1000:.2f} ms")


if __name__ == "__main__":
    main()
