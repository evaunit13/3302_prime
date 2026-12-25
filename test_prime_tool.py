import math
import random
import unittest

from prime_tool import generate_prime, is_probable_prime, miller_rabin, rsa_demo


class FixedRng:
    """Minimal RNG stub that always returns the same Miller-Rabin base."""

    def __init__(self, value):
        self.value = value

    def randrange(self, start, stop):
        assert start <= self.value < stop
        return self.value


class PrimeToolTests(unittest.TestCase):
    def test_small_numbers(self):
        expected = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37}
        for n in range(1, 40):
            self.assertEqual(is_probable_prime(n, rounds=10), n in expected, n)

    def test_known_composites(self):
        for n in [1, 4, 9, 15, 21, 25, 49, 91, 561, 1105, 1729, 2047, 4187]:
            self.assertFalse(is_probable_prime(n, rounds=20), n)

    def test_known_primes(self):
        for n in [2, 3, 5, 97, 997, 1009, 7919, 104729, 2**61 - 1]:
            self.assertTrue(is_probable_prime(n, rounds=20), n)

    def test_carmichael_number_561(self):
        # 561 = 3 * 11 * 17 fools Fermat tests for some bases, but not
        # trial division plus Miller-Rabin.
        self.assertFalse(is_probable_prime(561, rounds=1))

    def test_strong_pseudoprime_2047(self):
        # 2047 = 23 * 89 is a strong pseudoprime to base 2.
        self.assertTrue(miller_rabin(2047, rounds=1, rng=FixedRng(2)))
        self.assertFalse(miller_rabin(2047, rounds=1, rng=FixedRng(3)))

    def test_generate_prime_bit_lengths(self):
        for bits in [8, 16, 64, 128]:
            rng = random.Random(1000 + bits)
            result = generate_prime(bits, rounds=20, rng=rng)
            self.assertEqual(result.prime.bit_length(), bits)
            self.assertTrue(is_probable_prime(result.prime, rounds=40))
            self.assertGreaterEqual(result.candidates, 1)
            if bits >= 16:
                self.assertGreaterEqual(result.mr_calls, 1)

    def test_invalid_generation_input(self):
        with self.assertRaises(ValueError):
            generate_prime(1)
        with self.assertRaises(ValueError):
            generate_prime(32, rounds=0)
        with self.assertRaises(ValueError):
            miller_rabin(17, rounds=0)

    def test_rsa_round_trip(self):
        rng = random.Random(42)
        result = rsa_demo(bits=128, rounds=20, message=2026, rng=rng)
        self.assertTrue(result["verified"])
        self.assertNotEqual(result["p"], result["q"])
        self.assertEqual(result["n"], result["p"] * result["q"])
        self.assertEqual(result["decrypted"], 2026)
        self.assertEqual(math.gcd(result["e"], (result["p"] - 1) * (result["q"] - 1)), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
