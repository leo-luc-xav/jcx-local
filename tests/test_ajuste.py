import unittest
from jcx.ajuste import distribuir


class Ajuste(unittest.TestCase):
    def test_aprovados(self):
        self.assertEqual(distribuir([2, 1], [1000, 3000], 6000)[0], [1200, 3600])
        self.assertEqual(distribuir([3], [100], 10000)[2], [9999, 10002])
        self.assertEqual(distribuir([2, 3], [100, 100], 501)[0], [99, 101])

    def test_baixo(self):
        self.assertEqual(distribuir([2, 1], [1000, 3000], 2500)[0], [500, 1500])
        self.assertEqual(distribuir([1], [99], 0)[0], [0])
        for q, p in (([0], [10]), ([2], [0]), ([2], [-1]), ([2.5], [3])):
            with self.assertRaises(ValueError):
                distribuir(q, p, 10)

    def test_repeticao(self):
        for _ in range(2):
            self.assertEqual(distribuir([1]*50, [100]*50, 5001)[0], [100]*49+[101])

    def test_limite(self):
        p, msg, alt = distribuir([10007, 10009], [10000, 10000], 200160001)
        self.assertIsNone(p)
        self.assertIn("Limite", msg)
        self.assertTrue(alt)
