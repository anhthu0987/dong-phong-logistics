import unittest
from dp_dispatch.freight_pricing import freight_price


class FreightPricingTests(unittest.TestCase):
    def price(self, km, margin=20):
        return freight_price(100000, 2000, 5000, margin, 3, 20, km, 4000)

    def test_distance_and_margin(self):
        self.assertEqual(self.price(30), 218750)
        self.assertEqual(self.price(31), 223750)
        self.assertEqual(self.price(30, 0), 175000)

    def test_minimum_and_fractional_km(self):
        self.assertEqual(self.price(1), 143750)
        self.assertEqual(self.price('30.125'), 219375)

    def test_invalid_inputs(self):
        for km, margin in [(0, 0), ('NaN', 20), (10, 100)]:
            with self.subTest(km=km, margin=margin), self.assertRaises(ValueError):
                self.price(km, margin)
